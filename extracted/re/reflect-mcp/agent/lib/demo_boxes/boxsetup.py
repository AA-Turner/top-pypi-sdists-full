"""Set up one demo box over SSH.

A box is a droplet from the benchmark snapshot with Reflect installed from
PyPI (``uv tool install reflect-mcp==<version>``), a fresh project at
``/box``, the attendee as its only login user, the link-sign-in key, our
Claude key, our ElevenLabs key (the Overseer's voice), a token that can only
mail login codes to the attendee, and two services: the dashboard on port 443 with a
self-signed certificate (Cloudflare, in Full mode, talks to it) and the
dispatcher loop. Every step can run twice.
"""
from __future__ import annotations

import atexit
import json
import os
import secrets
import shlex
import tempfile
import time
from pathlib import Path
from typing import Callable

from agent.runtime.benchmark import bmk6_provisioner as _ssh

from . import config, weblabs

SshFn = Callable[[str, str, int], str]
ScpFn = Callable[[str, str, str, int], None]

PATH_PREFIX = "export PATH=/root/.local/bin:/usr/local/bin:$PATH; "

DASH_UNIT = """[Unit]
Description=Reflect dashboard (demo box)
After=network-online.target

[Service]
WorkingDirectory={root}
Environment=REFLECT_PROJECT={root}
EnvironmentFile=-{root}/agent/runtime/reflect.env
ExecStart=/root/.local/share/uv/tools/reflect-mcp/bin/python -m uvicorn agent.dashboard.app:app --host 0.0.0.0 --port 443 --ssl-keyfile {root}/agent/runtime/box.key --ssl-certfile {root}/agent/runtime/box.crt --proxy-headers --forwarded-allow-ips=*
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""

DISPATCH_UNIT = """[Unit]
Description=Reflect dispatcher loop (demo box)
After=network-online.target

[Service]
WorkingDirectory={root}
Environment=REFLECT_PROJECT={root}
EnvironmentFile=-{root}/agent/runtime/reflect.env
Environment=PATH=/root/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/bin/sh -c 'while true; do /root/.local/bin/reflect-dispatch; sleep 60; done'
Restart=always

