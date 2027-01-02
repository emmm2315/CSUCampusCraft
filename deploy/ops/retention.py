"""Keep all successful dumps for seven days, then one per UTC day to 30 days."""
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

STAMP = "craft-%Y%m%dT%H%M%SZ"
FILES = {"SHA256SUMS", "db.dump.gpg", "revision", "created"}


def valid_name(name):
    if not re.fullmatch(r"craft-[0-9]{8}T[0-9]{6}Z", name):
        return False
    try:
        datetime.strptime(name, STAMP)
    except ValueError:
        return False
    return True


def folders(store):
    return sorted(p for p in store.iterdir()
                  if valid_name(p.name) and not p.is_symlink() and p.is_dir())


def expired(names, now):
    days = set()
    for index, name in enumerate(sorted(filter(valid_name, names), reverse=True)):
        stamp = datetime.strptime(name, STAMP).replace(tzinfo=timezone.utc)
        if index >= 2 and (now - stamp > timedelta(days=30) or
                           (now - stamp > timedelta(days=7) and stamp.date() in days)):
            yield name
        days.add(stamp.date())


def complete(path):
    return (valid_name(path.name)
            and not path.is_symlink() and path.is_dir()
            and {f.name for f in path.iterdir()} in (FILES, FILES | {"config.tar.gpg"})
            and all(f.is_file() and not f.is_symlink() for f in path.iterdir()))


if __name__ == "__main__":
    store = Path(sys.argv[1])
    if store.resolve() != Path("/var/backups/campuscraft") or store.is_symlink():
        raise SystemExit("Unexpected backup directory")
    candidates = [p.name for p in store.iterdir() if complete(p)]
    for name in expired(candidates, datetime.now(timezone.utc)):
        folder = store / name
        if not complete(folder):
            raise SystemExit("Backup changed during retention")
        for f in folder.iterdir():
            f.unlink()
        folder.rmdir()
        print("Expired", name)
