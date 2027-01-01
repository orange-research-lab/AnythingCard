# AnythingCard (dac-core)

*Simple things should be simple.*

Universal, privacy-conscious digital cards. A self-hosted core that combines a
REST API backend with a single-page application (SPA) frontend served from one
container. Self-hosted installs are **single-user by design**: one owner account
manages all cards (`SELF_HOSTED=true`, default). Hosted deployments can enable multi-account registration.

Each card can carry arbitrary content (text, images, audio, video, links) and
action buttons (call, email, WhatsApp or Telegram message, social profiles such
as Facebook/Instagram/GitHub/X/LinkedIn/Threads, Viber, open a link), all
arranged as a single ordered list of interleavable blocks. Cards can be
published to a public URL: `/card/{public_identifier}`.

## Screenshots

![Dashboard with demo cards](docs/screenshots/dashboard.png)

![Published AnythingCard demo](docs/screenshots/card.png)

## Features

- REST API under `/api/v1` with automatic OpenAPI/Swagger docs
- Browser SPA (React + TypeScript, Vite) for card creation and editing
- Public card pages at `/card/{public_identifier}` — server-rendered plain HTML
  (search-engine readable, Open Graph previews for messengers/social, no JS needed)
- Unified block ordering: content and action buttons share one list and can be
  reordered together (interleaved in the editor and on the public page)
- Action buttons with icon + label + target value for call, email, WhatsApp,
  Telegram, social profiles (Facebook, Instagram, GitHub, X, LinkedIn, Threads),
  Viber, and link. Targets are validated per type: social profiles accept
  usernames (letters, digits, `.`, `_`, `-`) — GitHub usernames additionally
  disallow double hyphens (`--`)
- JWT authentication with Argon2 password hashing
- Password reset flow (self-hosted MVP, see below)
- Media uploads with MIME validation and a pluggable storage backend
- Three color themes (light/dark/orange, following the OS preference by
  default) and a UI localized into English, Spanish, French, and Russian
- Social share block on public card pages: native share sheet (Web Share
  API), copy link, email, Telegram, WhatsApp, Viber, Facebook, X, LinkedIn,
  Pinterest, and Reddit
- Public card view counts, visible to the owner on the dashboard and in the
  editor (never exposed on the public page)
- Index control (`robots.txt` + `PUBLIC_NO_INDEX`) and an operator-provided
  privacy notice on public card pages
- Docker deployment with PostgreSQL, migrations, and the app in one Compose stack.
  GitHub Actions runs backend, migration, HTTP, and Chromium, Firefox, WebKit tests on pull requests
  to `master`, on pushes to `master` or version tags, and on manual runs.
  Pushes to `master` publish AMD64 images tagged `edge` and `sha-<hash>`.
  A tag such as `v1.2.3` also publishes the version tag and `latest` and creates a GitHub Release.

Library files persist until explicitly deleted. By default, cleanup removes only temporary uploads (`retained=false`) over an hour old that have no card reference. Set `UNATTACHED_MEDIA_TTL_HOURS` in `.env` to change the retention period, or set it to `0` to disable scheduled cleanup.

## Tech stack

| Layer      | Technology                                        |
| ---------- | ------------------------------------------------- |
| Backend    | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic v2  |
| Database   | PostgreSQL 16 (Alembic migrations)                |
| Auth       | PyJWT (HS256) + argon2-cffi password hashing      |
| Frontend   | React 18, TypeScript, Vite, react-router-dom      |
| Deployment | Docker / Docker Compose                            |

## Quick start (production)

Install the published Docker image with Docker Compose 2.24 or newer. No source checkout, GitHub sign-in, or host Python is required.

