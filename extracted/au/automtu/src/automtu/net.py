from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys


def _run(cmd: list[str]) -> str:
    return subprocess.run(
        cmd, check=False, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
    ).stdout.strip()


SYSFS_NET = pathlib.Path("/sys/class/net")


def _ip_link_show(iface: str) -> str:
    return _run(["ip", "link", "show", "dev", iface])


def iface_exists(iface: str) -> bool:
    """
    True if the interface exists. Does not follow the /sys/class/net symlink;
    falls back to netlink when sysfs is unavailable.
    """
    if os.path.lexists(SYSFS_NET / iface):
        return True
    return bool(_ip_link_show(iface))


def list_ifaces() -> list[str]:
    """
    Return a sorted list of all network interfaces, netlink as fallback.
    Plain files in /sys/class/net (e.g. bonding_masters) are not interfaces.
    """
    try:
        return sorted(
            p.name for p in SYSFS_NET.iterdir() if p.is_symlink() or p.is_dir()
        )
    except OSError:
        out = _run(["ip", "-o", "link", "show"])
        return sorted(re.findall(r"^\d+:\s+([^:@\s]+)", out, flags=re.MULTILINE))


def read_iface_mtu(iface: str) -> int:
    """
    Read the interface MTU from sysfs, falling back to netlink.
    Raises RuntimeError if neither source reports an MTU.
    """
    try:
        return int((SYSFS_NET / iface / "mtu").read_text().strip())
    except (OSError, ValueError):
        pass

    m = re.search(r"\bmtu\s+(\d+)\b", _ip_link_show(iface))
    if not m:
        raise RuntimeError(
            f"Could not read MTU of {iface}: "
            f"{SYSFS_NET / iface / 'mtu'} is unreadable and "
            f"'ip link show dev {iface}' reported no MTU."
        )
    return int(m.group(1))


def set_iface_mtu(iface: str, mtu: int, dry: bool) -> None:
    if dry:
        print(f"[automtu] DRY-RUN: ip link set mtu {mtu} dev {iface}")
        return
    subprocess.run(["ip", "link", "set", "mtu", str(mtu), "dev", iface], check=True)


def require_root(*, dry: bool, needs_root: bool) -> None:
    if needs_root and (not dry) and os.geteuid() != 0:
        print(
            "[automtu][ERROR] Please run as root (sudo) or use --dry-run.",
            file=sys.stderr,
        )
        raise SystemExit(1)


def detect_egress_iface(ignore_vpn: bool = True) -> str | None:
    devs: list[str] = []
    for cmd in (
        ["ip", "-4", "route", "show", "default"],
        ["ip", "-6", "route", "show", "default"],
    ):
        for line in _run(cmd).splitlines():
            m = re.search(r"\bdev\s+(\S+)", line)
            if m:
                devs.append(m.group(1))

    if not devs:
        for cmd in (
            ["ip", "route", "get", "1.1.1.1"],
            ["ip", "-6", "route", "get", "2606:4700:4700::1111"],
        ):
            m = re.search(r"\bdev\s+(\S+)", _run(cmd))
            if m:
                devs.append(m.group(1))

    seen: set[str] = set()
    for d in devs:
        if not d or d == "lo" or not iface_exists(d):
            continue
        if ignore_vpn and re.match(r"^(wg|tun)\d*$", d):
            continue
        if d in seen:
            continue
        seen.add(d)
        return d
    return None


def default_route_uses_iface(iface: str) -> bool:
    pat = rf"\bdev\s+{re.escape(iface)}\b"
    for cmd in (
        ["ip", "-4", "route", "show", "default"],
        ["ip", "-6", "route", "show", "default"],
    ):
        if re.search(pat, _run(cmd)):
            return True
    return False
