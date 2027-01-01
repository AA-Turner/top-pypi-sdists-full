#!/usr/bin/env bash
set -euo pipefail

export PATH="/data/jiangdazhi/miniconda3/envs/harbor/bin:$PATH"
export COSMOSFORGE_ROOT="${COSMOSFORGE_ROOT:-/data/cosmosforge}"
pg_bin="${COSMOSFORGE_PG_BIN:-/usr/lib/postgresql/17/bin}"
pg_root="$COSMOSFORGE_ROOT/postgres"
pg_port="${COSMOSFORGE_PG_PORT:-55433}"
socket_dir="$pg_root/socket"
log_dir="$COSMOSFORGE_ROOT/logs"
mkdir -p "$socket_dir" "$log_dir"
chmod 700 "$pg_root" "$socket_dir"
mkdir -p "$COSMOSFORGE_ROOT/bin"
install -m 755 /data/jiangdazhi/CosmosForge/deploy/public-cf-server.py "$COSMOSFORGE_ROOT/bin/cf-server"

(while true; do
  cf-server serve-provision >> "$log_dir/provision.log" 2>&1 || true
  sleep 3
done) &

if [ ! -f "$pg_root/data/PG_VERSION" ]; then
  "$pg_bin/initdb" -D "$pg_root/data" -U "$(id -un)" \
    --auth-local=trust --auth-host=reject --no-instructions
fi

export COSMOSFORGE_DATABASE_URL="dbname=cosmosforge user=$(id -un) host=$socket_dir port=$pg_port"
while true; do
  if ! pg_isready -h "$socket_dir" -p "$pg_port" -q; then
    "$pg_bin/pg_ctl" -D "$pg_root/data" \
      -o "-k $socket_dir -p $pg_port -h ''" \
      -l "$pg_root/postgres.log" start
  fi
  if [ "$(psql "$COSMOSFORGE_DATABASE_URL" -Atc \
    "SELECT 1 FROM pg_database WHERE datname='cosmosforge'")" != "1" ]; then
    createdb -h "$socket_dir" -p "$pg_port" -U "$(id -un)" cosmosforge
  fi
  cf-server serve --host 127.0.0.1 --port "${COSMOSFORGE_HTTP_PORT:-18080}" \
    >> "$log_dir/service.log" 2>&1 || true
  echo "[wrapper] service exited at $(date), restarting in 3s" >> "$log_dir/service.log"
  sleep 3
done