[Install]
WantedBy=multi-user.target
"""

_key_dir: "tempfile.TemporaryDirectory | None" = None


def use_ssh_key() -> None:
    """Point the benchmark SSH helpers at the benchmark key, in a 0600 temp file."""
    global _key_dir
    if os.environ.get(_ssh.BENCHMARK_SSH_KEY_PATH_ENV):
        return
    _key_dir = tempfile.TemporaryDirectory(prefix="demo-ssh-")
    atexit.register(_key_dir.cleanup)
    p = Path(_key_dir.name) / "key"
    p.write_text(config.read_secret("benchmark-ssh-key") + "\n")
    p.chmod(0o600)
    os.environ[_ssh.BENCHMARK_SSH_KEY_PATH_ENV] = str(p)


def wait_ssh(ip: str, timeout_s: float = 240, *, _ssh_fn: "SshFn | None" = None) -> None:
    ssh = _ssh_fn or _ssh._ssh_run
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            ssh(ip, "true", 30)
            return
        except Exception:  # noqa: BLE001 - sshd not up yet
            if time.monotonic() >= deadline:
                raise TimeoutError(f"ssh to {ip} not up in {timeout_s:.0f}s")
            time.sleep(5)


def users_yaml(email: str) -> str:
    return f"version: 1\nusers:\n  - email: {email}\n    roles: [login]\ngroups: {{}}\n"


DEMO_THEME = {"theme.style": "phosphor", "theme.palette": "phosphor-blue"}


def settings_json(email: str) -> str:
    """The dashboard's per-user settings file, holding only the attendee's
    saved theme: style Phosphor glow, palette Phosphor Blue. The registry
    default is not touched, so nothing else on the box changes look."""
    return json.dumps({"users": {email.strip().lower(): dict(DEMO_THEME)}},
                      indent=2, sort_keys=True) + "\n"


def env_text(anthropic_key: str) -> str:
    key = anthropic_key.strip()
    if not key or "\n" in key:
        raise ValueError("Claude key is empty or has more than one line")
    # Reflect runs as root on a box. Claude refuses --dangerously-skip-permissions as root
    # unless IS_SANDBOX=1 is set, and the Overseer chat and wakes start it that way.
    return ("REFLECT_USE_API=1\n" "IS_SANDBOX=1\n" f"ANTHROPIC_API_KEY={key}\n"
            f"REFLECT_WAKE_MAX_USD_BUDGET={_ssh.BOX_WAKE_MAX_USD}\n"
            f"REFLECT_WAKE_MAX_TURNS={_ssh.BOX_WAKE_MAX_TURNS}\n")


def elevenlabs_text(key: str) -> str:
    """The ElevenLabs key as the dashboard reads it. Never printed."""
    k = key.strip()
    if "\n" in k:
        raise ValueError("ElevenLabs key has more than one line")
    return k


def _put(ssh: SshFn, scp: ScpFn, ip: str, text: str, remote: str, mode: str = "600") -> None:
    with _ssh._temp_secret_file(text) as tmp:
        scp(tmp, ip, remote, 30)
    ssh(ip, f"chmod {mode} {shlex.quote(remote)}", 15)


def put_voice_key(ip: str, key: str, *, _ssh_fn: "SshFn | None" = None,
                  _scp_fn: "ScpFn | None" = None) -> None:
    """Put the ElevenLabs key on a box where its dashboard reads it (mode 600).

    The dashboard reads the file for every ElevenLabs call and makes the box's
    own voice agent from it on first use, so a running box needs no restart.
    Teardown destroys the droplet and the key with it."""
    text = elevenlabs_text(key)
    if not text:
        raise ValueError("ElevenLabs key is empty")
    _put(_ssh_fn or _ssh._ssh_run, _scp_fn or _ssh._scp_file, ip, text,
         f"{config.BOX_ROOT}/agent/secrets/{config.ELEVENLABS_SECRET}")


def put_mail_token(ip: str, token: str, *, _ssh_fn: "SshFn | None" = None,
                   _scp_fn: "ScpFn | None" = None) -> None:
    """Put the box's login-code token where its dashboard reads the mailer
    bearer (mode 600). The dashboard reads the file on every login, so a
    running box needs no restart. See mail_token.py for what it can send."""
    if not token.startswith("bx1.") or "\n" in token:
        raise ValueError("not a box mail token; a box never gets the mailer bearer")
    _put(_ssh_fn or _ssh._ssh_run, _scp_fn or _ssh._scp_file, ip, token,
         f"{config.BOX_ROOT}/agent/secrets/mailer.bearer")


def setup_box(ip: str, *, email: str, host: str, link_key: str, version: str,
              anthropic_key: str, elevenlabs_key: str = "",
              mail_token: str = "", _ssh_fn: "SshFn | None" = None, _scp_fn: "ScpFn | None" = None) -> None:
    """Install and start Reflect on the box at ``ip`` for one attendee."""
    ssh = _ssh_fn or _ssh._ssh_run
    scp = _scp_fn or _ssh._scp_file
    root = config.BOX_ROOT
    secrets_dir = f"{root}/agent/secrets"
    env = env_text(anthropic_key)
    el_key = elevenlabs_text(elevenlabs_key)

    ssh(ip, PATH_PREFIX + f"uv tool install --force --python {config.BOX_PYTHON} "
            f"reflect-mcp=={shlex.quote(version)}", 900)
    # reflect init refuses to run without scry on PATH, and the snapshot has none.
    ssh(ip, PATH_PREFIX + f"uv tool install --python {config.BOX_PYTHON} scry-mcp", 600)
    ssh(ip, PATH_PREFIX + f"test -d {root}/agent || reflect init {Path(root).name} "
            f"--path {Path(root).parent}", 300)
    ssh(ip, f"mkdir -p {secrets_dir} {root}/agent/runtime && chmod 700 {secrets_dir}", 15)
    _put(ssh, scp, ip, users_yaml(email), f"{secrets_dir}/users.yaml")
    # Seed the attendee's theme once. A re-run keeps the file, so a theme the
    # attendee has since chosen in Settings is not put back.
    state_dir = f"{root}/agent/runtime/state"
    seed = f"{state_dir}/.dashboard-settings.seed"
    ssh(ip, f"mkdir -p {shlex.quote(state_dir)}", 15)
    _put(ssh, scp, ip, settings_json(email), seed)
    ssh(ip, f"[ -f {shlex.quote(state_dir)}/dashboard-settings.json ] "
            f"&& rm -f {shlex.quote(seed)} "
            f"|| mv {shlex.quote(seed)} {shlex.quote(state_dir)}/dashboard-settings.json", 15)
    _put(ssh, scp, ip, secrets.token_hex(32), f"{secrets_dir}/reflect-dashboard.session_secret")
    _put(ssh, scp, ip, link_key, f"{secrets_dir}/demo-link.secret")
    if el_key:
        put_voice_key(ip, el_key, _ssh_fn=ssh, _scp_fn=scp)
    if mail_token:
        put_mail_token(ip, mail_token, _ssh_fn=ssh, _scp_fn=scp)
    # The originator's weblab treatments, as they are today, as box defaults.
    env += weblabs.lines_for_box(ssh, ip)
    _put(ssh, scp, ip, env, f"{root}/agent/runtime/reflect.env")
    ssh(ip, f"test -f {root}/agent/runtime/box.crt || openssl req -x509 -newkey rsa:2048 -nodes "
            f"-days 7 -subj /CN={shlex.quote(host)} -keyout {root}/agent/runtime/box.key "
            f"-out {root}/agent/runtime/box.crt 2>/dev/null; chmod 600 {root}/agent/runtime/box.key", 60)
    _put(ssh, scp, ip, DASH_UNIT.format(root=root), "/etc/systemd/system/reflect-dash.service", "644")
    _put(ssh, scp, ip, DISPATCH_UNIT.format(root=root), "/etc/systemd/system/reflect-dispatch.service", "644")
    ssh(ip, "(command -v ufw >/dev/null && ufw allow 443/tcp >/dev/null || true); "
            "systemctl daemon-reload && systemctl enable --now reflect-dash reflect-dispatch "
            "&& systemctl restart reflect-dash", 60)
    wait_local_health(ip, _ssh_fn=ssh)


def wait_local_health(ip: str, timeout_s: float = 90, *, _ssh_fn: "SshFn | None" = None) -> None:
    ssh = _ssh_fn or _ssh._ssh_run
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            if '"ok"' in ssh(ip, "curl -sk https://127.0.0.1/healthz", 20):
                return
        except Exception:  # noqa: BLE001
            pass
        if time.monotonic() >= deadline:
            raise TimeoutError(f"dashboard on {ip} not healthy in {timeout_s:.0f}s")
        time.sleep(3)
