#!/bin/sh
# Restore a trusted backup.sh snapshot into an empty Compose project.
set -eu
mode=restore
case "${1:-}" in
    --check) mode=check; shift ;;
    --legacy) mode=legacy; shift ;;
esac
backup=${1:?Usage: sh deploy/restore.sh [--check|--legacy] BACKUP_DIRECTORY}
if [ -f "$backup/SHA256SUMS" ]; then
    (
        cd "$backup"
        if command -v sha256sum >/dev/null; then
            sha256sum database.dump media.tar.gz config.tar.gz versions.txt
        else
            shasum -a 256 database.dump media.tar.gz config.tar.gz versions.txt
        fi
    ) | cmp - "$backup/SHA256SUMS" || { echo "SHA-256 mismatch" >&2; exit 1; }
    cat "$backup/versions.txt"
elif [ "$mode" != legacy ] || [ -e "$backup/versions.txt" ]; then
    echo 'Missing SHA256SUMS. For a trusted old snapshot only, use --legacy.' >&2
    exit 1
fi
for file in database.dump media.tar.gz config.tar.gz; do
    test -s "$backup/$file" || { echo "Missing or empty $file" >&2; exit 1; }
done
for name in media config; do
    gzip -t "$backup/$name.tar.gz"
    tar -tzf "$backup/$name.tar.gz" >/dev/null
done
volume() {
    docker compose run --rm --no-deps -T --entrypoint python app -c '
import pathlib, sys, tarfile
root = pathlib.Path("/app", sys.argv[1])
if sys.argv[2] != "inspect" and any(root.iterdir()):
    sys.exit(f"{root} is not empty")
with tarfile.open(fileobj=sys.stdin.buffer, mode="r|gz") as archive:
    for member in archive:
        if not (member.isfile() or member.isdir()) or member.name.startswith("/") or ".." in pathlib.Path(member.name).parts:
            sys.exit("Unexpected archive entry")
        if sys.argv[2] == "restore":
            archive.extract(member, root, filter="data")
' "$1" "$2" < "$backup/$1.tar.gz"
}
if [ "$mode" = check ]; then
    docker compose run --rm --no-deps -T --entrypoint pg_restore db --exit-on-error --file=/dev/null < "$backup/database.dump"
    volume media inspect
    volume config inspect
    echo "Snapshot verified"
    exit 0
fi
running=$(docker compose ps --status running --services)
if printf '%s\n' "$running" | grep -Eq '^(app|backup|migrate)$'; then
    echo "Stop application, migrations and backup worker first. Use a fresh project." >&2
    exit 1
fi
docker compose up -d --wait db
docker compose exec -T db pg_restore --exit-on-error --file=/dev/null < "$backup/database.dump"
empty=$(docker compose exec -T db sh -c 'psql -XAt -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT NOT EXISTS (SELECT FROM pg_class WHERE relnamespace = 'public'::regnamespace);
SQL
)
test "$empty" = t || { echo 'Database is not empty' >&2; exit 1; }
volume media check
volume config check
printf 'Restore %s to these empty volumes? Type RESTORE to continue: ' "$backup"
read -r answer
test "$answer" = RESTORE || { echo 'Cancelled' >&2; exit 1; }
docker compose exec -T db sh -c 'pg_restore --exit-on-error --single-transaction --no-owner --no-acl -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < "$backup/database.dump"
volume media restore
volume config restore
docker compose up -d app
