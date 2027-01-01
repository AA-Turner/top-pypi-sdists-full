# @scry.entry
# id: code.tour-render-deploy~944836b9
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:tour", "tour", "topic:twitch", "twitch", "topic:render-server", "render-server", "topic:droplet", "droplet"]
# summary: >
#   The commands that make and run the tour's render server, a DigitalOcean
#   droplet named reflect-tour-render: create (with the spend guard and the
#   84 dollar a month cap), setup, status, measure, screenshot, push-test,
#   push-on, push-off, destroy. It has its own SSH key (secret
#   tour-render.ssh_key). setup builds the stream page from dashboard-ui and
#   copies it to the server; push-on checks it is there and only then copies
#   the secret twitch.stream_key to the server. Also: render droplet, U4,
#   question 1463, question 1503, droplet.py, vite.stream.config.ts.
# rationale: >
#   The server is rebuilt, measured and switched on from these commands, so
#   the cost cap, the page and the key handling are in one place.
# applies: >
#   creating or destroying the render server, turning the Twitch push on or
#   off, measuring the server's CPU, taking a picture of the stream
# seeded_questions:
#   - "How do I turn the Twitch push on?"
#   - "How does a change to the stream page reach the render server?"
#   - "What does the tour render server cost a month?"
#   - "python3 -m agent.lib.tour_render.deploy status"
# @scry.entry.end
"""Make and run the tour's render server: python3 -m agent.lib.tour_render.deploy <command>."""
from __future__ import annotations

import argparse
import subprocess
import sys
import tarfile
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from agent.lib import spend_guard
from agent.lib.dashboard_url import dashboard_host
from agent.lib.root import resolve_project_root
from agent.lib.tour_render import droplet
from agent.lib.tour_render.droplet import RenderError, Server
from agent.lib.tour_render.server.supervisor import PAGE_DIR

PROVIDER = "digitalocean-tour-render"
SERVER_FILES = Path(__file__).parent / "server"
STREAM_SECRET = "twitch.stream_key"
ENV_PATH = "/etc/tour-render/env"
KEY_PATH = "/etc/tour-render/stream_key"


def box_addresses() -> list[str]:
    """This box's own addresses, which the server's firewall keeps it from."""
    text = subprocess.run(["hostname", "-I"], check=True, capture_output=True, text=True).stdout
    return [ip for ip in text.split() if ":" not in ip and not ip.startswith(("127.", "172.17."))]


def env_text(push: str) -> str:
    return f"PUSH={push}\n"


def build_page(folder: Path, ui: Path | None = None) -> Path:
    """Build the stream page from dashboard-ui into folder/page.tar.gz."""
    ui = ui or resolve_project_root() / "dashboard-ui"
    if not (ui / "node_modules").is_dir():
        raise RenderError("dashboard-ui/node_modules is missing; run bin/reflect-ui-build first")
    page = folder / "page"
    # Through sh: corepack's pnpm launcher can be a script with no shebang.
    done = subprocess.run(["sh", "-c", 'exec "$0" "$@"', "pnpm", "exec", "vite", "build", "--config",
                           "vite.stream.config.ts", "--outDir", str(page), "--emptyOutDir"],
                          cwd=ui, capture_output=True, text=True)
    if done.returncode != 0 or not (page / "stream.html").is_file():
        raise RenderError("the stream page did not build: " + (done.stderr or done.stdout)[-600:])
    packed = folder / "page.tar.gz"
    with tarfile.open(packed, "w:gz") as tar:
        tar.add(page, arcname=".")
    return packed


@contextmanager
def connected() -> Iterator[tuple[dict, Server]]:
    found = droplet.find()
    if not found:
        raise RenderError("there is no render server; run create first")
    with droplet.private_key() as key:
        yield found, Server(found["ip"], key)


def cmd_create(args: argparse.Namespace) -> None:
    found = droplet.find()
    if found:
        print(f"the render server exists: {found['size_slug']} at {found['ip']}")
        return
    price = droplet.price_of(args.size)
    grant = spend_guard.authorize(PROVIDER, price, what=f"create {args.size}, one month at most")
    try:
        made = droplet.create(args.size)
    except Exception:
        spend_guard.settle(grant.call_id, 0, note="the droplet was not created")
        raise
    spend_guard.settle(grant.call_id, price, note=f"droplet {made}; billed by the hour up to this a month")
    for _ in range(60):
        found = droplet.find()
        if found and found["status"] == "active" and found["ip"]:
            break
        time.sleep(5)
    else:
        raise RenderError(f"droplet {made} did not become active in 5 minutes")
    with droplet.private_key() as key:
        Server(found["ip"], key).wait()
    print(f"created {args.size} ({price:.0f} US dollars a month) at {found['ip']}")


def cmd_setup(args: argparse.Namespace) -> None:
    with tempfile.TemporaryDirectory() as tmp, connected() as (_, server):
        packed = build_page(Path(tmp))
        server.run("rm -rf /root/tour-render && mkdir -p /root/tour-render")
        server.put(packed, "/root/tour-render/page.tar.gz")
        for name in ("supervisor.py", "card.html", "setup.sh"):
            server.put(SERVER_FILES / name, f"/root/tour-render/{name}")
        out = server.run(" ".join(["sh /root/tour-render/setup.sh", dashboard_host(), *box_addresses()]),
                         timeout=900)
    print(out.strip().splitlines()[-1])


