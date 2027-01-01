#!/bin/sh
# Run from the Compose project directory.
set -eu
umask 077

if [ "${1:-}" = --cold ]; then
    # Use the worker overlay. Never start/stop services on behalf of a remote UI.
    writers=$(docker compose ps --status running -q app backup migrate)
    test -z "$writers" || {
        echo "Stop app and backup before a cold snapshot" >&2
        exit 1
    }
    test -n "$(docker compose ps --status running -q db)" || exit 1
    metadata=$(mktemp -d)
    trap 'rm -rf "$metadata"' EXIT
    docker compose config --format json > "$metadata/compose.json"
    docker compose images --format json > "$metadata/images.txt"
    docker compose run --rm --no-deps -T --entrypoint python app -c '
import os
from pathlib import Path
from dac_core.version import VERSION
Path("/app/media/.backup.lock").touch(exist_ok=True)
print(VERSION, os.environ.get("DAC_REVISION", "unknown"))
' > "$metadata/version.txt"
    set -- -v "$metadata:/metadata:ro"
    if [ -n "${DAC_COLD_EXTRA:-}" ]; then
        test -d "$DAC_COLD_EXTRA" || exit 1
        set -- "$@" -v "$DAC_COLD_EXTRA:/extra:ro"
    fi
    docker compose run --rm --no-deps -T "$@" backup cold
    exit 0
fi

destination=${1:?Usage: sh deploy/backup.sh /path/to/backup-directory}
mkdir -p "$destination"
running=$(docker compose ps --status running -q app)
backup=$(mktemp -d "$destination/anythingcard-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
restart=false
complete=false

cleanup() {
    status=$?
    trap - EXIT HUP INT TERM
    if [ "$restart" = true ]; then
        docker compose start app || status=1
    fi
    if [ "$complete" = false ]; then
        rm -f "$backup/config.tar.gz" "$backup/database.dump" "$backup/media.tar.gz"
        rm -f "$backup/versions.txt" "$backup/SHA256SUMS"
        rmdir "$backup"
    else
        printf '%s\n' "$backup"
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

# Quiesce application writes so that the dump and media describe the same state.
if [ -n "$running" ]; then
    restart=true
    docker compose stop app >&2
fi

docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$backup/database.dump"
docker compose run --rm --no-deps -T --entrypoint tar app -czf - -C /app/media . > "$backup/media.tar.gz"
docker compose run --rm --no-deps -T --entrypoint tar app -czf - -C /app/config . > "$backup/config.tar.gz"
docker compose run --rm --no-deps -T --entrypoint python app -c '
from dac_core.version import VERSION
print("AnythingCard", VERSION)
' > "$backup/versions.txt"
docker compose exec -T db sh -c 'psql -XAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' >> "$backup/versions.txt" <<'SQL'
SELECT 'PostgreSQL ' || current_setting('server_version');
SELECT 'Alembic ' || version_num FROM alembic_version;
SQL
(
    cd "$backup"
    if command -v sha256sum >/dev/null; then
        sha256sum database.dump media.tar.gz config.tar.gz versions.txt
    else
        shasum -a 256 database.dump media.tar.gz config.tar.gz versions.txt
    fi
) > "$backup/SHA256SUMS"
complete=true