Download [`compose.ghcr.yml`](https://github.com/orange-research-lab/AnythingCard/releases/latest/download/compose.ghcr.yml) from the release assets into an empty installation directory, then run:

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
docker compose -f compose.ghcr.yml exec app python -m dac_core.setup
```

When the setup wizard completes, open <http://localhost:8000> on the Docker host. See the [installation guide](INSTALL.md) for remote setup and building from source.

After startup:

- API + Swagger: <http://localhost:8000/api/v1/docs>
- Browser UI: <http://localhost:8000>
- Public card: <http://localhost:8000/card/{public_identifier}>

The `app` service starts only after the `migrate` service has finished running
Alembic migrations.

## Configuration

Settings are read from the `.env` file (see `.env.example`):

| Variable                | Default                                    | Description                                |
| ----------------------- | ------------------------------------------ | ------------------------------------------ |
| `DATABASE_URL`          | `postgresql://dac_user:dac_password@localhost:5432/dac_db` | PostgreSQL connection string |
| `SECRET_KEY`            | — (required)                              | JWT signing secret; must be strong (≥32 chars) |
| `DEBUG`                 | `false`                                    | Debug mode                                  |
| `UPLOAD_DIR`            | `media`                                    | Directory for uploaded files                |
| `MAX_UPLOAD_SIZE_MB`    | `100`                                      | Per-file upload size limit                  |
| `JWT_EXPIRATION_HOURS`  | `24`                                       | Access token lifetime                       |
| `API_VERSION`           | `v1`                                       | API prefix version (`/api/{version}`)       |
| `CORS_ORIGINS`          | `["http://localhost:3000"]`                | JSON array of allowed origins               |
| `PUBLIC_BASE_URL`       | *(empty)*                                  | Public domain for shareable card/media links (e.g. `https://cards.example.com`); see `INSTALL.md` → *Expose cards to the internet* |
| `REGISTRATION_MODE` | `closed` | New-account policy: `closed` or `open` (`SELF_HOSTED=false` only). A legacy `invite` value is treated as `closed`. |
| `SELF_HOSTED` | `true` | Self-hosted installs are single-user and use the setup wizard. |
| `PUBLIC_NO_INDEX`       | `false`                                   | Tell search engines not to index public card pages (served via `/robots.txt` and a `<meta name="robots">` on the public page). Useful when published cards contain personal data of third parties |
| `PRIVACY_NOTICE`        | *(empty)*                                 | Operator-provided plain-text privacy notice rendered at the bottom of every public card page (GDPR transparency for visitors). Empty hides the notice |
| `COOKIE_NAME`           | `dac_session`                             | Name of the session cookie used for authentication (only needs changing if it clashes with another cookie on the same domain) |
| `COOKIE_SECURE`         | `false`                                   | Mark the session cookie `Secure`. Set `true` when the app is reachable over HTTPS (e.g. behind the provided Caddy); keep `false` for plain-http local dev |
| `STATIC_DIR`            | `web/dist`                                 | Built SPA directory (served automatically)  |

## Development

### Backend

Assumes a running PostgreSQL instance:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
export TEST_DATABASE_URL=postgresql://dac_user:dac_password@localhost:5432/dac_test   # Windows: set TEST_DATABASE_URL=...
alembic upgrade head
uvicorn main:app --reload
```

### Frontend

Vite dev server on port 3000, proxying `/api` to the backend on port 8000:

```bash
cd web
npm ci
npm run dev
```

Serving the built SPA requires `web/dist` (produced by `npm run build`); the
FastAPI app automatically mounts it when present (`STATIC_DIR`, default
`web/dist`).

## Tests

Prerequisites: a PostgreSQL database (defaults to the `TEST_DATABASE_URL` value
above; the suite creates the database if it does not exist).

```bash
pytest                              # unit/integration suite
```

Optional live suite against a running server on `127.0.0.1:8000`:

```bash
.\.venv\Scripts\python.exe -m pytest tests/test_live_api.py -v
```

For Chromium, Firefox, WebKit regression tests, build the frontend and run `npm run test:e2e` in `web/`. Install the browser once with `npx playwright install chromium firefox webkit`. For a single browser use `-- --project=chromium` with `PLAYWRIGHT_BASE_URL`. For all browsers set `DATABASE_URL`, `SECRET_KEY`, `REGISTRATION_MODE=open` and `SELF_HOSTED=false` for Playwright to start the app using a migrated test database.

## Account recovery

SMTP is optional. In a self-hosted installation open **Settings → Mail server**. Enable email, enter connection details and confirm with your current account password. Save, then send a test message to the owner. Web and console settings take effect immediately and override SMTP environment defaults in the private `config-data/smtp.json` file. The console alternative is below.

```bash
docker compose exec app python -m dac_core.setup smtp
```

In the web interface, use **Check connection** to test your edits before applying them. Saving in the web interface or console verifies the connection, TLS certificate and configured credentials without sending mail. Failed checks leave the previous settings active. Disabling SMTP skips the check and immediately restores recovery through logs.

For an environment-based installation, set the following in .env and run `docker compose up -d --force-recreate app`. Use `ssl` on port 465 for implicit TLS. Omit both credentials for a relay without authentication.

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_FROM=cards@example.com
SMTP_USERNAME=cards@example.com
SMTP_PASSWORD=replace-with-app-password
```

A request at /forgot sends a single-use code valid for 30 minutes. An HTTPS PUBLIC_BASE_URL also enables a link. With no SMTP, the self-hosted owner can get a code for /reset from the interactive console.

Without SMTP, request a code at `/forgot` and check the self-hosted application logs. Restrict log access. SMTP errors never send codes to logs. The last command generates a new code directly in the owner console.

```bash
docker compose logs --tail=100 app
# docker compose exec app python -m dac_core.setup recovery
```

## Registration modes

Hosted deployments (`SELF_HOSTED=false`) can use `REGISTRATION_MODE=open`
for public account creation or `closed` to disable it. Trusted hosted
services can provision accounts over the internal account API with
`ACCOUNT_PROVISIONING_KEY`. Invitation management belongs to the hosted service.
Self-hosted installs keep registration closed and use the standard setup wizard.

## Auth rate limiting

Sensitive auth endpoints are rate-limited per IP using an in-memory sliding
window (no external dependencies):

- `/auth/register`, `/auth/login` — 10 requests/minute
- `/auth/password-reset/*` — 5 requests/minute

Exceeding the limit returns `429 RATE_LIMITED`.

## Privacy, indexing & logs

AnythingCard is self-hosted and single-user by design. The operator is both the
data controller and the only account holder, so the account data (email,
content, media) belongs to the operator, who has direct access to everything
(PostgreSQL, uploads volume, container). GDPR applies to the data of **third
parties** that the operator publishes or collects:

- **Published cards are world-readable.** Archive a card to hide it. Cards in Trash retain their files until permanently deleted. Files shared with another card or template remain until the last reference is removed.
- **Index control.** Public pages are indexable by default. Set
  `PUBLIC_NO_INDEX=true` to serve `Disallow: /` via `/robots.txt` and set
  `<meta name="robots" content="noindex, nofollow">` on public pages.
- **Visitor notice.** Set `PRIVACY_NOTICE` to show your own privacy statement
  (contact, legal basis for publishing, erasure request path) at the bottom of
  every public card page.
- **Session cookie.** The SPA authenticates with a strictly necessary httpOnly,
  `SameSite=Strict` cookie (no tracking, no consent banner required; over HTTPS
  set `COOKIE_SECURE=true`). It holds the same short-lived JWT the app always
  issued and is invalidated when the password is changed or reset.
- **Access logs are off by default.** The Docker image starts with
  `--no-access-log` so client IPs and paths of visitors are not collected.
  Set `UVICORN_ACCESS_LOG=1` in `.env` to re-enable (e.g. for debugging); turn
  it off again for regular operation — these logs retain personal data
  (visitor IPs) without a retention policy.
- **The operator remains responsible** for requests from third parties whose
  data appears on published cards (access, rectification, erasure). There is no
  built-in self-service account deletion; wipe the instance by resetting the
  `db-data`/`media-data` volumes and re-seeding.

## Security notes

- The app refuses to start with a weak or placeholder `SECRET_KEY`.
- Uploaded media MIME types are restricted to `image/*`, `audio/*`, `video/*`.
- Self-hosted installs are single-user and public registration is disabled.
- Path traversal is blocked in both the SPA fallback and the local storage
  backend.
- Session auth uses an **httpOnly, `SameSite=Strict` cookie** (a strictly
  necessary cookie — no consent banner required). A `Secure` flag is enforced by
  `COOKIE_SECURE=true` (needed behind HTTPS, see `.env.example`). The legacy
  `Authorization: Bearer` header is still accepted for scripts and API clients.
  Tokens are **invalidated on password change and reset** via a per-user
  `token_version` (JWT `ver` claim).
- A **Content-Security-Policy** header is set on every response
  (`default-src 'self'`, inline styles allowed for the SPA; `frame-ancestors
  'none'` disables embedding).
- Current MVP caveats:
  - Media file responses include `X-Content-Type-Options: nosniff`.
- Uvicorn access logs (visitor IPs + paths) are **off by default** in Docker
  (`--no-access-log`); enable temporarily with `UVICORN_ACCESS_LOG=1`.
- The example `deploy/Caddyfile` sets HSTS and security headers
  (`X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`).
- Compose keeps PostgreSQL on the internal network. For local tools add the optional loopback mapping `deploy/db-port.yml`.

## Project structure

```
.github/workflows/       # CI: backend tests, GHCR image, GitHub Release
main.py                  # Entry point (uvicorn main:app)
dac_core/                # Backend package
  api/                   # FastAPI routers (auth, users, cards, content, actions, blocks, media, publish, public, config)
  auth/                  # JWT + password utilities
  db/                    # Session management, seed, Alembic migrations
  errors/                # Domain exceptions and error handlers
  models/                # SQLAlchemy models (User, Card, ContentItem, Action, Media)
  schemas/               # Pydantic request/response schemas
  services/              # Business logic (blocks, cards, content, actions, media, lifecycle, serializers)
  storage/               # Pluggable file storage (local filesystem implementation)
web/                     # Frontend SPA (React + TypeScript + Vite)
tests/                   # Pytest suite
```

## License

AnythingCard’s source code is licensed under the GNU Affero General Public License, version 3 only ([AGPL-3.0-only](LICENSE)).

Manrope is distributed under its separate [SIL Open Font License](web/public/fonts/manrope/LICENSE).


### HTTPS · [Caddy](deploy/Caddyfile) / [Nginx](deploy/nginx.conf)

On a new Linux VPS point DNS at the host, open TCP 80/443 and start Caddy for automatic HTTPS. Alternatively install Nginx with existing certificates and renewal, copy nginx.conf into /etc/nginx/conf.d/anythingcard.conf, replace the domain and certificate paths, then run nginx -t and reload. Choose one proxy. Set the HTTPS URL during setup. Adjust the 1 GiB request limit for large restores.

`DAC_HTTP_PORT=127.0.0.1:8000` · [INSTALL](INSTALL.md)

Setup creates five public examples and two drafts in the selected language. The music and video share one card. Reinstalling or restoring never adds examples to an existing account. Account indexing defaults to yes. A card may inherit, opt in or opt out. The installation-wide ban takes precedence. Excluded cards stay public by URL and QR, carry noindex and disappear from /sitemap.xml.

In **Settings → Automatic backups**, choose a [Compose worker profile](deploy/BACKUP.md), run a backup, review its status and set the interval (24 hours) and local retention (30 days). Zero hours selects manual runs. Remote deletion is off by default. It requires permission in the profile, a positive copy count and owner confirmation. Only verified uploads tracked during opt-in are eligible.
