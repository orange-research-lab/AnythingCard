# Compose backup worker

Use the same project name and directory as the running installation. For GHCR download the release assets into `deploy/` except for `compose.ghcr.yml`, which belongs in the project root. Include both Dockerfile files, the Python worker and the YAML overlay. Verify the public release's SHA256SUMS before moving the files. For a source build use `docker-compose.yml` in place of `compose.ghcr.yml`.

```sh
umask 077
mkdir -p backups backup-keys
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
docker compose run --rm --no-deps backup once
docker compose up -d backup
docker compose logs --tail 20 backup
```

Finish setup and open a card first. The worker starts with a snapshot and waits 24 hours after each attempt. Change `DAC_BACKUP_HOURS` or `DAC_BACKUP_DAYS` (local retention, default 30) in the project environment and recreate the worker. Use worker logs for this service. The Settings panel reports the separate legacy host scheduler only. Run one scheduler per project. Stop the worker before upgrades, manual restore or volume operations. No Docker socket, host cron or host rclone is needed.

During the PostgreSQL dump and media/config snapshot the worker holds the application backup lock. Requests may return 503. It checks the dump with pg_restore, tests both archives, hashes all files, then renames the staging directory on the same filesystem. Only worker snapshots expire, after a successful run. Keep room for staging, a local copy and encrypted output. Local snapshots include secrets in plaintext. Restrict directory permissions and use encrypted storage. Protect any custom .env separately. The default Compose database password is generated on the destination.

## Optional remote copy

Leave `DAC_BACKUP_REMOTE` empty for local only. Generate an age identity on a trusted offline machine and keep it outside the installation. Put only its public recipient in `backup-keys/recipients`. Keep a second offline copy of the identity. Losing it makes recovery impossible. Use a private directory (0700) and credential files (0600) outside version control. Mount paths can be changed with `DAC_BACKUP_DIR` and `DAC_BACKUP_KEYS`. Keep them outside the build context when overriding defaults.

For rclone set `DAC_BACKUP_REMOTE=vault:bucket/path` and create `backup-keys/rclone.conf` with a single trusted [vault] remote. Replace placeholders. Use `docker compose run --rm --no-deps --entrypoint rclone backup obscure -` with the password on stdin for FTP or WebDAV. Obscuring a password does not secure the configuration file.

```ini
[vault]
type = sftp
host = backup.example.org
port = 22
user = backup
key_file = /keys/id
known_hosts_file = /keys/known_hosts
shell_type = none
```

Use a dedicated SFTP key in `backup-keys/id`. Verify the host fingerprint through an independent channel before installing `backup-keys/known_hosts`. Restrict the account to its backup directory. Other [vault] options follow.

- For WebDAV use `type = webdav`, `vendor = other`, `url = https://storage.example.org/dav/`, `user` and obscured `pass`.
- For S3 use `type = s3`, `provider = Other`, `endpoint = https://storage.example.org`, `region`, `access_key_id` and `secret_access_key`. The first path component is the bucket.
- For FTP use `type = ftp`, `host`, `user`, obscured `pass` and `port`. Set `explicit_tls = true` for explicit FTPS or `tls = true` for implicit FTPS. Plain FTP exposes credentials. Use it only on a trusted isolated network.
- For HTTP PUT set `DAC_BACKUP_REMOTE=https://storage.example.org/uploads` directly. The server must allow GET for verification. Credentials belong in `backup-keys/netrc` for HTTPS only. Cleartext HTTP is limited to anonymous receivers on trusted networks.

Each remote object has a unique name. The worker reads back the age ciphertext and publishes a matching .sha256 file last. Treat objects without this marker as incomplete. Older objects are never overwritten or pruned by the worker. Set remote retention at the storage provider. A failed upload keeps the local snapshot and skips rotation. The next attempt creates a new snapshot. Monitor logs for failures.

## Restore drill

Download a matching pair to an isolated directory. Verify the digest and decrypt with the offline identity. Accept only snapshots from trusted storage. A public age recipient alone cannot authenticate the sender.

```sh
umask 077
sha256sum -c "$archive.sha256"
age -d -i /offline/identity -o snapshot.tar "$archive"
tar -xf snapshot.tar
```

Use a fresh Compose project with empty volumes and the matching app version. Set `snapshot` to the extracted directory or a verified local snapshot. Use only the base Compose file during the restore.

```sh
export COMPOSE_FILE=compose.ghcr.yml
sh deploy/restore.sh --check "$snapshot"
sh deploy/restore.sh "$snapshot"
sh deploy/status.sh
```

Confirm RESTORE only after checking the project name, database and volumes. Check owner login, settings, public cards, media playback and private drafts before switching traffic. To roll back a release, restore the pre-upgrade snapshot with the old image into a fresh project.