def cmd_status(args: argparse.Namespace) -> None:
    with connected() as (found, server):
        print(f"{found['size_slug']} in {found['region']['slug']} at {found['ip']}")
        print(server.run(
            "systemctl is-active tour-render.service; systemctl list-timers tour-render-restart.timer --no-pager; "
            f"cat {ENV_PATH}; journalctl -u tour-render -n 8 --no-pager -o cat; ufw status verbose"))


# Run on the server: total CPU from /proc/stat over N seconds, then the largest processes.
MEASURE = """
import subprocess, sys, time
def read():
    v = [int(x) for x in open('/proc/stat').readline().split()[1:9]]
    return sum(v), v[3] + v[4]
t0, i0 = read(); time.sleep(int(sys.argv[1])); t1, i1 = read()
cores = sum(1 for l in open('/proc/stat') if l[:3] == 'cpu' and l[3].isdigit())
busy = 1 - (i1 - i0) / (t1 - t0)
print(f'cpu: {busy * cores:.2f} of {cores} vCPU busy ({busy * 100:.0f}%)')
print(subprocess.run(['ps', '-eo', 'pcpu,rss,comm', '--sort=-pcpu'], capture_output=True, text=True).stdout[:420])
print(open('/proc/meminfo').read().split('MemAvailable:')[1].split('\\n')[0].strip(), 'memory available')
"""


def cmd_measure(args: argparse.Namespace) -> None:
    with connected() as (_, server):
        print(server.run(f"python3 - {int(args.seconds)}", stdin=MEASURE, timeout=args.seconds + 60))


def _grab(server: Server, source: str, out: Path) -> None:
    server.run(f"ffmpeg -hide_banner -loglevel error {source} -frames:v 1 -y /tmp/shot.png")
    server.get("/tmp/shot.png", out)


def cmd_screenshot(args: argparse.Namespace) -> None:
    with connected() as (_, server):
        _grab(server, "-f x11grab -draw_mouse 0 -video_size 1920x1080 -i :99", args.out)
    print(f"the server's screen: {args.out}")


def _apply(server: Server, push: str) -> None:
    server.run(f"cat > {ENV_PATH}", stdin=env_text(push))
    server.run("systemctl restart tour-render.service")


def cmd_push_test(args: argparse.Namespace) -> None:
    """Push to a listener on the server itself and keep what arrived."""
    with connected() as (_, server):
        try:
            server.run("rm -f /tmp/test.flv; nohup timeout 90 ffmpeg -hide_banner -loglevel error -listen 1 "
                       f"-i rtmp://127.0.0.1:1935/test/card -t {int(args.seconds)} -c copy -y /tmp/test.flv "
                       ">/tmp/listener.log 2>&1 </dev/null &")
            _apply(server, "test")
            time.sleep(args.seconds + 25)
            print(server.run("ffprobe -v error -show_entries "
                             "stream=codec_name,width,height,avg_frame_rate:format=duration,bit_rate "
                             "-of default=noprint_wrappers=1 /tmp/test.flv").strip())
            _grab(server, "-sseof -1 -i /tmp/test.flv", args.out)
        finally:
            _apply(server, "off")
    print(f"a frame of what arrived: {args.out}")


def cmd_push_on(args: argparse.Namespace) -> None:
    key = droplet.secret(STREAM_SECRET)
    with connected() as (_, server):
        if server.run(f"test -f {PAGE_DIR}/stream.html && echo there || true").strip() != "there":
            raise RenderError("the stream page is not on the server; run setup first. Nothing changed")
        server.run(f"install -m 0400 -o tourrender -g tourrender /dev/stdin {KEY_PATH}", stdin=key + "\n")
        _apply(server, "on")
    print("the push to Twitch is on")


def cmd_push_off(args: argparse.Namespace) -> None:
    with connected() as (_, server):
        _apply(server, "off")
        server.run(f"rm -f {KEY_PATH} && systemctl restart tour-render.service")
    print("the push to Twitch is off and the stream key is off the server")


def cmd_destroy(args: argparse.Namespace) -> None:
    found = droplet.find()
    if not found:
        print("there is no render server")
        return
    droplet.destroy(found["id"])
    droplet.known_hosts().unlink(missing_ok=True)
    print(f"destroyed {found['name']}")


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="python3 -m agent.lib.tour_render.deploy", description=__doc__)
    sub = top.add_subparsers(dest="command", required=True)
    sub.add_parser("create").add_argument("--size", default=droplet.SIZE)
    sub.add_parser("setup")
    sub.add_parser("status")
    sub.add_parser("measure").add_argument("--seconds", type=int, default=60)
    sub.add_parser("screenshot").add_argument("out", type=Path)
    test = sub.add_parser("push-test")
    test.add_argument("out", type=Path)
    test.add_argument("--seconds", type=int, default=20)
    sub.add_parser("push-on")
    sub.add_parser("push-off")
    sub.add_parser("destroy")
    return top


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        globals()["cmd_" + args.command.replace("-", "_")](args)
    except (RenderError, spend_guard.SpendRefused) as reason:
        print(f"tour-render: {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
