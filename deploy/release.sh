#!/usr/bin/env bash
# Installed by the operator; never execute scripts from a downloaded release.
set -euo pipefail
umask 077
cd /opt/campuscraft
exec 9>sync.lock
flock -n 9 || exit 0
repo=emmm2315/CSUCampusCraft
branch=refactor/go-vue-postgres
api=https://api.github.com/repos/$repo
site=craft.emmm2315.com
state=/opt/campuscraft/deployment
mkdir -p "$state"
tmp=$(mktemp -d "$state/tmp.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
fetch() {
  curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 12 --max-time 180 --retry 2 "$1" -o "$2" ||
  curl -fsSL --proto '=https' --proto-redir '=https' --proxy http://127.0.0.1:7890 --connect-timeout 12 --max-time 240 --retry 1 "$1" -o "$2"
}
head_sha() {
  fetch "$api/git/ref/heads/$branch" "$tmp/head"
  jq -er '.object.sha' "$tmp/head"
}
health() {
  local url=$1 rev=$2
  [[ $(curl -fsS --max-time 6 "$url/revision.txt") == "$rev" ]] &&
  curl -fsS --max-time 6 "$url/api/v1/categories" | jq -e 'type=="array"' >/dev/null &&
  curl -fsS --max-time 6 "$url/api/v1/session" | jq -e '.siteKey | length>0' >/dev/null &&
  curl -fsS --max-time 6 "$url/admin/login" | grep -q 'id="app"'
}
route() {
  local from=$1 to=$2
  cp /etc/caddy/Caddyfile "$tmp/before"
  python3 -IB - "$from" "$to" "$tmp" <<'PY'
import sys,pathlib
sys.path.insert(0, "/opt/campuscraft/ops")
from ops import reroute
old,new,folder=sys.argv[1:]
d=pathlib.Path(folder)
text=(d/'before').read_bytes().decode()
(d/'candidate').write_bytes(reroute(text,old,new).encode())
PY
  caddy validate --config "$tmp/candidate" --adapter caddyfile >/dev/null
  cmp "$tmp/before" /etc/caddy/Caddyfile
  install -m644 "$tmp/candidate" /etc/caddy/Caddyfile
  if ! systemctl reload caddy; then
    install -m644 "$tmp/before" /etc/caddy/Caddyfile
    systemctl reload caddy
    exit 1
  fi
}
active=$(python3 -IB -c 'import sys; sys.path.insert(0, "/opt/campuscraft/ops"); import ops; print(ops.active_slot())')
[[ "$active" =~ ^419[12]$ ]]
current=$(curl -fsS --max-time 5 "http://127.0.0.1:$active/revision.txt" || cat "$state/current" 2>/dev/null || true)
[[ "$current" =~ ^[0-9a-f]{40}$ ]]
if [[ ${1:-} == rollback ]]; then
  read -r port sha < "$state/previous"
  [[ $port =~ ^419[12]$ && $sha =~ ^[0-9a-f]{40}$ && $port != "$active" ]]
  health "http://127.0.0.1:$port" "$sha"
  touch "$state/paused"
else
  if [[ -e "$state/paused" ]]; then echo "Deployment paused"; exit 0; fi
  fetch "$api/actions/workflows/ci.yml/runs?branch=refactor%2Fgo-vue-postgres&event=push&per_page=1" "$tmp/run"
  sha=$(jq -r --arg repo "$repo" --arg branch "$branch" '.workflow_runs[0]|select(.head_repository.full_name==$repo and .head_branch==$branch and .event=="push" and .conclusion=="success" and .status=="completed")|.head_sha' "$tmp/run")
  [[ $sha =~ ^[0-9a-f]{40}$ ]] || { echo "Awaiting successful CI"; exit 0; }
  if [[ "$current" == "$sha" ]]; then health "http://127.0.0.1:$active" "$sha"; echo "Healthy $sha"; exit 0; fi
  [[ $(head_sha) == "$sha" ]] || exit 0
  # Leave disk headroom for the download and fail closed if backups are unavailable.
  [[ $(df -B1 --output=avail "$state" | tail -1) -gt 2147483648 ]]
  [[ -x /opt/campuscraft/ops/backup.sh ]] || { echo "Backup service missing" >&2; exit 1; }
  fetch "$api/releases/tags/campus-$sha" "$tmp/release"
  digest=$(jq -er '.assets[] | select(.name=="campuscraft.tar.zst") | .digest' "$tmp/release")
  [[ $digest =~ ^sha256:[0-9a-f]{64}$ ]]
  fetch "https://github.com/$repo/releases/download/campus-$sha/campuscraft.tar.zst" "$tmp/images"
  echo "${digest#sha256:}  $tmp/images" | sha256sum -c -
  zstd -dc "$tmp/images" | docker load
  for part in api web; do
    [[ $(docker image inspect "campuscraft-$part:$sha" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}') == "$sha" ]]
  done
  # Wait for the verified dump before replacing the standby or running migrations.
  systemctl start craft-backup.service
  port=4191
  if [[ $active == 4191 ]]; then port=4192; fi
  net=craft-slot-$port
  for part in web api; do
    name=craft-$part-$port
    if docker inspect "$name" >/dev/null 2>&1; then
      [[ $(docker inspect "$name" --format '{{index .Config.Labels "app"}}') == campuscraft ]]
      docker rm -f "$name" >/dev/null
    fi
  done
  docker network inspect "$net" >/dev/null 2>&1 || docker network create "$net"
  log_opts=(--log-driver json-file --log-opt max-size=10m --log-opt max-file=3)
  docker create "${log_opts[@]}" --name "craft-api-$port" --label app=campuscraft --label revision="$sha" --network "$net" --network-alias api --restart unless-stopped --memory 384m --cpus 1 --cap-drop ALL --read-only --security-opt no-new-privileges --env-file api.env "campuscraft-api:$sha"
  docker network connect craft-private "craft-api-$port"
  docker start "craft-api-$port"
  docker run -d "${log_opts[@]}" --name "craft-web-$port" --label app=campuscraft --label revision="$sha" --network "$net" --restart unless-stopped --memory 96m --cpus 0.5 -p "127.0.0.1:$port:80" "campuscraft-web:$sha"
  for i in {1..30}; do
    if health "http://127.0.0.1:$port" "$sha" 2>/dev/null; then break; fi
    sleep 1
  done
  health "http://127.0.0.1:$port" "$sha"
  [[ $(head_sha) == "$sha" ]] || exit 0
fi
# Prepopulate the incoming web slot with the existing heartbeat; do not
# manufacture a new timestamp while the monitor is paused by the release lock.
if [[ -f ops/status.json ]]; then
  [[ $(docker inspect "craft-web-$port" --format '{{index .Config.Labels "app"}} {{index .Config.Labels "revision"}}') == "campuscraft $sha" ]]
  python3 -IB -c 'import sys; sys.path.insert(0, "/opt/campuscraft/ops"); import ops; print(ops.saved_heartbeat())' | docker exec -i "craft-web-$port" sh -ec \
    'cd /usr/share/nginx/html; cat > .health.tmp; mv .health.tmp craft-health.json'
fi
# Do not let a scheduled configuration backup see half-written version records.
# Acquire only after the pre-deploy backup service has finished.
exec 8>ops/backup.lock
flock -w 90 8
echo "$active $current" > "$tmp/previous"
echo "$sha" > "$tmp/current"
route "$active" "$port"
if ! health "https://$site" "$sha"; then
  route "$port" "$active"
  echo "Reverted proxy to $active" >&2
  exit 1
fi
mv -T "$tmp/previous" "$state/previous"
mv -T "$tmp/current" "$state/current"
echo "Deployed $sha on $port"
