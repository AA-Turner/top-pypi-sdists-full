#!/usr/bin/env bash
# Run as root on each worker host; restarts Docker after installing the tunnel.
set -euo pipefail
if [[ $EUID != 0 || $# != 1 ]]; then
  echo "Usage: sudo bash $0 /secure/path/device.conf" >&2
  exit 2
fi
command -v wg-quick >/dev/null || { echo 'Install wireguard-tools first.' >&2; exit 1; }
install -d -m 700 /etc/wireguard
if [[ -e /etc/wireguard/cf-download.conf ]]; then
  echo 'Existing cf-download.conf found; review it before replacing it.' >&2
  exit 1
fi
install -m 600 "$1" /etc/wireguard/cf-download.conf
# The measured path needs a smaller tunnel MTU to avoid TLS stalls.
sed -i '/^[[:space:]]*MTU[[:space:]]*=/d; /\[Interface\]/a MTU = 1280' /etc/wireguard/cf-download.conf
systemctl enable --now wg-quick@cf-download
status=$(curl --silent --show-error --noproxy '' --connect-timeout 10 --max-time 20 \
  --proxy http://10.66.0.1:3128 --output /dev/null --write-out '%{http_code}' \
  https://registry-1.docker.io/v2/)
[[ $status == 401 ]] || { echo "Registry probe failed: $status" >&2; exit 1; }
install -d /etc/systemd/system/docker.service.d
cat > /etc/systemd/system/docker.service.d/cosmosforge-download-proxy.conf <<'EOF'
[Unit]
Wants=wg-quick@cf-download.service
After=wg-quick@cf-download.service
[Service]
Environment="HTTP_PROXY=http://10.66.0.1:3128"
Environment="HTTPS_PROXY=http://10.66.0.1:3128"
Environment="NO_PROXY=localhost,127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,host.docker.internal,.internal"
EOF
systemctl daemon-reload
systemctl restart docker
docker info --format '{{.HTTPProxy}} {{.HTTPSProxy}}'
