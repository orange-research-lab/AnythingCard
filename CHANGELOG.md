# AnythingCard changelog

## 1.5.0 - 2027-01-01 (changes since 1.4.0)

- Configure the Compose worker from owner settings, choose an operator-provisioned destination, run snapshots manually and review progress and failures. Remote retention requires explicit opt-in.
- Add SCP and rsync over SSH with pinned host keys, plus encrypted cold snapshots and container-based decryption for recovery.
- Include the Colosseum concert cover and a separate project link on the Orange Research Lab starter card.
- Verify recovery of v1.4.0 archives, detect interrupted backups and reject corrupted cold snapshots before restoration.
- Update installation and recovery guidance for English, French, Spanish and Russian users.

## 1.4.0 - 2027-01-01 (changes since 1.2.1)

- Choose account and per-card indexing preferences for HTML and the sitemap. Existing cards inherit the account default. The installation-wide indexing ban takes precedence.
- Start new installations with five public examples and two drafts in the setup language.
- Add an optional Compose scheduler with verified snapshots, local retention and age-encrypted remote storage over SFTP, FTP/FTPS, HTTP PUT, WebDAV and S3-compatible services.
- Bind the application to loopback by default and include Caddy and Nginx examples.

### Included from the unpublished 1.3.0 tag

- Add optional publication deadlines and explicit renewal with a stable public address.
- Enforce expiration and visibility holds on public pages, JSON, media and contact/calendar downloads.
- Preserve existing publications and support older backup archives.

## 1.2.1 - 2026-12-26

- Support account suspension across authentication and public access to cards and media.
- Report account resource constraint violations and preserve compatibility with older self-hosted backup archives.

## 1.2.0 - 2026-12-21

- Hosted services can provision ordinary accounts over an authenticated internal API. Core retains account roles. Hosted invitation issuance, redemption and quotas are managed by the hosted service.
- Legacy invitation configuration keeps public Core registration closed. The legacy database table is retained for compatibility with existing self-hosted backups.

## 1.1.0 - 2026-12-20

- Hosted deployments can enable the one-time web setup wizard to create the first administrator before public registration opens.
- Hosted administrators and ordinary users can manage invitations. Ordinary accounts can keep up to three active invitations, while administrators can issue up to 50 at a time.
- Self-hosted installation and backup restoration retain their existing workflows, including support for backups created before account roles were introduced.

## 1.0.7 - 2026-12-20

