"""Compose snapshot worker. Only the offline restore operator needs an age identity."""
import configparser
import fcntl
import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

ROOT = Path("/backups")
MEDIA = Path("/app/media")
CONFIG = Path("/app/config")
FILES = ("database.dump", "media.tar.gz", "config.tar.gz", "versions.txt")


def run(*args, **kwargs):
    return subprocess.run(args, check=True, timeout=3600, **kwargs)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pack(root, target):
    with tarfile.open(target, "w:gz") as archive:
        for path in root.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError("Unsafe volume entry")
            archive.add(path, arcname=path.relative_to(root), recursive=False)


def snapshot(folder):
    if not (CONFIG / "settings.json").is_file():
        raise RuntimeError("Installation incomplete")
    env = dict(os.environ)
    if not env.get("PGPASSWORD"):
        env["PGPASSWORD"] = Path("/run/dac-db/password").read_text().strip()
    with (MEDIA / ".backup.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        run("pg_dump", "-Fc", "-f", folder / FILES[0], env=env)
        pack(MEDIA, folder / FILES[1])
        pack(CONFIG, folder / FILES[2])
        sql = "SELECT 'PostgreSQL ' || current_setting('server_version'), 'Alembic ' || version_num FROM alembic_version"
        info = run("psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-c", sql, env=env, stdout=subprocess.PIPE)
        (folder / FILES[3]).write_bytes(info.stdout)
    run("pg_restore", "--exit-on-error", "--file=/dev/null", folder / FILES[0])
    for file in FILES[1:3]:
        run("gzip", "-t", folder / file)
        run("tar", "-tzf", folder / file, stdout=subprocess.DEVNULL)
    (folder / "SHA256SUMS").write_text("".join(f"{digest(folder / f)}  {f}\n" for f in FILES))
    run("sha256sum", "-c", "SHA256SUMS", cwd=folder)


def transport(destination):
    url = urlsplit(destination)
    if url.scheme in ("http", "https"):
        if not url.hostname or url.username or url.password or url.query or url.fragment:
            raise ValueError("Use a plain base URL and separate credentials")
        curl = ["curl", "--silent", "--fail", "--globoff", "--max-time", "3300"]
        if Path("/keys/netrc").exists():
            if url.scheme != "https":
                raise ValueError("HTTP credentials require HTTPS")
            curl += ["--netrc-file", "/keys/netrc"]

        def put(path):
            remote = destination.rstrip("/") + "/" + path.name
            result = run(*curl, "-T", path, "-o", "/dev/null", "-w", "%{http_code}", remote, stdout=subprocess.PIPE)
            if not result.stdout.startswith(b"2"):
                raise RuntimeError("Upload rejected")
            return [*curl, remote]
        return put
    if not destination.startswith("vault:"):
        raise ValueError("Expected vault:bucket/path")
    config = configparser.ConfigParser(interpolation=None)
    config.read("/keys/rclone.conf")
    remote = config["vault"]
    if remote["type"] not in {"sftp", "ftp", "s3", "webdav"}:
        raise ValueError("Unsupported remote")
    if remote["type"] == "sftp" and (
        remote.get("known_hosts_file") != "/keys/known_hosts" or remote.get("key_file") != "/keys/id"
        or any(remote.get(k) for k in ("pass", "ssh", "key_pem"))
    ):
        raise ValueError("SFTP requires a pinned host and key")
    if remote.getboolean("no_check_certificate", False):
        raise ValueError("TLS verification required")
    cli = ["rclone", "--config", "/keys/rclone.conf", "--retries", "2", "--low-level-retries", "2", "--contimeout", "15s", "--timeout", "60s"]

    def put(path):
        target = destination.rstrip("/") + "/" + path.name
        run(*cli, "copyto", "--immutable", path, target, stderr=subprocess.DEVNULL)
        return [*cli, "cat", target]
    return put


def replicate(folder, destination):
    put = transport(destination)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        encrypted = Path(tmp) / (folder.name + ".tar.age")
        with subprocess.Popen(["age", "-R", "/keys/recipients", "-o", encrypted], stdin=subprocess.PIPE) as age:
            with tarfile.open(fileobj=age.stdin, mode="w|") as archive:
                archive.add(folder, arcname=folder.name)
            age.stdin.close()
            if age.wait():
                raise RuntimeError("Encryption failed")
        checksum = digest(encrypted)
        with subprocess.Popen(put(encrypted), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as reader:
            received = hashlib.file_digest(reader.stdout, "sha256").hexdigest()
            if reader.wait() or received != checksum:
                raise RuntimeError("Remote verification failed")
        marker = encrypted.with_suffix(".age.sha256")
        marker.write_text(f"{checksum}  {encrypted.name}\n")
        result = run(*put(marker), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if result.stdout != marker.read_bytes():
            raise RuntimeError("Remote marker mismatch")


def backup():
    days = int(os.getenv("RETAIN_DAYS", "30"))
    if days < 1:
        raise ValueError("Invalid retention")
    with (ROOT / ".scheduled-backup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        name = datetime.now(timezone.utc).strftime("anythingcard-%Y%m%dT%H%M%SZ-") + secrets.token_hex(6)
        current = ROOT / name
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            stage = Path(tmp) / name
            stage.mkdir()
            snapshot(stage)
            (stage / ".worker").touch()
            stage.rename(current)
        print("Local snapshot verified", name)
        if destination := os.getenv("DESTINATION"):
            replicate(current, destination)
            print("Remote snapshot verified", name)
        for old in ROOT.iterdir():
            if old == current or old.is_symlink() or not re.fullmatch(r"anythingcard-\d{8}T\d{6}Z-[a-f0-9]{12}", old.name):
                continue
            if (old / ".worker").is_file() and old.stat().st_mtime < time.time() - days * 86400:
                shutil.rmtree(old)


if __name__ == "__main__":
    os.umask(0o077)
    interval = int(os.getenv("INTERVAL_HOURS", "24"))
    if interval < 1 or sys.argv[1:] not in (["once"], ["schedule"]):
        sys.exit("Expected schedule or once and a positive interval")
    while True:
        try:
            backup()
        except Exception as exc:
            print("Backup failed:", type(exc).__name__, file=sys.stderr)
            if sys.argv[1] == "once":
                sys.exit(1)
        if sys.argv[1] == "once":
            break
        time.sleep(interval * 3600)
