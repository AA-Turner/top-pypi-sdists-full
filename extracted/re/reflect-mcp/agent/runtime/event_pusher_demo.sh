#!/usr/bin/env bash
# event_pusher_demo.sh — FR2.20 demo cut for reflect-instance droplet.
#
# Posts a single synthetic `inbox.delivered` event to the dashboard
# worker's /internal/event-stream receiver so the SPA WS client can
# render a live row update during the FR2.17–FR2.21 demo loop.
#
# Spec: spec.dashboard-customer-instance-api~d2e02707 §FR2.20.
# Followup: agent/runtime/tracks/reflect-worker/followup/
#   2026-05-22T00-39-12Z-...-droplet-event-pusher-internal-event-stream-fr2-20-demo-cut.md
#
# Bearer source (in priority order):
#   1. $INTERNAL_MIRROR_BEARER env var
#   2. agent/secrets/reflecttech-internal-mirror.bearer (repo-local)
#
# Inputs (env, with defaults):
#   INSTANCE_ID  — demo instance uuid          (default: demo-00000000-0000-4000-8000-000000000001)
#   ENDPOINT     — receiver URL               (default: https://dashboard.reflecttech.ai/internal/event-stream)
#   MESSAGE_ID   — event message_id            (default: demo-msg-001)
#   TRACK        — event track                 (default: main)
#   FROM         — event from                  (default: originator)
#   KIND         — event kind                  (default: report)
#   SUBJECT      — event subject               (default: "demo synthetic delivery")
#
# Exit codes:
#   0   2xx response from receiver
#   1   missing bearer
#   2   HTTP non-2xx
#
set -euo pipefail

INSTANCE_ID="${INSTANCE_ID:-demo-00000000-0000-4000-8000-000000000001}"
ENDPOINT="${ENDPOINT:-https://dashboard.reflecttech.ai/internal/event-stream}"
MESSAGE_ID="${MESSAGE_ID:-demo-msg-001}"
TRACK="${TRACK:-main}"
FROM="${FROM:-originator}"
KIND="${KIND:-report}"
SUBJECT="${SUBJECT:-demo synthetic delivery}"

# Resolve bearer.
if [[ -n "${INTERNAL_MIRROR_BEARER:-}" ]]; then
  BEARER="$INTERNAL_MIRROR_BEARER"
else
  # Locate repo root by walking up to find agent/secrets/.
  here="$(cd "$(dirname "$0")" && pwd)"
  root="$here"
  while [[ "$root" != "/" && ! -f "$root/agent/secrets/reflecttech-internal-mirror.bearer" ]]; do
    root="$(dirname "$root")"
  done
  secret_file="$root/agent/secrets/reflecttech-internal-mirror.bearer"
  if [[ ! -f "$secret_file" ]]; then
    echo "ERROR: INTERNAL_MIRROR_BEARER not set and $secret_file not found" >&2
    exit 1
  fi
  BEARER="$(tr -d '\n' < "$secret_file")"
fi

TS_MS="$(date +%s)000"
BODY=$(cat <<EOF
{"kind":"event_stream","instance_id":"$INSTANCE_ID","events":[{"type":"inbox.delivered","track":"$TRACK","message_id":"$MESSAGE_ID","from":"$FROM","kind":"$KIND","ts_ms":$TS_MS,"subject":"$SUBJECT"}]}
EOF
)

echo "POST $ENDPOINT"
echo "instance_id: $INSTANCE_ID"
echo "body: $BODY"

http_code=$(curl -sS -o /tmp/event_pusher_demo.out -w "%{http_code}" \
  -X POST "$ENDPOINT" \
  -H "Authorization: Bearer $BEARER" \
  -H "Content-Type: application/json" \
  -d "$BODY")

echo "HTTP $http_code"
echo "response: $(cat /tmp/event_pusher_demo.out)"

if [[ "$http_code" =~ ^2 ]]; then
  exit 0
else
  exit 2
fi
