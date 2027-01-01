# AnythingCard — Installation Guide

This guide covers installing and setting up AnythingCard (dac-core): the
self-hosted REST API plus browser SPA. The recommended path is Docker; a manual
development setup is described in [Section 6](#6-manual-installation-for-development).

---

## 1. Prerequisites

- **Docker** 20.10+ and **Docker Compose** v2.24+
- ~1 GB free disk space (image + PostgreSQL data + uploaded media)
- A machine that can run PostgreSQL 16 inside a container (Linux, macOS, or
  Windows with Docker Desktop / WSL2)

For the manual (non-Docker) setup you will additionally need:

- Python 3.11+
- Node.js 20+ and npm
- PostgreSQL 16 (locally installed or in Docker)

---

## 2. Install with Docker (recommended)

### Install the published release

Install the published Docker image with Docker Compose 2.24 or newer. No source checkout, GitHub sign-in, or host Python is required.

Download [`compose.ghcr.yml`](https://github.com/orange-research-lab/AnythingCard/releases/latest/download/compose.ghcr.yml) from the release assets into an empty installation directory, then run:

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
docker compose -f compose.ghcr.yml exec app python -m dac_core.setup
```

### 2.1 Build from a source checkout

The following source-build steps require a checkout containing the application source. Skip them if you installed the published image.

```bash
git clone <your-repository-url> dac-core
cd dac-core
```

Set `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB` in `.env` before creating the database. Existing volumes keep their original credentials. Compose ignores `DATABASE_URL`. The application and database restart unless explicitly stopped. Compose keeps PostgreSQL on the internal network. For local tools add the optional loopback mapping `deploy/db-port.yml`.

Leave `POSTGRES_PASSWORD` empty to generate a password for a new database. Keep the `db-secret` volume alongside `db-data` when recreating containers. Existing databases that used the old default keep that password. If you had set a custom password, keep that value.

```bash
docker compose -f docker-compose.yml -f deploy/db-port.yml up -d
```

### First run inside Docker

On a fresh installation with Docker Compose 2.24 or newer, start the services without creating `.env`. Python is already included in the container.

```bash
docker compose up -d --build
docker compose exec app python -m dac_core.setup web-code
```

Open [the web wizard](http://localhost:8000/setup) on the Docker host. For a remote server, use an HTTPS address or an SSH tunnel to reach the wizard. Enter the one-time code from the console within 30 minutes. Create the owner and set the public URL, upload limit, trash retention, search indexing and privacy notice. The app creates the demo cards and starts automatically. SMTP is optional and can be configured in Settings after sign-in. For a prebuilt image that includes the web wizard, use `-f compose.ghcr.yml` with the same commands and omit `--build`.

To configure the instance in the terminal or restore an existing backup, use the console wizard instead.

```bash
docker compose exec app python -m dac_core.setup --lang en
```

Choose 1 to create the owner and demo cards or 2 to restore a full backup on an empty database. Before choosing 2, copy the ZIP with `docker compose cp backup.zip app:/tmp/backup.zip` and enter `/tmp/backup.zip`. Use the original login after restoration.

Set the public origin (HTTPS enables secure cookies), upload limit, trash retention, search indexing and privacy notice. Press Enter for defaults. Confirm with `y`, then open [AnythingCard](http://localhost:8000/app). If you cancel, repeat the second command. The wizard never replaces an existing owner.

The generated session key and settings live in the private `config-data` volume, separately from media and the backup ZIP. Preserve it when recreating the app. Environment variables take precedence. Deployments with a configured `SECRET_KEY` start normally. Skip manual setup and seeding after completing the wizard.

### First-run setup wizard

Run from the project directory:

```bash
python3 deploy/setup.py
```

- **1** creates the owner with your email and password and adds the standard example card.
- **2** takes a ZIP path, migrates the empty database and restores the owner, cards, and media before starting the app. Use an app version compatible with the archive.

If `.env` is missing, the wizard asks for a public origin, generates `SECRET_KEY`, and writes the configuration from `.env.example`. It preserves any existing `.env`. Deployment settings live separately from the backup ZIP. Set `PUBLIC_BASE_URL` for the new domain and sign in with the credentials from the archive after restoration.

The remaining subsections describe manual setup.

### 2.2 Configure the environment

Copy the template and fill in the required values:

```bash
cp .env.example .env
```

Generate a **strong `SECRET_KEY`** — the app refuses to start with a weak or
placeholder value:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `.env` and paste the output as the `SECRET_KEY` value. Review the other
variables (`DATABASE_URL`, `UPLOAD_DIR`, `CORS_ORIGINS`, …); the defaults are
fine for a first install.

> **Security:** before the first seed, decide the credentials for your initial
> account and set them now (see [Section 3](#3-create-the-first-user-database-seed)).
> It is much safer to seed with your own credentials than to use the defaults.

### 2.3 Build and start the stack

If you already have an AnythingCard backup ZIP, follow [Deploy from a backup ZIP](#deploy-from-a-backup-zip) instead of starting a fresh app and creating a new owner.

```bash
docker compose up --build -d
```

This starts three services:

- `db` — PostgreSQL 16 (with persistence volume)
- `migrate` — runs Alembic migrations, then exits
- `app` — the FastAPI backend + built SPA (waits for `migrate`)

### 2.4 Use a prebuilt image (optional)

Download `compose.ghcr.yml` from the assets of the [v1.0.7 release](https://github.com/orange-research-lab/AnythingCard/releases/tag/v1.0.7) into your installation directory. The tag includes both `linux/amd64` and `linux/arm64`. Docker selects the matching variant. The public image can be pulled without signing in.

The public Compose file defaults to this release. You can also pin the version explicitly in `.env` next to the Compose file.

```dotenv
DAC_IMAGE_TAG=v1.0.7
```

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
docker compose -f compose.ghcr.yml exec app python -m dac_core.setup --lang en
```

### 2.5 Verify the installation

Run `sh deploy/status.sh` to distinguish database startup, migration, waiting for the wizard, readiness and errors. If `settings.json` is corrupt, restore the configuration volume from a trusted copy.

Open in a browser:

- Web UI: <http://localhost:8000>
- API docs (Swagger): <http://localhost:8000/api/v1/docs>

Check service status:

```bash
docker compose ps
docker compose logs app
```

#### Checking for updates

In **Settings → System settings → About**, click **Check for updates on GitHub**. With no token configured, the app checks the public AnythingCard release feed.

##### Checking updates for a private repository

For the private release channel, create a fine-grained GitHub token limited to `zaypower/dac-core` with read access to Contents. Put the token on one line in a protected file outside the repository and backup directories. [GitHub release API permissions](https://docs.github.com/en/rest/releases/releases#get-the-latest-release)

For Docker, mount the file as a secret for the application. For example, save this as `compose.release-auth.yml` and set `file` to the path on your host.

```yaml
services:
  app:
    environment:
      GITHUB_RELEASE_TOKEN_FILE: /run/secrets/github_release_token
    secrets:
      - github_release_token
secrets:
  github_release_token:
    file: /path/to/private/github-release-token
```

```bash
docker compose -f compose.ghcr.yml -f compose.release-auth.yml up -d
```

For a source deployment, use `docker-compose.yml` as the first Compose file. For a native installation, set `GITHUB_RELEASE_TOKEN_FILE` to the protected file path. With the variable set, the check uses the private release channel.

### 2.6 Privacy, indexing & logs (GDPR)

AnythingCard is single-user and self-hosted by design. Data that GDPR protects is
mostly the data of **third parties** you publish on your cards — operators stay
the controller for those. A few defaults help you stay compliant:

- **Access logs are off by default.** The Docker image starts uvicorn with
  `--no-access-log`, so visitor IPs/paths are not collected. Enable them
  temporarily for debugging with `UVICORN_ACCESS_LOG=1` in `.env`; turn them back
  off — those logs store visitor IPs without a retention policy.
- **Card deletion removes media from disk.** Deleting a card also deletes its
  content, actions, and media files on disk (shared media survive until the last
  reference is gone).
- **Search indexing defaults to on.** If published cards contain personal data of
  third parties (names, contacts, pictures), set `PUBLIC_NO_INDEX=true` in `.env`
  — the app then serves `Disallow: /` via `/robots.txt` and
  `<meta name="robots" content="noindex, nofollow">` on public card pages.
- **Show visitors a privacy notice.** Set `PRIVACY_NOTICE` in `.env` to a plain
  text statement (contact, legal basis, how to request deletion); it is rendered
  at the bottom of every public card page.
- **Session cookie.** The SPA authenticates via a strictly necessary httpOnly,
  `SameSite=Strict` cookie (no consent banner needed). When you expose the app
  over HTTPS (section 5), set `COOKIE_SECURE=true` in `.env` so the cookie is
  only sent over TLS.
- **A TLS proxy should not log.** The provided `deploy/Caddyfile` example
  discards Caddy access logs (`log { output discard }`) so visitor IPs are not
  logged at the edge either.
- Configure optional [email recovery](README.md#account-recovery) with SMTP over TLS.

---

## 3. Create the first user (database seed)

> **Single-user by design.** Self-hosted installs hold exactly one account —
> the owner. Registration and invite codes are unavailable
> (`SELF_HOSTED=true`, the default). Hosted deployments that want registration
> set `SELF_HOSTED=false` (see README → *Registration modes*).

The seed script creates one user account. It is **not** run automatically.

```bash
docker compose run --rm app python -m dac_core.db.seed
```

### Default credentials

If you did not override them, the seed creates the following account:

| Field    | Value            |
| -------- | ---------------- |
| Username | `user@example.com` |
| Password | `password123`    |

> ## WARNING
>
> The default password `password123` is publicly known and trivially
> guessable. **You MUST change it immediately after the first login**
> (see [Section 4](#4-change-the-default-password-required)). Leaving it in
> place allows anyone to take over your instance.

### Overriding credentials at seed time

Pass them with the CLI flags:

```bash
docker compose run --rm app python -m dac_core.db.seed \
  --email admin@example.com \
  --password 'ChangeMe-8chars-min'
```

Or define them in `.env` (read automatically by the seed):

```dotenv
DAC_SEED_EMAIL=admin@example.com
DAC_SEED_PASSWORD=ChangeMe-8chars-min
```

The seed prints a warning whenever it is invoked with the default password.

Setup creates five public examples and two drafts in the selected language. The music and video share one card. Reinstalling or restoring never adds examples to an existing account. Account indexing defaults to yes. A card may inherit, opt in or opt out. The installation-wide ban takes precedence. Excluded cards stay public by URL and QR, carry noindex and disappear from /sitemap.xml.

In **Settings → Automatic backups**, choose a [Compose worker profile](deploy/BACKUP.md), run a backup, review its status and set the interval (24 hours) and local retention (30 days). Zero hours selects manual runs. Remote deletion is off by default. It requires permission in the profile, a positive copy count and owner confirmation. Only verified uploads tracked during opt-in are eligible.

```sh
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
docker compose up -d app backup
```

Finish setup before enabling the worker. Use docker-compose.yml for source builds. Keep credentials in backup-keys and the age identity offline. For a cold copy pause traffic and external writers, stop the app and worker, then run the commands below with PostgreSQL running. Save the encrypted pair off site. On a clean host use a separate project and the original image. Decrypt with the temporary identity mount and verify before restoring. Test health, login and media before switching traffic. Keep the old project for rollback.

```sh
docker compose stop backup app
sh deploy/backup.sh --cold
docker compose start app
docker compose start backup
```

```sh
export COMPOSE_PROJECT_NAME=dac_recovery
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
file=anythingcard-YYYYMMDDTHHMMSSZ-xxxxxxxxxxxx.tar.age
docker compose run --rm --no-deps -T -v /offline/identity:/identity:ro backup unseal "$file"
export COMPOSE_FILE=compose.ghcr.yml
snapshot="backups/recovered-${file%.tar.age}"
sh deploy/restore.sh --check "$snapshot"
sh deploy/restore.sh "$snapshot"
```

---

## 4. Change the default password (required)

After the first login with the default credentials, change the password using
any of the following methods.

### Option A — Web UI (easiest)

1. Log in at <http://localhost:8000/login> with `user@example.com` /
   `password123`.
2. Open **Settings** from the dashboard.
3. Under **Change password**, enter the current password, the new password
   (at least 8 characters), and confirm.
4. Log out and log in again with the new password.

### Option B — API

```bash
# 1. Log in to obtain a token
TOKEN=$(curl -s http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['data']['token'])")

# 2. Change the password
curl -s -X PATCH http://localhost:8000/api/v1/users/me/password \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"current_password":"password123","new_password":"ChangeMe-8chars-min"}'
```

After this, log in with `user@example.com` / `ChangeMe-8chars-min`.

### Option C — Re-seed from scratch (nuclear option)

If you prefer a clean account (or lost the password entirely), drop the user
and re-seed:

```bash
docker compose exec db psql -U dac_user -d dac_db \
  -c "DELETE FROM \"user\" WHERE email = 'user@example.com';"

docker compose run --rm app python -m dac_core.db.seed \
  --email admin@example.com --password 'ChangeMe-8chars-min'
```

> The default credentials are shared by everyone who reads this guide, so
> never deploy with the seed defaults against an internet-facing address.

---

## 5. Expose cards to the internet (public domain)

Published cards live at `/card/{public_identifier}`. To make them reachable
from the internet under your own domain:

### 5.1 Set the public domain

Add the domain to `.env` so the backend builds absolute shareable links
(card URLs and uploaded media URLs):

```dotenv
PUBLIC_BASE_URL=https://cards.example.com
```

Restart the stack:

```bash
docker compose up -d
```

> When `PUBLIC_BASE_URL` is empty, links are relative (fine for localhost / IP
> access). Once set, copied card links and media URLs point at your domain.

### 5.2 Point DNS at your host

Create an `A` (or `AAAA`) record for `cards.example.com` pointing at the public
IP of the machine running Docker.

### 5.3 Put a TLS reverse proxy in front

The app serves plain HTTP on port 8000. For production terms of use you need a
reverse proxy that terminates HTTPS. A ready-made Caddy configuration is
provided:



### HTTPS · [Caddy](deploy/Caddyfile) / [Nginx](deploy/nginx.conf)

On a new Linux VPS point DNS at the host, open TCP 80/443 and start Caddy for automatic HTTPS. Alternatively install Nginx with existing certificates and renewal, copy nginx.conf into /etc/nginx/conf.d/anythingcard.conf, replace the domain and certificate paths, then run nginx -t and reload. Choose one proxy. Set the HTTPS URL during setup. Adjust the 1 GiB request limit for large restores.

`DAC_HTTP_PORT=127.0.0.1:8000` · [INSTALL](INSTALL.md)

```bash
cat deploy/Caddyfile        # replace cards.example.com with your domain
docker run -d --name caddy \
  -v $PWD/deploy/Caddyfile:/etc/caddy/Caddyfile \
  -v caddy_data:/data \
  -v caddy_config:/config \
  --network host \
  caddy:2
```

Caddy obtains and renews Let's Encrypt certificates automatically. A plain
nginx/apache reverse proxy with TLS works equally well — just forward traffic
to `http://127.0.0.1:8000`.

### 5.4 Verify

Open <https://cards.example.com> and <https://cards.example.com/card/{your-public-identifier}>
from a device outside your network.

---

## 6. Manual installation (for development)

### 6.1 Backend

Starting from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# set a strong SECRET_KEY (see section 2.2)

# create a fresh database
cat <<'SQL' | psql -U dac_user -h localhost
CREATE DATABASE dac_db;
SQL

alembic upgrade head
uvicorn main:app --reload        # http://localhost:8000
```

### 6.2 Frontend

```bash
cd web
npm ci
npm run dev                      # Vite dev server on http://localhost:3000
```

The Vite server proxies `/api` requests to the backend on port 8000. For a
production-like SPA inside the Python process, build it and let the backend
serve `web/dist`:

```bash
cd web && npm run build
```

### 6.3 Seed (manual)

```bash
python -m dac_core.db.seed --email user@example.com --password 'ChangeMe-8chars-min'
```

---

## 7. Upgrading

Before upgrading, record the current commit or image digest, retain the matching Compose file and back up the installation with the script below. Protect config.tar.gz like a password. It contains session and SMTP secrets. Keep .env separately. Stop edits until the update is verified.

```bash
git pull
docker compose up --build -d
```

For a prebuilt GHCR deployment, download the Compose file from the target release and set `DAC_IMAGE_TAG` in the existing `.env` to that release tag. Keep the same Compose project name and volumes, then pull and start the services.

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
```

Migrations run automatically in the `migrate` service before the app starts.

### Back up and restore from Settings

On a single-owner Docker installation, open **Settings → Backups**. The ZIP contains the owner account, card data, and media. Store the ZIP securely and keep deployment settings, including `.env`, separately.

To replace the current data, download a backup of the current installation first. Select a ZIP, enter the current owner's password, and confirm. When restoration finishes, sign in with the account and password from the archive. Requests may briefly return HTTP 503 while the installation is being backed up or restored.

### Deploy from a backup ZIP

Use the same app version that produced the ZIP. Set up `.env` with a new `SECRET_KEY` and the desired `PUBLIC_BASE_URL`. Use fresh Compose volumes. Before starting the app or creating an owner, run from the Compose project directory:

```bash
docker compose up -d --wait db &&
docker compose run --rm --no-deps -T migrate &&
docker compose run --rm --no-deps -T --entrypoint python app -m dac_core.db.restore - < /path/to/anythingcard.zip &&
docker compose up -d
```

For a source deployment, run `docker compose build app migrate` first. Sign in using the credentials from the archive.

Downloads and restores apply the same **10240 MiB (10 GiB)** ceiling independently to the ZIP and the total uncompressed contents. Set `MAX_BACKUP_SIZE_MB` in `.env` to change that ceiling. `MAX_UPLOAD_SIZE_MB` controls individual media uploads separately. Allow for multipart overhead in your HTTP proxy's request body limit and sufficient time for large transfers. Terminal restore streams directly to the container, bypassing HTTP proxies. Creating, receiving and extracting a ZIP require free disk space.

### Back up using Docker Compose

The procedure below creates a PostgreSQL dump, media archive and configuration archive. For a ZIP from Settings, use the preceding procedure.

Back up PostgreSQL and media together. Run from the Compose project directory. The script briefly stops a running app and starts it again when finished.

```bash
sh deploy/backup.sh /path/to/backups
```

Restore into fresh Compose volumes with PostgreSQL running and the app stopped. Use the same app version and keep a separate, protected copy of your deployment configuration, including `.env`. Update the restored deployment only after confirming that it starts.

Use a trusted backup. Build the matching images first. The script checks the dump and both archives, refuses populated destinations and requires typing RESTORE. If interrupted after confirmation, retry with fresh volumes. Protect config.tar.gz like .env, which is backed up separately.

```bash
backup=/path/to/backups/anythingcard-YYYYMMDDTHHMMSSZ-XXXXXX
sh deploy/restore.sh "$backup"
```

Use **Check archive** in Settings to verify a ZIP without restoring it. Compose snapshots include `versions.txt` and `SHA256SUMS`. Run `sh deploy/restore.sh --check "$backup"` to verify a snapshot. Older trusted snapshots without checksums can be restored with `--legacy`.

#### Schedule verified backups

For a GHCR installation, put the matching release assets `backup.sh`, `restore.sh` and `scheduled_backup.py` in a `deploy/` directory next to `compose.ghcr.yml`. If the release has no standalone scripts, copy `deploy/` from that tag's source archive. For manual GHCR backups and restores, prefix the `sh` command with `COMPOSE_FILE=compose.ghcr.yml`.

Run the scheduled backup command from the Docker host with Python 3.11 or later. Give each Compose project a private backup directory. The command creates a snapshot, verifies its checksums, PostgreSQL dump and archives, then makes it available for restore. After a successful run it removes only its own verified snapshots older than `--retain-days` (30 by default). A failed run leaves earlier copies in place. The application briefly stops while the snapshot is written.

For example, add this to the crontab of the user who runs Compose for a backup at 02:15 every day. Replace the paths with your deployment and backup paths.

```cron
PATH=/usr/local/bin:/usr/bin:/bin
15 2 * * * /usr/bin/python3 /opt/anythingcard/deploy/scheduled_backup.py /srv/anythingcard-backups --project-dir /opt/anythingcard --compose-file compose.ghcr.yml --retain-days 30
```

For a source deployment, omit `--compose-file` to use Compose's default file. If you normally use `COMPOSE_PROJECT_NAME` or additional Compose files, use the same project name and repeat `--compose-file` for each file in order. Run the command once under the same account before enabling the schedule. Keep the `.env` copy separately.

Open **Settings → System settings** for the last scheduled attempt, the last successful copy and the failure reason. Refresh the panel after running a job. If the scheduler never runs or cannot reach Docker, it cannot update the status. Check the host scheduler logs when the timestamp stops advancing.

---

### Rollback and verification

After upgrading, check Docker health and run the command below. Sign in, open a public card and verify its media. An unconfigured instance waits for the wizard and is not ready yet.

```bash
docker compose ps
curl --fail http://127.0.0.1:8000/healthz
```

If verification fails, stop the upgraded app. Use the previous release and its Compose file, with an unused project name and free host ports. Build or pull both images. Restore the pre-update snapshot using the fresh-volume commands above. Keep the upgraded volumes intact. Never run old code against a newer schema. Verify again before switching traffic. Restoring a snapshot omits later edits.

Settings → System settings shows the build, database, migrations, disk and writable storage. Confirm changes with your password. Settings take effect immediately and override the initial values. Uploads are limited to 0–100 MiB (zero disables uploads). SMTP diagnostics are manual and do not send mail. Use --lang en, ru, es or fr with the console wizard.

## 8. Troubleshooting

| Symptom | Cause / fix |
| ------- | ----------- |
| App fails to start with `SECRET_KEY` error | Put a strong key (≥32 chars, not a placeholder) into `.env` |
| `app` never becomes healthy | `migrate` may have failed; check `docker compose logs migrate` |
| Port 5432 already in use | Set DAC_DB_PORT to a free port in .env |
| Public card returns 404 | The card must be **published** and use a unique `public_identifier` |
| Forgot the password | See [Option C](#option-c--re-seed-from-scratch-nuclear-option) |

---

If anything is unclear, check the [README](README.md) for a general overview,
the project structure, and the API documentation at
<http://localhost:8000/api/v1/docs>.