- The update button checks the public AnythingCard release feed without a GitHub token. Installations with a configured token file keep using the private release channel. [Update checks](INSTALL.md#checking-for-updates)
- After public publication, GitHub Actions downloads the public Compose file and verifies anonymous image pulls, migrations, readiness and the public update check. The workflow uploads the results as a JSON artifact.
- The publication workflow can retry any stable tag. For versions after the original backfill, a successful verification report must match the source commit and image digest. The manual workflow supports a dry run. Public release workflow
- The full verification suite runs on native ARM64 in parallel with a native AMD64 startup check. GitHub Actions combines their results into one JSON report. Local development uses `sh deploy/test.sh quick` or `sh deploy/test.sh full`. Verification instructions

## 1.0.6 - 2026-12-20

- Added an AMD64 startup check to published-release verification. It checks a clean Compose startup, database migrations and `/healthz` and records the result in the combined JSON report.
- System settings now show the last scheduled backup attempt, the last successful copy and the failure reason. A failed attempt preserves the previous successful timestamp. [Scheduled backups](INSTALL.md#schedule-verified-backups)
- After release verification succeeds, GitHub Actions publishes the release files, installation documentation and both image architectures to [AnythingCard](https://github.com/orange-research-lab/AnythingCard/releases). The public Compose file pins the release by default and pulls from public GHCR without credentials.

## 1.0.5 - 2026-12-20

- Added manual GitHub Actions verification for a published release tag. The workflow uses the verifier from the selected branch, runs against the published image, and uploads a JSON report without rebuilding or republishing the release. Release checklist
- Fixed ARM64 release verification by reading OCI version and revision labels from the selected image manifest and running the image pinned to that digest.
- Published releases now include the backup, restore, and scheduled backup scripts for GHCR installations. The release verifier checks retention and restores a scheduled backup onto fresh volumes. The installation guides explain how to use the scripts without a source checkout. [Scheduled backups](INSTALL.md#schedule-verified-backups)

## 1.0.4 - 2026-12-20

- Added scheduled Docker Compose backups with configurable retention, 30 days by default. Each snapshot is checked before it becomes available for restore. Failed runs preserve earlier copies. [Scheduled backups](INSTALL.md#schedule-verified-backups)
- GitHub Actions now verifies the published ARM64 image after a tagged release and saves the combined JSON report as a workflow artifact, including when a check fails. Release checklist
- Corrected the feature documentation for update checks on private repositories and media-library retention when a card cover is removed or replaced.

## 1.0.3 - 2026-12-20

- Added a browser-based first-run wizard at `/setup`. A one-time code issued from the server console lets the owner configure a fresh installation and create demo cards. ZIP recovery is available in the console wizard. [Installation guide](INSTALL.md#first-run-inside-docker)
- Added a pre-save SMTP connection check for unsaved settings. Saving checks the connection, TLS certificate and credentials again before applying the settings. Failed checks leave the previous settings active.
- Added native `linux/arm64` images alongside `linux/amd64` under the same GHCR tags.
- Added a single-command verifier for published releases with a combined JSON report for registry, browser, upgrade and rollback checks. Release checklist

## 1.0.2 - 2026-12-19

- Fixed MP3 and MP4 playback in card previews. Both players now stream from the authenticated file endpoint on the same origin.
- Restored the native audio player’s height on public cards in Chromium so its playback controls are visible.

## 1.0.1 - 2026-12-19

- Fixed the owner’s manual update check for private GitHub repositories. Configure `GITHUB_RELEASE_TOKEN_FILE` with a read-only token file to authenticate the server request. [Setup instructions](INSTALL.md#checking-updates-for-a-private-repository)
- Licensed the AnythingCard source code under [AGPL-3.0-only](LICENSE) and identified the license in the README and About panel. Manrope retains its separate SIL Open Font License.

## 1.0.0 - 2026-12-18

First stable self-hosted release for `linux/amd64`. The installation guide describes how to pin the GHCR image to the release tag.

### Deployment

- Generate credentials automatically on fresh Compose installations. Keep the database password volume alongside PostgreSQL data.
- Use the standalone GHCR Compose file to run a published image. Use the status command to distinguish setup, migration and startup failures.
- Check archive integrity without restoring. New backups record application, database and migration versions alongside SHA-256 checksums.
- Validate version consistency in CI and publish the standalone Compose file with tagged releases.
- Configure Compose with POSTGRES_USER, POSTGRES_PASSWORD and POSTGRES_DB before initializing PostgreSQL. Existing volumes keep their credentials. Application and database containers restart unless explicitly stopped.
- PostgreSQL is now internal by default. Local database tools require the optional [loopback mapping](deploy/db-port.yml). This also applies to host-based tests.
- Restore a trusted Compose snapshot with [restore.sh](deploy/restore.sh) on empty volumes. Keep .env separately. No new database migration is needed for these operations changes.

### Owner settings

- Check the public URL in a new tab, compare media records with files on disk and transfer non-secret web preferences.
- Enable Secure session cookies when saving an HTTPS public URL.
- See configuration sources, reset web preferences, check disk space and inspect unused and trash-only media totals.
- Download aggregate diagnostics, view project information and check GitHub for a stable release on demand.
- Get localized configuration write errors and warnings when web preferences cannot be read. Readiness now checks the configuration directory.

### Verification

- Added local STARTTLS delivery and password-change coverage, Firefox and WebKit tests, and Compose installation, recovery and upgrade checks.

### Cards and media

- The console wizard creates the owner and sample cards. Password recovery supports SMTP with a log fallback.
- Added templates, favorites, draft recovery, trash, media management, single-upload ZIP transfer, vCard photos and iCalendar events.
- Added local Manrope fonts, localized public pages and improved action layout and validation.

See the release checklist for verification and publication.
