"""The measured node preflight — "can this machine be my node?" (remote-node
program N2 half 1, 2026-09-08; N4 rides inside it).

ONE aggregation, read by the route (``GET /api/node/preflight``), the
``node_preflight`` tool and ``agntspace node preflight`` (Rule 25's
shared-path corollary), rendered by Settings → Security → Node.

Two halves, deliberately separate:

- ``measure`` — everything is MEASURED from the live machine and app state,
  never estimated: RAM (three platform branches — GlobalMemoryStatusEx,
  ``/proc/meminfo``, ``sysctl``/``vm_stat``), disk at the vault, a GPU
  (``nvidia-smi``, or Apple silicon's unified memory), Ollama and its models,
  the LLM routing's locality, whether the server listens beyond loopback,
  TLS, whether the configured names resolve to THIS machine, the keep-awake
  hold, paired devices. A block that cannot be measured says so
  (``None`` / ``"unknown"``); nothing is guessed.
- ``evaluate`` — pure over the measurements and the engine skill's YAML
  (``_meta/node-preflight/config/preflight.yaml``): the checks with a
  status each, and the verdict in words. Thresholds and every sentence live
  in the YAML (Rule 12); a missing key renders blank rather than inventing.

The one write here, ``enable_network_listening``, goes through the SAME
writer ``agntspace init --allow-remote-bind`` uses
(``setup.init.write_remote_bind_opt_in``) — the opt-in has one code path.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import socket
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

__all__ = [
    "measure_hardware",
    "measure",
    "evaluate",
    "build_node_preflight",
    "load_preflight_config",
    "enable_network_listening",
]

_GB = float(2**30)


# ── configuration ────────────────────────────────────────────────────────

def _shipped_config() -> dict[str, Any]:
    """The shipped YAML, for callers without a skill loader (tests, the CLI's
    own fallback). Empty when the defaults cannot be found."""
    try:
        import yaml

        from agntspace.setup.init import _find_defaults_dir

        path = _find_defaults_dir() / "skills" / "_meta" / "node-preflight" / "config" / "preflight.yaml"
        if path.is_file():
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        log.debug("shipped preflight config unavailable", exc_info=True)
    return {}


def load_preflight_config(raw: dict | None) -> dict[str, Any]:
    """``raw`` (the vault's copy via the skill loader) over the shipped file.
    Thresholds are coerced to floats; everything else is copied as is."""
    cfg = _shipped_config()
    for key, value in dict(raw or {}).items():
        if isinstance(value, dict) and isinstance(cfg.get(key), dict):
            merged = dict(cfg[key])
            merged.update(value)
            cfg[key] = merged
        else:
            cfg[key] = value
    thresholds = dict(cfg.get("thresholds") or {})
    for key in ("min_ram_gb", "min_free_disk_gb", "local_model_min_ram_gb"):
        try:
            thresholds[key] = float(thresholds.get(key)) if thresholds.get(key) is not None else None
        except (TypeError, ValueError):
            thresholds[key] = None
    cfg["thresholds"] = thresholds
    cfg.setdefault("checks", {})
    cfg.setdefault("verdict", {})
    return cfg


# ── measurement ──────────────────────────────────────────────────────────

def _ram_gb() -> tuple[float | None, float | None]:
    """(total, available) in GB — one explicit branch per platform; None
    where the platform does not tell us, never a guess."""
    try:
        if sys.platform == "win32":
            import ctypes

            class _MemStatus(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = _MemStatus()
            status.dwLength = ctypes.sizeof(_MemStatus)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]
                return None, None
            return status.ullTotalPhys / _GB, status.ullAvailPhys / _GB
        if sys.platform == "darwin":
            total = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], timeout=3, text=True).strip()) / _GB
            free: float | None = None
            try:
                out = subprocess.check_output(["vm_stat"], timeout=3, text=True)
                page = 4096
                pages_free = pages_inactive = 0
                for line in out.splitlines():
                    if "page size of" in line:
                        page = int("".join(ch for ch in line.split("page size of")[1] if ch.isdigit()))
                    elif line.startswith("Pages free:"):
                        pages_free = int(line.split(":")[1].strip().rstrip("."))
                    elif line.startswith("Pages inactive:"):
                        pages_inactive = int(line.split(":")[1].strip().rstrip("."))
                free = (pages_free + pages_inactive) * page / _GB
            except Exception:  # noqa: BLE001
                free = None
            return total, free
        # Linux and everything else with a /proc
        total = free = None
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    total = int(line.split()[1]) * 1024 / _GB
                elif line.startswith("MemAvailable:"):
                    free = int(line.split()[1]) * 1024 / _GB
        return total, free
    except Exception:  # noqa: BLE001
        log.debug("ram measurement failed", exc_info=True)
        return None, None


def _gpu() -> dict[str, Any]:
    exe = shutil.which("nvidia-smi")
    if exe:
        try:
            from agntspace.infra.process_flags import no_window_kwargs

            out = subprocess.run(
                [exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=4, **no_window_kwargs(),
            ).stdout
            line = (out.strip().splitlines() or [""])[0]
            if line:
                parts = [p.strip() for p in line.split(",")]
                name = parts[0]
                vram = int(float(parts[1])) if len(parts) > 1 and parts[1] else None
                return {"detected": True, "name": name, "vram_mb": vram, "via": "nvidia-smi"}
        except Exception:  # noqa: BLE001
            log.debug("nvidia-smi failed", exc_info=True)
    if sys.platform == "darwin":
        try:
            brand = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], timeout=3, text=True).strip()
            if "Apple" in brand:
                return {"detected": True, "name": f"{brand} (unified memory)", "vram_mb": None, "via": "sysctl"}
        except Exception:  # noqa: BLE001
            pass
    return {"detected": False, "name": "", "vram_mb": None, "via": "none"}


def measure_hardware(vault_dir: Path | str | None = None) -> dict[str, Any]:
    """CPU, RAM, disk at the vault, GPU. Never raises."""
    total, free = _ram_gb()
    disk_total = disk_free = None
    where = Path(vault_dir) if vault_dir else Path.cwd()
    try:
        probe = where if where.exists() else where.parent
        usage = shutil.disk_usage(probe)
        disk_total, disk_free = usage.total / _GB, usage.free / _GB
    except Exception:  # noqa: BLE001
        log.debug("disk measurement failed", exc_info=True)
    return {
        "platform": sys.platform,
        "cpu_count": os.cpu_count() or None,
        "ram_total_gb": round(total, 1) if total is not None else None,
        "ram_free_gb": round(free, 1) if free is not None else None,
        "disk_total_gb": round(disk_total, 1) if disk_total is not None else None,
        "disk_free_gb": round(disk_free, 1) if disk_free is not None else None,
        "gpu": _gpu(),
    }


def _usable_address(addr: str) -> bool:
    """An address another device could actually use: not loopback, not IPv6
    link-local (fe80::, meaningless off-link), not APIPA (169.254.)."""
    a = str(addr or "").lower()
    if not a or a.startswith("127.") or a == "::1":
        return False
    return not (a.startswith("fe80:") or a.startswith("169.254."))


def _my_addresses() -> list[str]:
    found: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None):
            addr = str(info[4][0])
            if addr and not addr.startswith("127.") and addr != "::1":
                found.add(addr.split("%")[0])
    except Exception:  # noqa: BLE001
        pass
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("192.0.2.1", 9))  # TEST-NET; nothing is sent
            found.add(probe.getsockname()[0])
        finally:
            probe.close()
    except Exception:  # noqa: BLE001
        pass
    # IPv4 first (what a person types), then any global IPv6.
    usable = [a for a in found if _usable_address(a)]
    return sorted(usable, key=lambda a: (":" in a, a))


def _resolve(name: str) -> list[str]:
    try:
        return sorted({str(i[4][0]).split("%")[0] for i in socket.getaddrinfo(name, None)})
    except Exception:  # noqa: BLE001
        return []


def _measure_names(names: list[str], mine: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for name in names:
        addrs = _resolve(name)
        out.append({"name": name, "addresses": addrs, "is_this_machine": bool(set(addrs) & set(mine)) or (not addrs and False)})
    return out


def _ollama() -> dict[str, Any]:
    try:
        from agntspace.llm.ollama_discovery import (
            OLLAMA_BASE,
            _installed_models,
            is_ollama_reachable,
        )

        reachable = is_ollama_reachable()
        names = [str(m.get("name") or "") for m in (_installed_models() if reachable else [])]
        # Ollama's ":cloud"-tagged models are proxied to ollama.com — they run
        # ELSEWHERE, so they never back "private flows stay on this machine".
        local = [m for m in names if m and not m.endswith(":cloud")]
        cloud = [m for m in names if m and m.endswith(":cloud")]
        return {"reachable": reachable, "base": OLLAMA_BASE, "models": local, "cloud_models": cloud}
    except Exception:  # noqa: BLE001
        log.debug("ollama measurement failed", exc_info=True)
        return {"reachable": False, "base": "", "models": []}


def _llm(app_state: Any, settings: Any) -> dict[str, Any]:
    mode = str(getattr(settings, "mode", "") or "")
    provider = str(getattr(settings, "cloud_provider", "") or "")
    key_attr = f"{provider}_api_key" if provider else ""
    key_present = bool(getattr(settings, key_attr, "")) if key_attr else False
    if not key_present:
        for attr in ("credential_store", "credentials"):
            store = getattr(app_state, attr, None)
            if store is None:
                continue
            try:
                rec = store.get(provider) if provider else None
                key_present = bool(rec)
                if key_present:
                    break
            except Exception:  # noqa: BLE001
                continue
    honor_prefer_local = True
    tiers: list[str] = []
    skills = getattr(app_state, "skills", None)
    if skills is not None:
        try:
            routing = (skills.load_skill_config_file("model-routing", "models.yaml") or {}).get("routing") or {}
            honor_prefer_local = bool(routing.get("honor_prefer_local", True))
        except Exception:  # noqa: BLE001
            pass
        skills_dir = getattr(skills, "skills_dir", None) or getattr(skills, "_skills_dir", None)
        if skills_dir:
            try:
                from agntspace.llm.deployment_mode import read_routing_tiers

                tiers = list(read_routing_tiers(Path(skills_dir)))
            except Exception:  # noqa: BLE001
                tiers = []
    try:
        from agntspace.llm.deployment_mode import deployment_mode_from_settings

        deployment = deployment_mode_from_settings(mode, tiers)
    except Exception:  # noqa: BLE001
        deployment = "pure_local" if mode == "local" else "pure_cloud"
    return {"mode": mode, "deployment_mode": deployment, "cloud_provider": provider, "cloud_key_present": key_present, "honor_prefer_local": honor_prefer_local, "local_tiers": tiers}


async def measure(app_state: Any, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Every block from the live machine / app state; never raises."""
    settings = getattr(app_state, "settings", None)
    # The person's folder (root_dir), not the agntspace/ internals under it.
    vault_dir = getattr(settings, "root_dir", None) or getattr(settings, "vault_dir", None)
    hardware = await asyncio.to_thread(measure_hardware, vault_dir)
    ollama = await asyncio.to_thread(_ollama)
    mine = await asyncio.to_thread(_my_addresses)

    host = str(getattr(settings, "host", "127.0.0.1") or "127.0.0.1")
    port = int(getattr(settings, "port", 8000) or 8000)
    allow = False
    try:
        from agntspace.infra.bind import is_loopback_host, remote_bind_allowed

        allow = bool(remote_bind_allowed())
        beyond = not is_loopback_host(host)
    except Exception:  # noqa: BLE001
        beyond = host not in ("127.0.0.1", "localhost", "::1", "")
    bind = {"host": host, "port": port, "allow_remote_bind": allow, "listening_beyond_loopback": beyond}

    access = getattr(app_state, "access", None)
    names = [str(n) for n in (getattr(settings, "tls_names", None) or [])]
    listener = getattr(app_state, "https_listener", None)
    tls = {
        "enabled": bool(getattr(access, "tls_required", False)) if access is not None else False,
        "https_url": str(getattr(access, "https_url", "") or "") if access is not None else "",
        "names": names,
        "listener_running": bool(getattr(listener, "running", False)) if listener is not None else None,
    }
    name_rows = await asyncio.to_thread(_measure_names, names, mine)

    # VID1-01: can this machine edit video? Located + checked by the one resolver.
    ffmpeg: dict[str, Any] = {"known": False}
    try:
        from agntspace.infra.ffmpeg import resolve as _ffmpeg_resolve

        st = await asyncio.to_thread(_ffmpeg_resolve)
        ffmpeg = {"known": True, "ok": bool(st.get("ok")), "reason": st.get("reason") or "",
                  "version": st.get("version"), "hardware_encoder": st.get("hardware_encoder")}
    except Exception:  # noqa: BLE001
        pass

    keep_awake_obj = getattr(app_state, "keep_awake", None)
    keep_awake: dict[str, Any] = {"enabled": False, "backend": "none", "active": False, "known": False}
    if keep_awake_obj is not None:
        try:
            st = keep_awake_obj.status()
            keep_awake = {"enabled": bool(st.get("enabled")), "backend": str(st.get("backend") or "none"), "active": bool(st.get("active")), "known": True}
        except Exception:  # noqa: BLE001
            pass

    # macOS Local Network privacy (2026-11-21): measured inside this process,
    # which is the context that matters. SSH or Terminal would always pass.
    local_network: dict[str, Any] = {"applies": False}
    try:
        from agntspace.infra import macos_local_network

        local_network = await asyncio.to_thread(macos_local_network.measure, cfg)
    except Exception:  # noqa: BLE001
        log.debug("local network measurement failed", exc_info=True)
        local_network = {"applies": sys.platform == "darwin", "probe": {"state": "unknown", "reason": "error"}}

    devices = {"tokens_live": None, "pairings_pending": None}
    if access is not None:
        try:
            tokens = await access.tokens.list()
            devices["tokens_live"] = sum(1 for t in tokens if not t.get("revoked"))
        except Exception:  # noqa: BLE001
            pass
        pairings = getattr(access, "pairings", None)
        if pairings is not None:
            try:
                devices["pairings_pending"] = len(await pairings.list_active())
            except Exception:  # noqa: BLE001
                pass

    return {
        "hardware": hardware,
        "ollama": ollama,
        "llm": _llm(app_state, settings),
        "bind": bind,
        "tls": tls,
        "names": name_rows,
        "my_addresses": mine,
        "keep_awake": keep_awake,
        "ffmpeg": ffmpeg,
        "local_network": local_network,
        "devices": devices,
        "vault": {"path": str(vault_dir or ""), "exists": bool(vault_dir and Path(vault_dir).exists())},
    }


# ── evaluation (pure) ────────────────────────────────────────────────────

class _Blank(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def _fmt(template: Any, **values: Any) -> str:
    return str(template or "").format_map(_Blank(values))


def _check(cfg: dict[str, Any], check_id: str, outcome: str, status: str, **values: Any) -> dict[str, Any]:
    spec = dict((cfg.get("checks") or {}).get(check_id, {}).get(outcome, {}) or {})
    row: dict[str, Any] = {
        "id": check_id, "outcome": outcome, "status": status,
        "title": _fmt(spec.get("title"), **values), "detail": _fmt(spec.get("detail"), **values),
    }
    remedy = spec.get("remedy")
    if isinstance(remedy, dict) and remedy.get("kind") in ("auto", "link", "manual"):
        row["remedy"] = {"kind": remedy["kind"], "label": _fmt(remedy.get("label"), **values), "action": remedy.get("action", ""), "href": remedy.get("href", "")}
    if spec.get("after"):
        row["after"] = _fmt(spec["after"], **values)
    return row


def _needs_local_model(llm: dict[str, Any]) -> bool:
    return llm.get("deployment_mode") in ("pure_local", "hybrid") or bool(llm.get("honor_prefer_local"))


def evaluate(m: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    """Checks + a verdict in words, from measurements and the YAML only."""
    th = cfg.get("thresholds") or {}
    checks: list[dict[str, Any]] = []
    hw = m.get("hardware") or {}
    bind = m.get("bind") or {}
    tls = m.get("tls") or {}
    llm = m.get("llm") or {}
    ollama = m.get("ollama") or {}
    ka = m.get("keep_awake") or {}
    dev = m.get("devices") or {}
    vault = m.get("vault") or {}
    mine = ", ".join(m.get("my_addresses") or []) or "no address found"

    # network listening
    if bind.get("listening_beyond_loopback"):
        checks.append(_check(cfg, "network_listen", "ok", "ok", host=bind.get("host"), port=bind.get("port")))
    elif bind.get("allow_remote_bind"):
        checks.append(_check(cfg, "network_listen", "pending", "warn", host=bind.get("host"), port=bind.get("port")))
    else:
        checks.append(_check(cfg, "network_listen", "fail", "fail", host=bind.get("host"), port=bind.get("port")))

    # tls
    if tls.get("enabled") and tls.get("https_url"):
        checks.append(_check(cfg, "tls", "ok", "ok", https_url=tls.get("https_url")))
    else:
        checks.append(_check(cfg, "tls", "warn", "warn"))

    # names
    names = m.get("names") or []
    if not names:
        checks.append(_check(cfg, "name", "none", "info", mine=mine))
    for row in names:
        addrs = ", ".join(row.get("addresses") or [])
        if not row.get("addresses"):
            checks.append(_check(cfg, "name", "fail", "fail", name=row.get("name"), addresses=addrs, mine=mine))
        elif row.get("is_this_machine"):
            checks.append(_check(cfg, "name", "ok", "ok", name=row.get("name"), addresses=addrs, mine=mine))
        else:
            checks.append(_check(cfg, "name", "warn", "warn", name=row.get("name"), addresses=addrs, mine=mine))

    # keep awake
    if ka.get("enabled") and ka.get("backend") not in ("none", "", None):
        checks.append(_check(cfg, "keep_awake", "ok", "ok", backend=ka.get("backend")))
    else:
        state = "off" if not ka.get("enabled") else f"on but has no backend on this platform ({ka.get('backend')})"
        if not ka.get("known"):
            state = "not initialised in this process"
        checks.append(_check(cfg, "keep_awake", "warn", "warn", state=state))

    # video editing (VID1-01)
    fm = m.get("ffmpeg") or {}
    if fm.get("known"):
        if fm.get("ok"):
            checks.append(_check(cfg, "ffmpeg", "ok", "ok", version=fm.get("version"),
                                 hardware=fm.get("hardware_encoder") or "none"))
        else:
            checks.append(_check(cfg, "ffmpeg", "warn", "warn", reason=fm.get("reason")))

    # macOS Local Network access (2026-11-21). No row where it does not apply.
    ln = m.get("local_network") or {}
    if ln.get("applies"):
        sig = ln.get("signature") or {}
        state = (ln.get("probe") or {}).get("state")
        vals = {
            "name": sig.get("name") or sig.get("identifier") or Path(str(sig.get("path") or "")).name or "AgntSpace",
            "python": sig.get("path") or "",
            "host": (ln.get("target") or {}).get("host") or "",
        }
        if state == "allowed":
            checks.append(_check(cfg, "local_network", "ok", "ok", **vals))
        elif state == "refused" and sig.get("state") == "unsigned":
            checks.append(_check(cfg, "local_network", "refused_unsigned", "warn", **vals))
        elif state == "refused":
            checks.append(_check(cfg, "local_network", "refused", "warn", **vals))
        else:
            reasons = dict((cfg.get("local_network") or {}).get("reasons") or {})
            code = str((ln.get("probe") or {}).get("reason") or "")
            checks.append(_check(cfg, "local_network", "unknown", "info", reason=reasons.get(code) or reasons.get("default") or "", **vals))

    # ram
    total = hw.get("ram_total_gb")
    min_ram = th.get("min_ram_gb")
    local_min = th.get("local_model_min_ram_gb")
    if total is not None:
        vals = {"total_gb": total, "free_gb": hw.get("ram_free_gb") if hw.get("ram_free_gb") is not None else "?", "min_gb": min_ram, "local_min_gb": local_min}
        if min_ram is not None and total < min_ram:
            checks.append(_check(cfg, "ram", "fail", "fail", **vals))
        elif _needs_local_model(llm) and local_min is not None and total < local_min:
            checks.append(_check(cfg, "ram", "warn", "warn", **vals))
        else:
            checks.append(_check(cfg, "ram", "ok", "ok", **vals))

    # disk
    free = hw.get("disk_free_gb")
    min_disk = th.get("min_free_disk_gb")
    if free is not None:
        vals = {"free_gb": free, "min_gb": min_disk, "path": vault.get("path") or ""}
        if min_disk is not None and free < min_disk:
            checks.append(_check(cfg, "disk", "fail", "fail", **vals))
        else:
            checks.append(_check(cfg, "disk", "ok", "ok", **vals))

    # local model (N4)
    provider = llm.get("cloud_provider") or "the cloud provider"
    models = ollama.get("models") or []
    llm_sentence = ""
    vcfg = (cfg.get("verdict") or {}).get("llm") or {}
    if _needs_local_model(llm):
        if ollama.get("reachable") and models:
            shown = ", ".join(models[:3]) + (f" (+{len(models) - 3})" if len(models) > 3 else "")
            checks.append(_check(cfg, "local_model", "ok", "ok", models=shown))
            llm_sentence = _fmt(vcfg.get("local_ok"), models=shown)
        elif llm.get("cloud_key_present"):
            checks.append(_check(cfg, "local_model", "warn", "warn", provider=provider))
            llm_sentence = _fmt(vcfg.get("local_missing"), provider=provider)
        else:
            checks.append(_check(cfg, "local_model", "fail", "fail", provider=provider))
            llm_sentence = _fmt(vcfg.get("local_missing_no_cloud"), provider=provider)
    else:
        checks.append(_check(cfg, "local_model", "cloud", "info", provider=provider))
        llm_sentence = _fmt(vcfg.get("pure_cloud"), provider=provider)

    # gpu
    gpu = hw.get("gpu") or {}
    if gpu.get("detected"):
        vram = f"{gpu.get('vram_mb')} MB of memory" if gpu.get("vram_mb") else "memory shared with the CPU"
        checks.append(_check(cfg, "gpu", "ok", "ok", name=gpu.get("name"), vram=vram))
    else:
        checks.append(_check(cfg, "gpu", "info", "info"))

    # devices + vault
    checks.append(_check(cfg, "devices", "info", "info", tokens=dev.get("tokens_live") if dev.get("tokens_live") is not None else "?", pending=dev.get("pairings_pending") if dev.get("pairings_pending") is not None else "?"))
    checks.append(_check(cfg, "vault", "info", "info", path=vault.get("path") or ""))

    fails = [c for c in checks if c["status"] == "fail"]
    warns = [c for c in checks if c["status"] == "warn"]
    vcfg_all = cfg.get("verdict") or {}
    if fails:
        summary = _fmt(vcfg_all.get("not_ready"), fails="; ".join(c["title"].rstrip(".") for c in fails))
    else:
        summary = _fmt(vcfg_all.get("ready"))
    if warns:
        summary = f"{summary} {_fmt(vcfg_all.get('caveats'), warns='; '.join(c['title'].rstrip('.') for c in warns))}".strip()
    return {
        "measured_at": datetime.now(UTC).isoformat(),
        "checks": checks,
        "counts": {"fail": len(fails), "warn": len(warns), "ok": sum(1 for c in checks if c["status"] == "ok"), "info": sum(1 for c in checks if c["status"] == "info")},
        "verdict": {"ready": not fails, "summary": summary, "llm": llm_sentence},
        "measurements": m,
    }


async def build_node_preflight(app_state: Any) -> dict[str, Any]:
    raw: dict = {}
    skills = getattr(app_state, "skills", None)
    if skills is not None:
        try:
            raw = skills.load_skill_config_file("node-preflight", "preflight.yaml") or {}
        except Exception:  # noqa: BLE001
            log.debug("node-preflight config unavailable; shipped defaults", exc_info=True)
    cfg = load_preflight_config(raw)
    result = evaluate(await measure(app_state, cfg), cfg)
    # Remote-node N2 half 2: the move state (parked, where to, the job) rides
    # on the same aggregation the route, the tool and the CLI read — the
    # agent must see a parked AgntSpace, never invent one.
    settings = getattr(app_state, "settings", None)
    move = getattr(app_state, "vault_move", None)
    result["move"] = {
        "parked": bool(getattr(settings, "parked", False)),
        "moved_to": str(getattr(settings, "moved_to", "") or ""),
        "moved_at": str(getattr(settings, "moved_at", "") or ""),
        "job": move.status() if move is not None else {"state": "unavailable"},
        # The NODE's side: a vault staged by a move, applied at the next start.
        "pending_import": str(getattr(settings, "pending_import", "") or ""),
    }
    return result


# ── the one write ────────────────────────────────────────────────────────

def enable_network_listening(config_path: Path) -> dict[str, Any]:
    """Make the next start listen on every interface: ``[server] host =
    0.0.0.0`` + ``allow_remote_bind = true`` through the ONE writer the CLI's
    ``init --allow-remote-bind`` uses. Takes effect at the next start — the
    running process keeps its bind."""
    from agntspace.setup.init import write_remote_bind_opt_in

    write_remote_bind_opt_in(Path(config_path), host="0.0.0.0")
    return {"host": "0.0.0.0", "allow_remote_bind": True, "restart_required": True}
