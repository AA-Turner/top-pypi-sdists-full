#!/bin/sh
# @scry.entry
# id: code.tour-render-setup~a5bd44b0
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:tour", "tour", "topic:render-server", "render-server", "topic:droplet", "droplet"]
# summary: >
#   Sets up the tour's render server, run on it as root: Chrome, ffmpeg and a
#   virtual screen, the stream page unpacked from page.tar.gz, the folder the
#   box pushes the feed into, the supervisor as a service of its own user, a restart
#   every day at 09:00 UTC, a firewall that lets in SSH only and lets nothing
#   out to the reflect box, and a hosts line that blocks the signed-in
#   dashboard's name. Safe to run twice. Usage: setup.sh <dashboard-host>
#   <box-ip>... Also: tour-render.service, restart timer, ufw, cloud server.
# rationale: >
#   The server holds a stream key and streams to a public channel; it must
#   have no way to the box.
# applies: >
#   setting up or repairing the render server, changing its restart time or
#   its firewall
# seeded_questions:
#   - "How is the tour render server set up?"
#   - "When does the render service restart?"
# @scry.entry.end
set -eu

DASH_HOST="$1"
shift

export DEBIAN_FRONTEND=noninteractive
cloud-init status --wait >/dev/null 2>&1 || true
apt-get update -q
apt-get install -y -q xvfb ffmpeg fonts-dejavu-core ufw wget ca-certificates
if ! command -v google-chrome >/dev/null 2>&1; then
  wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
  apt-get install -y -q /tmp/chrome.deb
  rm -f /tmp/chrome.deb
fi

id tourrender >/dev/null 2>&1 || useradd --system --create-home --home-dir /var/lib/tour-render tourrender
install -d -m 0755 /opt/tour-render /etc/tour-render
install -m 0755 /root/tour-render/supervisor.py /opt/tour-render/supervisor.py
install -m 0644 /root/tour-render/card.html /opt/tour-render/card.html
rm -rf /opt/tour-render/page
install -d -m 0755 /opt/tour-render/page
tar -xzf /root/tour-render/page.tar.gz -C /opt/tour-render/page --no-same-owner
chmod -R a+rX /opt/tour-render/page
# The box writes air.json here over SSH; the render service only reads it.
install -d -m 0755 -o root -g root /var/lib/tour-render/feed
[ -f /etc/tour-render/env ] || printf 'PUSH=off\n' > /etc/tour-render/env

# The signed-in dashboard is never rendered, whatever the configuration says.
grep -q " $DASH_HOST\$" /etc/hosts || printf '0.0.0.0 %s\n:: %s\n' "$DASH_HOST" "$DASH_HOST" >> /etc/hosts
# Ubuntu cloud images rewrite /etc/hosts at boot unless told not to.
printf 'manage_etc_hosts: false\n' > /etc/cloud/cloud.cfg.d/99-tour-render.cfg

ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
for ip in "$@"; do
  ufw deny out to "$ip"
done
ufw --force enable

cat > /etc/systemd/system/tour-render.service <<'UNIT'
[Unit]
Description=Tour render server (screen, Chrome, ffmpeg)
After=network-online.target
Wants=network-online.target

[Service]
User=tourrender
ExecStart=/usr/bin/python3 /opt/tour-render/supervisor.py
Restart=always
RestartSec=5
KillMode=control-group

[Install]
WantedBy=multi-user.target
UNIT

cat > /etc/systemd/system/tour-render-restart.service <<'UNIT'
[Unit]
Description=Daily restart of the tour render server

[Service]
Type=oneshot
ExecStart=/usr/bin/systemctl restart tour-render.service
UNIT

cat > /etc/systemd/system/tour-render-restart.timer <<'UNIT'
[Unit]
Description=Restart the tour render server every day

[Timer]
OnCalendar=*-*-* 09:00:00 UTC
Persistent=false

[Install]
WantedBy=timers.target
UNIT

systemctl daemon-reload
systemctl enable tour-render.service tour-render-restart.timer
systemctl restart tour-render.service
systemctl start tour-render-restart.timer
echo "setup done"
