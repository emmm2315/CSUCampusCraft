#!/usr/bin/env python3
"""CampusCraft-only monitor and image retention. No global Docker maintenance."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path("/opt/campuscraft")
STATE = ROOT / "deployment"
OPS = ROOT / "ops"
STORE = Path("/var/backups/campuscraft")
REV = re.compile(r"[0-9a-f]{40}")
TAG = re.compile(r"campuscraft-(api|web):([0-9a-f]{40})")
SITE = "https://craft.emmm2315.com"
MIB = 1024 ** 2


def run(*args, data=None, timeout=10):
    result = subprocess.run(args, input=data, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout, check=True)
    return result.stdout.strip()


def docker(*args, **kwargs):
    return run("docker", *args, **kwargs)


def require(value, reason):
    if not value:
        raise ValueError(reason)


def inspect(name, template):
    return docker("inspect", "--format", template, name)


def active_slot():
    caddy = Path("/etc/caddy/Caddyfile").read_text()
    site = re.findall(r"(?ms)^craft\.emmm2315\.com \{(.*?)^\}", caddy)
    require(len(site) == 1, "ambiguous site")
    ports = re.findall(r"reverse_proxy 127\.0\.0\.1:(419[12])\b", site[0])
    require(len(ports) == 1, "ambiguous slot")
    return ports[0]


def slots():
    port = active_slot()
    current = (STATE / "current").read_text().strip()
    previous, old = (STATE / "previous").read_text().split()
    require(REV.fullmatch(current) and REV.fullmatch(old), "invalid revision")
    require({port, previous} == {"4191", "4192"}, "unexpected slots")
    return [(port, current), (previous, old)]


def pair(port, sha):
    names = ["craft-api-" + port, "craft-web-" + port]
    for part, name in zip(["api", "web"], names):
        template = ('{{.Name}} {{.State.Running}} {{index .Config.Labels "app"}} '
                    '{{index .Config.Labels "revision"}} {{.Config.Image}}')
        require(inspect(name, template) ==
                f"/{name} true campuscraft {sha} campuscraft-{part}:{sha}", "slot mismatch")
    return names


def fetch(url):
    return run("curl", "--noproxy", "*", "--fail", "--silent", "--max-time", "6",
               "--connect-timeout", "3", url, timeout=8)


def verified_backup(now):
    folders = sorted(p for p in STORE.iterdir() if re.fullmatch(r"craft-\d{8}T\d{6}Z", p.name)
                     and p.is_dir() and not p.is_symlink())
    require(folders, "no backups")
    folder = folders[-1]
    age = now - int((folder / "created").read_text())
    require(0 <= age < 8 * 3600, "backup age")
    manifest = (folder / "SHA256SUMS").read_text().splitlines()
    require(len(manifest) == 2, "incomplete backup")
    for line, filename in zip(manifest, ("db.dump.gpg", "config.tar.gpg")):
        checksum, name = line.split()
        path = folder / filename
        require(name == filename and not path.is_symlink() and path.is_file(), "invalid manifest")
        require(path.stat().st_size > 0, "empty archive")
        with path.open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == checksum, "checksum")
    return age


def eligible(groups, protected, used):
    # Keep active + rollback and, at minimum, the three newest pairs.
    complete = [s for s in groups if set(groups[s]["tags"]) == {"api", "web"}]
    keep = set(protected) | set(sorted(complete, key=lambda s: groups[s]["created"], reverse=True)[:3])
    for sha, group in groups.items():
        if sha in keep or set(group["tags"]) != {"api", "web"}:
            continue
        if any(image in used for _, image in group["tags"].values()):
            continue
        yield from group["tags"].values()


def sync_lock(exclusive):
    import fcntl  # Linux deployment only; policy tests are portable.
    lock = (ROOT / "sync.lock").open("a")
    try:
        mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        fcntl.flock(lock, mode | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        return None
    return lock


def cleanup(apply):
    # Let the deployer finish first. Never remove an image being staged.
    for _ in range(40):
        lock = sync_lock(True)
        if lock:
            break
        time.sleep(3)
    if not lock:
        raise SystemExit("Deployment still active; cleanup deferred")
    with lock:
        deployment = slots()
        for port, sha in deployment:
            pair(port, sha)
            require(fetch(f"http://127.0.0.1:{port}/revision.txt") == sha, "slot not ready")
        require(not (STATE / "paused").exists(), "deployment paused")
        verified_backup(int(time.time()))
        groups = {}
        for tag in docker("image", "ls", "--format", "{{.Repository}}:{{.Tag}}").splitlines():
            match = TAG.fullmatch(tag)
            if not match:
                continue
            part, sha = match.groups()
            info = json.loads(docker("image", "inspect", tag))[0]
            require(info["Config"]["Labels"].get("org.opencontainers.image.revision") == sha,
                    "image identity mismatch")
            group = groups.setdefault(sha, {"created": "", "tags": {}})
            group["created"] = max(group["created"], info["Created"])
            group["tags"][part] = (tag, info["Id"])
        used = set()
        containers = docker("ps", "-aq", "--no-trunc").splitlines()
        if containers:
            used.update(docker("inspect", "--format", "{{.Image}}", *containers).splitlines())
        targets = list(eligible(groups, [sha for _, sha in deployment], used))
        for tag, image in targets:
            print("REMOVE" if apply else "PLAN", tag, flush=True)
            if apply:
                require(slots() == deployment, "slot changed")
                require(docker("image", "inspect", "--format", "{{.Id}}", tag) == image,
                        "tag changed")
                docker("image", "rm", "--no-prune", tag, timeout=45)
        print(f"CampusCraft tagged images eligible={len(targets)} apply={apply}")
        if apply:
            atomic(OPS / "cleanup.ok", str(int(time.time())))


def atomic(path, text):
    tmp = path.with_suffix(path.suffix + ".new")
    tmp.write_text(text)
    tmp.replace(path)


def transitions(previous, faults):
    old = set(previous.get("faults", []))
    return sorted(faults - old), sorted(old - faults)


def latch_faults(previous, current, now):
    recent = {k: t for k, t in previous.items() if 0 <= now - t < 1200}
    recent.update({k: now for k in current})
    return recent


def check():
    now = int(time.time())
    faults, measures = set(), {}
    path = OPS / "status.json"
    old = json.loads(path.read_text()) if path.exists() else {}

    def probe(label, fn):
        try:
            fn()
        except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError):
            faults.add(label)

    def database():
        require(inspect("craft-db", '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Name}}{{end}}{{end}}') == "craft-pg-data", "db identity")
        row = docker("exec", "craft-db", "psql", "-X", "-v", "ON_ERROR_STOP=1", "-U", "craft",
                     "-d", "craft", "-Atc", "SET statement_timeout='3s'; SELECT count(*),"
                     "current_setting('max_connections')::int,pg_database_size(current_database()) "
                     "FROM pg_stat_activity WHERE datname=current_database()").splitlines()[-1]
        used, limit, size = map(int, row.split("|"))
        measures.update(db_connections=used, db_max=limit, db_bytes=size)
        require(used < limit * 0.85, "connections")

    def disk():
        free = shutil.disk_usage(ROOT).free
        measures["free_bytes"] = free
        measures["backup_bytes"] = sum(p.stat().st_size for p in STORE.glob("craft-*/*.gpg"))
        require(free > 4 * 1024**3 and os.statvfs(ROOT).f_favail > 50000, "disk")
        require(measures["backup_bytes"] < 1024 * MIB, "backup usage")

    def backup():
        measures["backup_age_s"] = verified_backup(now)
        require((OPS / "backup.key").stat().st_mode & 0o777 == 0o600, "key permissions")

    def recent(path, days):
        age = now - int((OPS / path).read_text().split()[0])
        measures[path.split(".")[0] + "_age_s"] = age
        require(0 <= age < days * 86400, "stale")

    def release():
        run("systemctl", "is-active", "--quiet", "craft-monitor.timer")
        for job in ("release", "backup", "restore", "cleanup"):
            run("systemctl", "is-active", "--quiet", f"craft-{job}.timer")
            require(run("systemctl", "show", "-p", "Result", "--value",
                        f"craft-{job}.service") == "success", "unit failure")
        require(not (STATE / "paused").exists(), "paused")

    def public():
        require(fetch(SITE + "/revision.txt") == (STATE / "current").read_text().strip(), "version")
        require('id="app"' in fetch(SITE + "/login"), "missing SPA")
        require(isinstance(json.loads(fetch(SITE + "/api/v1/categories")), list), "bad JSON")

    def resources():
        # Only the active application pair and its own DB, never host-wide process stats.
        port, sha = slots()[0]
        stats = {}
        measures["containers"] = stats
        high = False
        for name in [*pair(port, sha), "craft-db"]:
            identity, restarts = inspect(name, "{{.Id}} {{.RestartCount}}").split()
            require(re.fullmatch("[0-9a-f]{64}", identity), "invalid container ID")
            cg = Path("/sys/fs/cgroup/system.slice") / ("docker-" + identity + ".scope")
            used = int((cg / "memory.current").read_text())
            limit = int((cg / "memory.max").read_text())
            cache = dict(line.split() for line in (cg / "memory.stat").read_text().splitlines())
            working = max(0, used - int(cache.get("inactive_file", 0)))
            prior = old.get("metrics", {}).get("containers", {}).get(name, {})
            if prior.get("id") != identity[:12]:
                prior = {}
            restart_count = int(restarts)
            spike = restart_count - prior.get("restarts", restart_count)
            stats[name] = {"id": identity[:12], "working_bytes": working, "limit": limit,
                           "restarts": restart_count}
            high |= working > limit * 0.9 or spike > 0
        require(not high, "memory or restart")

    def logs():
        port, sha = slots()[0]
        api, web = pair(port, sha)
        sizes = {}
        for name in (api, web, "craft-db"):
            path = inspect(name, "{{.LogPath}}")
            if path:
                sizes[name] = Path(path).stat().st_size
        measures["log_bytes"] = sizes
        require(all(n < 100 * MIB for n in sizes.values()), "large log")
        records = subprocess.run(["docker", "logs", "--since", "5m", "--tail", "2000", api],
                                 capture_output=True, text=True, check=True, timeout=10)
        errors = 0
        for line in (records.stdout + "\n" + records.stderr).splitlines():
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict) and record.get("msg") == "http" and record.get("status", 0) >= 500:
                errors += 1
        measures["http_5xx"] = errors
        require(errors < 5, "5xx")

    def standby():
        port, sha = slots()[1]
        pair(port, sha)
        require(fetch(f"http://127.0.0.1:{port}/revision.txt") == sha, "standby")

    probe("database", database)
    probe("disk", disk)
    probe("backup", backup)
    probe("restore", lambda: recent("restore.ok", 8))
    probe("cleanup", lambda: recent("cleanup.ok", 2))
    probe("timers", release)
    probe("https", public)
    probe("runtime", logs)
    probe("runtime", resources)
    probe("standby", standby)
    opened, closed = transitions(old, faults)
    if opened:
        print("<3>ALERT", ",".join(opened), flush=True)
    if closed:
        print("<5>RECOVERED", ",".join(closed), flush=True)
    # A short outage must survive until the next external health run.
    recent_faults = latch_faults(old.get("last_failure", {}), faults, now)
    state = {"checked": now, "faults": sorted(faults), "metrics": measures,
             "last_failure": recent_faults}
    atomic(path, json.dumps(state, indent=2) + "\n")
    history = OPS / "history.jsonl"
    if history.exists() and history.stat().st_size > 4 * MIB:
        history.replace(OPS / "history.previous.jsonl")
    with history.open("a") as stream:
        stream.write(json.dumps(state, separators=(",", ":")) + "\n")
    # Only an integer timestamp and fixed category codes leave the server.
    payload = json.dumps({"checked": now, "faults": sorted(recent_faults)}) + "\n"
    port = active_slot()
    web = "craft-web-" + port
    require(inspect(web, '{{index .Config.Labels "app"}}') == "campuscraft", "wrong web")
    docker("exec", "-i", web, "sh", "-ec",
           "cd /usr/share/nginx/html; cat > .health.tmp; mv .health.tmp craft-health.json", data=payload)
    return int(bool(faults))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["monitor", "cleanup", "status"])
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.action == "monitor":
        lock = sync_lock(False)
        if lock:
            with lock:
                sys.exit(check())
        print("Deployment or maintenance in progress; retaining previous heartbeat")
    elif args.action == "cleanup":
        cleanup(args.apply)
    else:
        print((OPS / "status.json").read_text())
