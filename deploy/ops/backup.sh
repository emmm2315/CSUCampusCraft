#!/usr/bin/env bash
# Only the existing CampusCraft PostgreSQL volume is a valid source.
set -euo pipefail
umask 077
cd /opt/campuscraft/ops
export GNUPGHOME="$PWD/gnupg"
store=/var/backups/campuscraft
[[ $(realpath "$store") == "$store" && $(stat -c '%u:%a' "$store") == 0:700 ]]
[[ ! -L backup.key && -f backup.key && $(stat -c '%u:%a' backup.key) == 0:600 && -s backup.key ]]
exec 8>backup.lock
flock -w 90 8
src=$(docker inspect craft-db --format '{{.Id}}')
[[ $(docker inspect "$src" --format '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Name}}{{end}}{{end}}') == craft-pg-data ]]
[[ $(docker inspect "$src" --format '{{.Name}}') == /craft-db ]]
crypt=(gpg --batch --quiet --no-symkey-cache --pinentry-mode loopback --passphrase-file "$PWD/backup.key")
prefix=craft-$(date -u +%Y%m%dT%H%M%SZ)
stage=$(mktemp -d "$store/.staging-XXXXXXXX")
probe=
cleanup(){
  if [[ -n "$probe" ]]; then docker rm -f "$probe" >/dev/null || true; fi
  rm -rf -- "$stage"
}
trap cleanup EXIT
trap 'exit 1' TERM INT
if [[ ${1:-backup} == backup ]]; then
  [[ $(df -B1 --output=avail "$store" | tail -1) -gt 2147483648 ]]
  # Do not restore stale sessions or checkout tokens. Keep the table definition.
  docker exec "$src" nice -n 15 pg_dump -U craft -d craft -Fc --no-owner --no-acl \
    --lock-wait-timeout=5s --exclude-table-data=public.web_session |
    "${crypt[@]}" --symmetric --cipher-algo AES256 --compress-algo none --output "$stage/db.dump.gpg"
  # Read the entire archive, not just the header or table of contents.
  "${crypt[@]}" --decrypt "$stage/db.dump.gpg" |
    docker exec -i "$src" nice -n 15 pg_restore --exit-on-error --file=/dev/null
  # No host-wide configuration, third-party sites or backup keys in the bundle.
  tar -C /opt/campuscraft -cf - api.env db.env deployment/current deployment/previous bin/release |
    "${crypt[@]}" --symmetric --cipher-algo AES256 --output "$stage/config.tar.gpg"
  "${crypt[@]}" --decrypt "$stage/config.tar.gpg" | tar -tf - >/dev/null
  (cd "$stage"; sha256sum db.dump.gpg config.tar.gpg > SHA256SUMS)
  cp ../deployment/current "$stage/revision"
  chmod 600 "$stage/revision"
  date +%s >"$stage/created"
  test ! -e "$store/$prefix"
  mv -T "$stage" "$store/$prefix"
  echo "Backup verified: $prefix ($(stat -c %s "$store/$prefix/db.dump.gpg") bytes)"
  python3 retention.py "$store"
  exit 0
fi
[[ $1 == verify ]]
latest=$(python3 -B -c 'from pathlib import Path; import retention,sys; print(retention.folders(Path(sys.argv[1]))[-1].name)' "$store")
[[ $latest =~ ^craft-[0-9]{8}T[0-9]{6}Z$ ]]
(cd "$store/$latest"; sha256sum db.dump.gpg config.tar.gpg | cmp - SHA256SUMS)
"${crypt[@]}" --decrypt "$store/$latest/config.tar.gpg" | tar -tf - |
  cmp - <(printf '%s\n' api.env db.env deployment/current deployment/previous bin/release)
image=$(docker inspect "$src" --format '{{.Image}}')
# No production mounts, no published ports, no Docker network or persistent volume.
probe=$(docker run -d --rm --name "craft-restore-$prefix" --label app=campuscraft-restore \
  --network none --cpus 0.5 --memory 384m --pids-limit 80 --log-driver local --log-opt max-size=2m \
  --tmpfs /var/lib/postgresql/data:rw,nosuid,nodev,size=220m \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_USER=craft -e POSTGRES_DB=verify \
  --entrypoint timeout "$image" -k 15 900 docker-entrypoint.sh postgres \
  -c shared_buffers=16MB -c max_connections=12 -c listen_addresses=127.0.0.1)
for i in {1..60}; do
  if docker exec "$probe" pg_isready -h 127.0.0.1 -U craft -d verify >/dev/null; then break; fi
  sleep 1
done
docker exec "$probe" pg_isready -h 127.0.0.1 -U craft -d verify
"${crypt[@]}" --decrypt "$store/$latest/db.dump.gpg" |
  docker exec -i "$probe" pg_restore -U craft -d verify --single-transaction --no-owner --no-acl
docker exec -i "$probe" psql -X -v ON_ERROR_STOP=1 -U craft -d verify <<'SQL'
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM web_session) OR NOT EXISTS (SELECT 1 FROM schema_migrations)
     OR NOT EXISTS (SELECT 1 FROM store_user WHERE role='ADMIN')
     OR (SELECT count(*) FROM pg_constraint WHERE contype='c' AND connamespace='public'::regnamespace)<42
     OR EXISTS (SELECT 1 FROM sales_order o LEFT JOIN
       (SELECT order_id,sum(line_amount) amount FROM sales_order_item GROUP BY order_id) s
       ON s.order_id=o.id WHERE s.amount IS DISTINCT FROM o.total_amount)
  THEN RAISE EXCEPTION 'Restore consistency check failed'; END IF;
END $$;
SELECT (SELECT count(*) FROM store_user) users, (SELECT count(*) FROM category) categories,
 (SELECT count(*) FROM product) products, (SELECT count(*) FROM product_image) images,
 (SELECT count(*) FROM cart_item) cart_rows, (SELECT count(*) FROM sales_order) orders,
 (SELECT count(*) FROM sales_order_item) lines, (SELECT count(*) FROM user_address) addresses,
 (SELECT count(*) FROM product_favorite) favorites, (SELECT count(*) FROM product_review) reviews,
 (SELECT count(*) FROM web_session) sessions, (SELECT count(*) FROM schema_migrations) migrations;
SQL
printf '%s %s\n' "$(date +%s)" "$latest" > restore.ok.new
mv -T restore.ok.new restore.ok
echo "Isolated restore passed: $latest"
