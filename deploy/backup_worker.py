"""Compose snapshot worker. Only the offline restore operator needs an age identity."""
import configparser
import json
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
    kwargs.setdefault("stderr", subprocess.DEVNULL)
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


def ssh_transport(destination, remove=None):
    # Only operator profiles may supply endpoints. No shell parsing of user input.
    match = re.fullmatch(r"(scp|rsync)://([a-z_][a-z0-9_-]*)@([A-Za-z0-9][A-Za-z0-9.-]*)(?::([0-9]{1,5}))?(/[A-Za-z0-9_./-]+)", destination)
    if not match or ".." in Path(match[5]).parts:
        raise ValueError("Invalid SSH profile")
    protocol, user, host, port, directory = match.groups()
    endpoint = f"{user}@{host}:{directory.rstrip('/')}/"
    options = ["-F", "/dev/null", "-i", "/keys/id", "-o", "IdentitiesOnly=yes",
               "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
               "-o", "GlobalKnownHostsFile=/dev/null", "-o", "UserKnownHostsFile=/keys/known_hosts",
               "-o", "ConnectTimeout=15", "-o", "Port=" + (port or "22")]

    if remove:
        run("ssh", *options, f"{user}@{host}", "rm", "-f", "--", directory.rstrip("/") + "/" + remove,
            stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        return

    def transfer(path, download=False):
        target = endpoint + path.name
        args = [target, path] if download else [path, target]
        if protocol == "scp":
            run("scp", "-O", "-q", *options, *args, stderr=subprocess.DEVNULL)
        else:
            run("rsync", "--timeout=120", "-e", " ".join(["ssh", *options]), *args,
                stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)

    def put(path):
        transfer(path)
        check = path.parent / "readback"
        check.mkdir(exist_ok=True)
        copy = check / path.name
        transfer(copy, True)
        return ["cat", copy]
    return put


def remove_remote(destination, filename):
    if not re.fullmatch(NAME.pattern + r"\.tar\.age(?:\.sha256)?", filename):
        raise ValueError("Unexpected object name")
    transport(destination, remove=filename)


def transport(destination, remove=None):
    if destination.startswith(("scp://", "rsync://")):
        return ssh_transport(destination, remove)
    url = urlsplit(destination)
    if url.scheme in ("http", "https"):
        if not url.hostname or url.username or url.password or url.query or url.fragment:
            raise ValueError("Use a plain base URL and separate credentials")
        curl = ["curl", "--silent", "--fail", "--globoff", "--max-time", "3300"]
        if Path("/keys/netrc").exists():
            if url.scheme != "https":
                raise ValueError("HTTP credentials require HTTPS")
            curl += ["--netrc-file", "/keys/netrc"]

        if remove:
            result = run(*curl, "-X", "DELETE", "-o", "/dev/null", "-w", "%{http_code}",
                         destination.rstrip("/") + "/" + remove, stdout=subprocess.PIPE)
            if not result.stdout.startswith(b"2"):
                raise RuntimeError("Delete rejected")
            return

        def put(path):
            remote = destination.rstrip("/") + "/" + path.name
            result = run(*curl, "-T", path, "-o", "/dev/null", "-w", "%{http_code}", remote, stdout=subprocess.PIPE)
            if not result.stdout.startswith(b"2"):
                raise RuntimeError("Upload rejected")
            return [*curl, remote]
        return put
    alias, separator, path = destination.partition(":")
    if not separator or not re.fullmatch("[a-z][a-z0-9_-]{0,39}", alias) or ".." in Path(path).parts:
        raise ValueError("Invalid storage alias")
    config = configparser.ConfigParser(interpolation=None)
    config.read("/keys/rclone.conf")
    remote = config[alias]
    if remote["type"] not in {"sftp", "ftp", "s3", "webdav"}:
        raise ValueError("Unsupported remote")
    if remote["type"] == "sftp" and (
        remote.get("known_hosts_file") != "/keys/known_hosts" or remote.get("key_file") != "/keys/id"
        or any(remote.get(k) for k in ("pass", "ssh", "key_pem"))
    ):
        raise ValueError("SFTP requires a pinned host and key")
    if remote.getboolean("no_check_certificate", False) or remote.getboolean("no_check_cert", False):
        raise ValueError("TLS verification required")
    cli = ["rclone", "--config", "/keys/rclone.conf", "--retries", "2", "--low-level-retries", "2", "--contimeout", "15s", "--timeout", "60s"]

    if remove:
        run(*cli, "deletefile", destination.rstrip("/") + "/" + remove, stderr=subprocess.DEVNULL)
        return

    def put(path):
        target = destination.rstrip("/") + "/" + path.name
        run(*cli, "copyto", "--immutable", path, target, stderr=subprocess.DEVNULL)
        return [*cli, "cat", target]
    return put


def encrypt(folder, encrypted):
    with subprocess.Popen(["age", "-R", "/keys/recipients", "-o", encrypted], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL) as age:
        with tarfile.open(fileobj=age.stdin, mode="w|") as archive:
            archive.add(folder, arcname=folder.name)
        age.stdin.close()
        if age.wait():
            raise RuntimeError("Encryption failed")


def replicate(folder, destination):
    put = transport(destination)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        encrypted = Path(tmp) / (folder.name + ".tar.age")
        encrypt(folder, encrypted)
        checksum = digest(encrypted)
        downloaded = Path(tmp) / "download"
        with downloaded.open("wb") as out:
            run(*put(encrypted), stdout=out)
        if digest(downloaded) != checksum:
            raise RuntimeError("Remote verification failed")
        marker = encrypted.with_suffix(".age.sha256")
        marker.write_text(f"{checksum}  {encrypted.name}\n")
        with downloaded.open("wb") as out:
            run(*put(marker), stdout=out)
        if digest(downloaded) != digest(marker):
            raise RuntimeError("Remote marker mismatch")


CONTROL = Path("/control")
KEYS = Path("/keys")
NAME = re.compile(r"anythingcard-\d{8}T\d{6}Z-[a-f0-9]{12}")


def read(path, default=None):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as tmp:
        json.dump(data, tmp)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


def profiles():
    options = {"local": {"destination": ""}}
    if os.getenv("DESTINATION"):
        options["default"] = {"destination": os.environ["DESTINATION"]}
    for name, item in read(KEYS / "profiles.json", {}).items():
        if not re.fullmatch("[a-z][a-z0-9_-]{0,39}", name) or name in ("local", "default"):
            raise ValueError("Invalid profile")
        if not isinstance(item.get("destination"), str) or not item["destination"]:
            raise ValueError("Missing destination")
        options[name] = item
    return options


def policy():
    return read(CONTROL / "policy.json", {
        "profile": "default" if os.getenv("DESTINATION") else "local",
        "hours": int(os.getenv("INTERVAL_HOURS", "24")),
        "days": int(os.getenv("RETAIN_DAYS", "30")), "keep": 0,
    })


def validate(plan, options):
    selected = options[plan["profile"]]
    for key, minimum, maximum in (("hours", 0, 8760), ("days", 1, 36500), ("keep", 0, 10000)):
        if type(plan[key]) is not int or not minimum <= plan[key] <= maximum:
            raise ValueError("Invalid policy")
    if plan["keep"] and selected.get("allow_delete") is not True:
        raise ValueError("Deletion disabled")
    return selected["destination"]


def remote_rotation(profile, destination, name, keep):
    # Never enumerate a remote directory. Only track objects created while opted in.
    if not keep:
        return
    scope = hashlib.sha256((profile + "\n" + destination).encode())
    for filename in ("rclone.conf", "known_hosts", "recipients"):
        path = KEYS / filename
        if path.is_file():
            scope.update(path.read_bytes())
    journal = ROOT / (".rotation-" + scope.hexdigest())
    entries = read(journal, [])
    if not all(isinstance(n, str) and NAME.fullmatch(n) for n in entries):
        raise ValueError("Invalid journal")
    entries.append(name)
    write(journal, entries)
    while len(entries) > keep:
        old = entries[0]
        if old == name:
            raise ValueError("Duplicate snapshot")
        for suffix in (".tar.age.sha256", ".tar.age"):
            remove_remote(destination, old + suffix)
        entries.pop(0)
        write(journal, entries)


def backup(plan, phase):
    destination = validate(plan, profiles())
    with (ROOT / ".scheduled-backup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        name = snapshot_name()
        current = ROOT / name
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            stage = Path(tmp) / name
            stage.mkdir()
            snapshot(stage)
            (stage / ".worker").touch()
            stage.rename(current)
        print("Local snapshot verified", name)
        if destination:
            phase("upload")
            replicate(current, destination)
            print("Remote snapshot verified", name)
            phase("rotation")
            remote_rotation(plan["profile"], destination, name, plan["keep"])
        phase("rotation")
        for old in ROOT.iterdir():
            if old == current or old.is_symlink() or not NAME.fullmatch(old.name):
                continue
            if (old / ".worker").is_file() and old.stat().st_mtime < time.time() - plan["days"] * 86400:
                shutil.rmtree(old)
        return name


def snapshot_name():
    return datetime.now(timezone.utc).strftime("anythingcard-%Y%m%dT%H%M%SZ-") + secrets.token_hex(6)


def schedule(once):
    with (CONTROL / "scheduler.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = read(CONTROL / "state.json", {"status": "idle", "last": 0, "success": 0})

        def publish(status):
            state["status"] = status
            if read(CONTROL / "state.json") != state:
                write(CONTROL / "state.json", state)

        if state["status"] in ("snapshot", "upload", "rotation"):
            state["last"] = int(time.time())
            publish("interrupted")
        while True:
            try:
                opts = profiles()
                plan = policy()
                state["profiles"] = {k: v.get("allow_delete") is True for k, v in opts.items()}
                state["policy"] = plan
                validate(plan, opts)
                if state["status"] == "config":
                    state["status"] = "idle"
            except (KeyError, TypeError, AttributeError, OSError, ValueError):
                publish("config")
                if once:
                    return 1
                time.sleep(5)
                continue
            publish(state["status"])
            queued = CONTROL / "run"
            due = plan["hours"] and time.time() >= state["last"] + plan["hours"] * 3600
            if once or queued.exists() or due:
                with (CONTROL / "submit.lock").open("a") as submit_lock:
                    fcntl.flock(submit_lock, fcntl.LOCK_EX)
                    if policy() != plan:
                        continue
                    publish("snapshot")
                    queued.unlink(missing_ok=True)
                try:
                    name = backup(plan, publish)
                except Exception:
                    state["last"] = int(time.time())
                    print("Backup failed:", state["status"], file=sys.stderr)
                    publish("error_" + state["status"])
                    if once:
                        return 1
                else:
                    state["last"] = state["success"] = int(time.time())
                    state["name"] = name
                    publish("ok")
                    if once:
                        return 0
            time.sleep(3)


def cold():
    # The caller has stopped all writers. PostgreSQL stays up only to take a logical dump.
    with (CONTROL / "scheduler.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            stage = Path(tmp) / snapshot_name()
            stage.mkdir()
            snapshot(stage)
            deployment = stage / "deployment"
            deployment.mkdir()
            for filename in ("compose.json", "images.txt", "version.txt"):
                shutil.copyfile(Path("/metadata") / filename, deployment / filename)
            if Path("/extra").is_dir():
                pack(Path("/extra"), deployment / "operator.tar.gz")
            write(deployment / "policy.json", policy())
            encrypted = Path(tmp) / (stage.name + ".tar.age")
            encrypt(stage, encrypted)
            marker = encrypted.with_suffix(".age.sha256")
            marker.write_text(f"{digest(encrypted)}  {encrypted.name}\n")
            encrypted.rename(ROOT / encrypted.name)
            marker.rename(ROOT / marker.name)
            print(encrypted.name, flush=True)


def unseal(filename):
    # Accept existing 1.4 worker exports too. The age identity is mounted for this command only.
    name = filename.removesuffix(".tar.age")
    if not NAME.fullmatch(name) or filename != name + ".tar.age":
        raise ValueError("Unexpected snapshot name")
    encrypted = ROOT / filename
    marker = ROOT / (filename + ".sha256")
    if encrypted.is_symlink() or marker.read_text() != f"{digest(encrypted)}  {filename}\n":
        raise ValueError("Digest mismatch")
    destination = ROOT / ("recovered-" + name)
    if destination.exists():
        raise ValueError("Destination exists")
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        plain = Path(tmp) / "data.tar"
        run("age", "-d", "-i", "/identity", "-o", plain, encrypted)
        allowed = {*FILES, "SHA256SUMS", ".worker", "deployment/compose.json",
                   "deployment/images.txt", "deployment/version.txt", "deployment/policy.json",
                   "deployment/operator.tar.gz"}
        stage = Path(tmp) / name
        stage.mkdir()
        with tarfile.open(plain, "r:") as archive:
            for item in archive:
                if item.isdir() and item.name in (name, name + "/deployment"):
                    continue
                prefix = name + "/"
                if not item.isfile() or not item.name.startswith(prefix) or item.name[len(prefix):] not in allowed:
                    raise ValueError("Unexpected archive entry")
                target = stage / item.name[len(prefix):]
                target.parent.mkdir(exist_ok=True)
                with target.open("xb") as out:
                    shutil.copyfileobj(archive.extractfile(item), out)
        expected = "".join(f"{digest(stage / f)}  {f}\n" for f in FILES)
        if (stage / "SHA256SUMS").read_text() != expected:
            raise ValueError("Invalid snapshot")
        run("pg_restore", "--exit-on-error", "--file=/dev/null", stage / FILES[0])
        for file in FILES[1:3]:
            run("gzip", "-t", stage / file)
            with tarfile.open(stage / file, "r:gz") as archive:
                for item in archive:
                    if not (item.isdir() or item.isfile()) or item.name.startswith("/") or ".." in Path(item.name).parts:
                        raise ValueError("Unsafe member")
        stage.rename(destination)
    print(destination.name)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        if sys.argv[1:] in (["once"], ["schedule"]):
            sys.exit(schedule(sys.argv[1] == "once"))
        elif sys.argv[1:] == ["cold"]:
            cold()
        elif len(sys.argv) == 3 and sys.argv[1] == "unseal":
            unseal(sys.argv[2])
        else:
            sys.exit("Expected schedule, once, cold or unseal <filename>")
    except Exception as error:
        sys.exit("Backup operation failed: " + type(error).__name__)
