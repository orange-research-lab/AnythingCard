"""Create, verify and retain Compose snapshots from a host scheduler."""

import argparse
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

DEPLOY = Path(__file__).resolve().parent
SNAPSHOT = re.compile(r"anythingcard-([0-9]{8}T[0-9]{6}Z)-[A-Za-z0-9]{6}")
MARKER = ".scheduled-backup"


def snapshot_time(path: Path) -> datetime | None:
    match = SNAPSHOT.fullmatch(path.name)
    if not match:
        return None
    try:
        return datetime.strptime(match[1], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def rotate(destination: Path, retain_days: int, current: Path) -> None:
    now = datetime.now(timezone.utc)
    for path in destination.iterdir():
        if path == current or path.is_symlink() or not path.is_dir():
            continue
        created = snapshot_time(path)
        marker = path / MARKER
        if created and (now - created).days >= retain_days and marker.is_file() and not marker.is_symlink():
            shutil.rmtree(path)
            print(f"Removed expired snapshot: {path}", file=sys.stderr)


def backup(destination: Path, project: Path, retain_days: int, env: dict[str, str]) -> Path:
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (destination / ".scheduled-backup.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"A scheduled backup is already running for {destination}") from None

        # Stage on the destination filesystem so only verified snapshots become visible.
        with TemporaryDirectory(prefix=".staging-", dir=destination) as staging:
            subprocess.run(["sh", str(DEPLOY / "backup.sh"), staging], cwd=project, env=env, check=True,
                           stdout=sys.stderr, stdin=subprocess.DEVNULL)
            entries = list(Path(staging).iterdir())
            if len(entries) != 1 or entries[0].is_symlink() or not entries[0].is_dir() or not snapshot_time(entries[0]):
                raise RuntimeError("Backup did not produce exactly one named snapshot")
            snapshot = entries[0]
            subprocess.run(["sh", str(DEPLOY / "restore.sh"), "--check", str(snapshot)],
                           cwd=project, env=env, check=True, stdout=sys.stderr, stdin=subprocess.DEVNULL)
            (snapshot / MARKER).touch()
            published = destination / snapshot.name
            if published.exists() or published.is_symlink():
                raise RuntimeError(f"Snapshot already exists: {published}")
            snapshot.rename(published)
        rotate(destination, retain_days, published)
        return published


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="directory dedicated to backups of this Compose project")
    parser.add_argument("--project-dir", type=Path, default=Path.cwd(), help="Compose project directory")
    parser.add_argument("--compose-file", type=Path, action="append", help="Compose file relative to the project directory (repeatable)")
    parser.add_argument("--retain-days", type=int, default=30, help="retention in days (default: 30)")
    args = parser.parse_args()
    if args.retain_days < 1:
        parser.error("--retain-days must be positive")
    project = args.project_dir.resolve()
    env = os.environ.copy()
    if args.compose_file:
        env["COMPOSE_FILE"] = env.get("COMPOSE_PATH_SEPARATOR", os.pathsep).join(
            str((project / file).resolve()) for file in args.compose_file
        )
    try:
        print(backup(args.destination.resolve(), project, args.retain_days, env))
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Scheduled backup failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
