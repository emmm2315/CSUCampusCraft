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
from datetime import datetime
from pathlib import Path

import retention

ROOT = Path("/opt/campuscraft")
STATE = ROOT / "deployment"
OPS = ROOT / "ops"
STORE = Path("/var/backups/campuscraft")
REV = re.compile(r"[0-9a-f]{40}")
TAG = re.compile(r"campuscraft-(api|web):([0-9a-f]{40})")
SITE = "https://craft.emmm2315.com"
REPO = "emmm2315/CSUCampusCraft"
HEALTH_RUNS = (f"https://api.github.com/repos/{REPO}/actions/workflows/"
               "campus-health.yml/runs?branch=main&status=failure&per_page=8")
MIB = 1024 ** 2
FAULTS = {"database", "disk", "backup", "restore", "cleanup", "timers", "https", "runtime", "standby"}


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


def proxy_match(caddy):
    site = list(re.finditer(r"(?ms)^craft\.emmm2315\.com \{(.*?)^\}", caddy))
    require(len(site) == 1, "ambiguous site")
    pattern = re.compile(r"(?m)^[ \t]*reverse_proxy[ \t]+127\.0\.0\.1:(419[12])(?=\s|$)")
    ports = list(pattern.finditer(caddy, *site[0].span(1)))
    require(len(ports) == 1, "ambiguous slot")
    return ports[0]


def active_slot():
    return proxy_match(Path("/etc/caddy/Caddyfile").read_text()).group(1)


def reroute(caddy, current, target):
    port = proxy_match(caddy)
    require(port.group(1) == current and {current, target} == {"4191", "4192"}, "unexpected route")
    return caddy[:port.start(1)] + target + caddy[port.end(1):]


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
    folders = retention.folders(STORE)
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
        print("Deployment still active; cleanup deferred")
        return
    with lock:
        if (STATE / "paused").exists():
            print("Deployment paused; cleanup deferred")
            return
        deployment = slots()
        for port, sha in deployment:
            pair(port, sha)
            require(fetch(f"http://127.0.0.1:{port}/revision.txt") == sha, "slot not ready")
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
    with tmp.open("w") as output:
        output.write(text)
        output.flush()
        os.fsync(output.fileno())
    tmp.replace(path)


def transitions(previous, faults):
    old = set(previous.get("faults", []))
    return sorted(faults - old), sorted(old - faults)


def last_failed_probe(now):
    # Read public metadata only. A previous success, cancellation, unrelated CI
    # failure or a run that began before detection cannot acknowledge an alarm.
    newest = 0
    try:
        for item in json.loads(fetch(HEALTH_RUNS))["workflow_runs"]:
            if (item.get("repository", {}).get("full_name") != REPO
                    or item.get("path") != ".github/workflows/campus-health.yml"
                    or item.get("head_branch") != "main" or item.get("run_attempt") != 1
                    or item.get("status") != "completed" or item.get("conclusion") != "failure"
                    or item.get("event") not in ("schedule", "workflow_dispatch")
                    or item.get("actor", {}).get("login") != REPO.split("/")[0]):
                continue
            start = datetime.fromisoformat(item["run_started_at"])
            if start.tzinfo and newest < start.timestamp() <= now:
                newest = int(start.timestamp())
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError,
            subprocess.SubprocessError):
        return 0
    return newest


def latch_faults(previous, current, now, ongoing=()):
    # Keep one start time per incident. The next scheduled workflow can be
    # hours late. Query GitHub only while a recovered incident awaits a run.
    pending = {k: min(t, now) for k, t in previous.items()}
    for code in current:
        if code not in ongoing or code not in pending:
            pending[code] = now
    if pending.keys() - current:
        acknowledged = last_failed_probe(now)
        pending = {k: t for k, t in pending.items() if k in current or t >= acknowledged}
    return pending


def heartbeat_gap(old, now):
    checked = old.get("checked")
    return type(checked) is int and now - checked > 600


def prior_state(path, faults):
    if not path.exists():
        return {}
    try:
        state = json.loads(path.read_text())
        require(isinstance(state, dict), "status object")
        codes = state.get("faults")
        require(isinstance(codes, list) and set(codes) <= FAULTS, "fault codes")
        last = state.get("last_failure", {})
        require(isinstance(last, dict) and set(last) <= FAULTS and
                all(type(t) is int for t in last.values()), "incident timestamps")
        metrics = state.get("metrics", {})
        require(isinstance(metrics, dict) and isinstance(metrics.get("containers", {}), dict),
                "metrics")
        return state
    except (OSError, ValueError, TypeError, RecursionError):
        # Rebuild from live probes, report the loss of history once and never publish its contents.
        faults.add("runtime")
        return {}


def memory_limit(raw):
    return None if raw.strip() == "max" else int(raw)


def sample_container(name, prior, stats):
    identity, restarts = inspect(name, "{{.Id}} {{.RestartCount}}").split()
    require(re.fullmatch("[0-9a-f]{64}", identity), "invalid container ID")
    if not isinstance(prior, dict) or prior.get("id") != identity[:12]:
        prior = {}
    count = int(restarts)
    previous = prior.get("restarts", 0)
    # Keep the restart baseline even if reading this container's cgroup fails.
    stats[name] = {"id": identity[:12], "restarts": count}
    cg = Path("/sys/fs/cgroup/system.slice") / ("docker-" + identity + ".scope")
    used = int((cg / "memory.current").read_text())
    limit = memory_limit((cg / "memory.max").read_text())
    cache = dict(line.split() for line in (cg / "memory.stat").read_text().splitlines())
    working = max(0, used - int(cache.get("inactive_file", 0)))
    stats[name].update(working_bytes=working, limit=limit)
    # Preserve this sample even when the prior counter was corrupt.
    require(type(previous) is int and 0 <= previous and count <= previous, "restart counter")
    require(limit is None or working <= limit * 0.9, "memory")


def saved_heartbeat():
    state = prior_state(OPS / "status.json", set())
    require(type(state.get("checked")) is int, "invalid heartbeat")
    codes = set(state["faults"]) | set(state.get("last_failure", {}))
    return json.dumps({"checked": state["checked"], "faults": sorted(codes)})


def check():
    now = int(time.time())
    faults, measures = set(), {}
    path = OPS / "status.json"
    old = prior_state(path, faults)
    if heartbeat_gap(old, now):
        faults.add("timers")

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
        paths = (ROOT, STORE, Path("/var/lib/docker"))
        free = min(shutil.disk_usage(p).free for p in paths)
        measures["free_bytes"] = free
        staging = [p for p in STORE.glob(".staging-*") if not p.is_symlink() and p.is_dir()]
        measures["backup_bytes"] = sum(p.stat().st_size for d in retention.folders(STORE) + staging
                                       for p in d.glob("*.gpg") if not p.is_symlink())
        require(free > 4 * 1024**3 and all(os.statvfs(p).f_favail > 50000 for p in paths), "disk")
        require(all(now - p.stat().st_mtime < 1200 for p in staging), "abandoned backup")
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
        previous = old.get("metrics", {}).get("containers", {})
        for name in [*pair(port, sha), "craft-db"]:
            probe("runtime", lambda n=name: sample_container(n, previous.get(n), stats))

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
    recent_faults = latch_faults(old.get("last_failure", {}), faults, now, old.get("faults", []))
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
