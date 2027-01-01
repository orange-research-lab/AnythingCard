# Owner backups and disaster recovery

## Enable the optional worker

Finish owner setup first. Use the running project's directory, Compose project name and environment. For GHCR verify the matching release's SHA256SUMS, keep `compose.ghcr.yml` in the root and put the scripts, `backup-worker.yml`, `backup_worker.py`, `backup.Dockerfile` and `backup.Dockerfile.dockerignore` in `deploy/`. Replace `compose.ghcr.yml` with `docker-compose.yml` for a source build. The host needs Docker with Compose and ordinary POSIX shell utilities. No Docker socket mount, host cron, Python, SSH client, rclone or age installation is needed.

```sh
umask 077
mkdir -p backups backup-keys
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
docker compose up -d app backup
docker compose logs --tail 20 backup
```

The overlay recreates the app with a private control volume. The web app sees only policy, status and a single pending request. The worker alone mounts storage keys. It can read media, application configuration and the database password. Its writable storage is limited to the control volume, backup directory and temporary space. Run a single worker. Stop the old host scheduler if enabled. The legacy status in System settings refers to that separate host job.

In **Settings → Automatic backups**, choose a profile, enter the interval in hours and local retention in days. Save with the owner password. To run immediately use the saved settings and enter the password again. The panel polls for progress, last attempt, success and the failed stage. A worker restart reports an interrupted operation. No missed jobs are replayed in bulk.

The first run is immediate unless the interval is 0 (manual only). The interval counts from the last completed attempt, including failures. Initial defaults are `DAC_BACKUP_HOURS=24`, `DAC_BACKUP_DAYS=30` and local only. A saved policy in the control volume overrides the environment. A legacy `DAC_BACKUP_REMOTE` appears as the default destination. The standalone command `docker compose run --rm --no-deps backup once` is for a stopped scheduler only.

Online snapshots take the application's exclusive lock during pg_dump and the media/config copy. Requests may briefly receive 503. The worker checks pg_restore parsing, gzip, tar and SHA-256 before publishing by rename. Only its marked local snapshots expire after a successful run. Keep the backup filesystem private and encrypted. Local snapshots, recovery output, interrupted staging directories and metadata can contain plaintext secrets. Allow space for staging, ciphertext and readback. Inspect abandoned temporary directories only while the worker is stopped.

## Provision external storage

Keep keys outside Git. Directories should be 0700 and credentials 0600. Paths default to `./backup-keys` and `./backups`. If overriding `DAC_BACKUP_KEYS` or `DAC_BACKUP_DIR`, use directories outside the build context. Never put credentials in URLs, profile labels or command arguments. Give backup accounts access only to a dedicated directory or bucket prefix. Use TLS for credentials.

Create a fresh age key pair on a trusted offline Docker machine with the worker image available. Use a new empty private directory. Store two offline copies of the identity. Only the public recipients file belongs in `backup-keys/recipients`. Never mount the identity in the scheduler.

```sh
umask 077
image=$(docker compose images -q backup)
docker run --rm --network none --entrypoint age-keygen "$image" > identity
docker run --rm --network none -i --entrypoint age-keygen "$image" -y < identity > recipients
```

Example `backup-keys/profiles.json`. Use only destinations you have provisioned. Profile names are public to the owner, begin with a lowercase letter and contain at most 40 lowercase letters, digits, underscores or hyphens. The labels local and default are reserved.

```json
{
  "sftp": {"destination": "vault:nightly"},
  "scp": {"destination": "scp://archive@backup.example.org:22/data/dac"},
  "rsync": {"destination": "rsync://archive@backup.example.org:22/data/dac"},
  "s3": {"destination": "objects:bucket/dac", "allow_delete": true},
  "webdav": {"destination": "dav:dac"},
  "ftps": {"destination": "secureftp:dac"},
  "https": {"destination": "https://storage.example.org/uploads"}
}
```

For SSH install a dedicated unencrypted key as `backup-keys/id` and independently verified host keys in `backup-keys/known_hosts`. For a nonstandard port use the [host]:port form. The worker rejects unknown hosts. Use a non-root account, key-only login, no forwarding, no PTY and a dedicated writable directory. SFTP can use internal-sftp only. SCP uses the original SCP protocol (`scp -O`), and rsync runs over SSH. These two need the respective executable on the remote and permission to run the transfer commands in both directions. Restrict the account to the destination using server policy. Only enable deletion if scoped removal is permitted. The SSH transports use an absolute existing directory and accept simple ASCII path components.

For rclone profiles put the matching sections in `backup-keys/rclone.conf`. Replace placeholders. Generate obscured FTP/WebDAV passwords on stdin with `docker compose run --rm --no-deps --entrypoint rclone backup obscure -`. Obscuring is reversible.

```ini
[vault]
type = sftp
host = backup.example.org
user = archive
key_file = /keys/id
known_hosts_file = /keys/known_hosts
shell_type = none

[objects]
type = s3
provider = Other
endpoint = https://storage.example.org
region = REGION
access_key_id = ACCESS_KEY
secret_access_key = SECRET

[dav]
type = webdav
vendor = other
url = https://storage.example.org/dav/
user = archive
pass = OBSCURED

[secureftp]
type = ftp
host = backup.example.org
port = 21
user = archive
pass = OBSCURED
explicit_tls = true
```

Explicit FTPS was tested. Plain FTP omits the TLS flag and exposes credentials, so use it only on trusted isolated networks. HTTP destinations require PUT and GET without redirects, with optional HTTPS credentials in `backup-keys/netrc`. Plain HTTP is for anonymous isolated receivers only.

Every uploaded snapshot has a unique name. The worker reads the ciphertext back, compares its SHA-256 and publishes the .sha256 completion marker last. Ignore unmarked objects. An upload failure leaves the local copy and skips rotation. The next attempt makes a new snapshot.

**Remote deletion is off by default.** Set `allow_delete` explicitly on the profile, choose a positive count and confirm in the UI. Zero preserves all remote copies. The worker never scans a remote directory to select objects for deletion. It records only successful uploads made with retention enabled in a local per-profile journal. Previously tracked copies remain eligible if you re-enable that same policy later. A new destination, changed key/config fingerprint or lost journal starts a new list. Untracked objects require separate management. Lowering the count can remove multiple tracked copies after the next successful upload. HTTP needs DELETE, SSH needs scoped rm and rclone needs delete permission. If deletion fails, inspect the journal and marker/object pair before retrying. Do not grant global deletion rights.

## Cold backup before an upgrade

Use the overlay and a working public recipients file. Put the site in maintenance mode. Stop all external writers and finish pending jobs. PostgreSQL remains running only for the logical dump. Never archive live PGDATA. For host-only files prepare a private, separate directory containing the intended .env, proxy configuration, original Compose files and any additional operator metadata. Avoid symlinks, the backup directory itself and the age identity. Set `DAC_COLD_EXTRA` to its absolute path if needed.

```sh
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose stop backup app
sh deploy/backup.sh --cold
docker compose start app
docker compose start backup
```

Check the exit code before continuing. On failure diagnose storage and keys, then restart the original services if safe. The command writes a local encrypted .tar.age file and its .sha256 marker. Transfer both to independent storage and test recovery before upgrading. Cold archives are never automatically pruned. They contain the database dump, media and configuration archives, checksums and deployment records (resolved Compose, images, app version/revision, policy and optional operator.tar.gz). The metadata is for reference only. The target generates a fresh database secret unless an explicit password is supplied. Reprovision backup keys separately. The worker cannot start or stop Docker services.

## Recover on a clean host

Use the matching trusted Compose release in an empty directory with a new project name. Keep the public proxy disconnected. Use the original app image for rollback. Copy the encrypted pair into backups/. Supply the private identity from offline storage for one command. The example assumes the default paths. A trusted source is essential since age recipients are public and checksums alone do not authenticate the sender.

```sh
umask 077
export COMPOSE_PROJECT_NAME=dac_recovery
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
file=anythingcard-YYYYMMDDTHHMMSSZ-xxxxxxxxxxxx.tar.age
docker compose run --rm --no-deps -T -v /offline/identity:/identity:ro backup unseal "$file"
snapshot="backups/recovered-${file%.tar.age}"
export COMPOSE_FILE=compose.ghcr.yml
sh deploy/restore.sh --check "$snapshot"
sh deploy/restore.sh "$snapshot"
docker compose ps
curl -fsS http://127.0.0.1:8000/healthz
```

Unseal verifies the marker, decrypts into staging, checks archive entries, checksums and pg_restore, then publishes a new recovery directory without overwriting an earlier recovery. This also accepts v1.4.0 worker exports. For local plaintext snapshots skip unseal and use the snapshot directory. Review deployment records privately and adapt paths and environment before starting the base project. Do not execute restored configuration automatically. Type RESTORE only after checking the empty target. If interrupted after confirmation, use fresh volumes.

Test login, settings, private drafts, public links, media and downloads before switching traffic. Keep the old project and pre-upgrade snapshot intact until verified. For rollback restore that snapshot with the original image in another clean project. Reapply the saved scheduling policy deliberately after verifying the destination. Remove the offline identity mount and protect decrypted copies. A Settings ZIP is a separate application-level format, restored through the setup wizard or Settings.
