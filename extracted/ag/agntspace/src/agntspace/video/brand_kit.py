"""The brand kit (VID1-03 spec 4): the person's look, read by every overlay.

The shipped ``_meta/brand-kit/config/brand.yaml`` holds the defaults; the
person's choices are a NON-SHIPPED overlay in the vault
(``agntspace/system/brand/brand.yaml``) with one writer, :func:`save`, so a
release never overwrites them (the ``user-data-shipped-as-default`` class).

Values are checked for SYNTAX here (a colour is a colour, an easing is a
cubic-bezier, durations are inside the YAML ``limits``); what looks good is
the person's call.
"""

from __future__ import annotations

import copy
import logging
import re
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["EDITABLE", "BrandKitError", "OVERLAY_LOGICAL", "load", "save", "css_variables", "font_families"]

OVERLAY_LOGICAL = "system/brand/brand.yaml"

# arch:deterministic — CSS value syntax (what a browser accepts), not a design rule.
_COLOR = re.compile(r"^(#[0-9a-fA-F]{3,8}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*(,\s*(0|1|0?\.\d+)\s*)?\))$")
# arch:deterministic — CSS easing syntax.
_EASE = re.compile(r"^(linear|ease|ease-in|ease-out|ease-in-out|cubic-bezier\(\s*-?[\d.]+\s*,\s*-?[\d.]+\s*,\s*-?[\d.]+\s*,\s*-?[\d.]+\s*\))$")
# arch:deterministic — a CSS font stack: names, quotes, commas, spaces and hyphens only.
_FONT = re.compile(r"^[\w\s\"',.-]+$", re.UNICODE)

_COLOR_KEYS = ("accent", "text", "panel", "muted", "contrast_text")  # arch:deterministic — the kit's colour slots, each a CSS variable the templates read
# arch:deterministic — the sections a person sets (the route's and the panel's schema).
EDITABLE = ("colors", "fonts", "motion", "safe_area", "captions", "tone")


class BrandKitError(ValueError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


def _shipped() -> dict[str, Any]:
    from agntspace.video.edit_config import _shipped as shipped_yaml

    return shipped_yaml("brand-kit", "brand.yaml")


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in (over or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        elif value is not None:
            out[key] = value
    return out


def _overlay_path(vault_root: Path | None) -> Path | None:
    if vault_root is None:
        return None
    return Path(vault_root) / "agntspace" / OVERLAY_LOGICAL


def _read_overlay(vault_root: Path | None) -> dict[str, Any]:
    path = _overlay_path(vault_root)
    if path is None or not path.is_file():
        return {}
    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError) as exc:
        log.warning("brand kit overlay unreadable (%s); using the defaults", exc)
        return {}


def _range(limits: dict[str, Any], key: str, value: Any, label: str) -> int:
    if isinstance(value, bool):
        raise BrandKitError(f"{label} must be a whole number of milliseconds or pixels.")
    try:
        num = int(value)
    except (TypeError, ValueError):
        raise BrandKitError(f"{label} must be a whole number.") from None
    lo, hi = (limits.get(key) or [None, None])[:2]
    if lo is not None and num < int(lo) or hi is not None and num > int(hi):
        raise BrandKitError(f"{label} must be between {lo} and {hi}.")
    return num


def check(kit: dict[str, Any]) -> dict[str, Any]:
    """``kit`` when every value is well-formed; :class:`BrandKitError` naming
    the first that is not."""
    limits = kit.get("limits") or {}
    colors = kit.get("colors") or {}
    for key in _COLOR_KEYS:
        if not _COLOR.match(str(colors.get(key, "")).strip()):
            raise BrandKitError(f"Colour '{key}' must be like #f97316 or rgba(17, 24, 39, 0.9).")
    fonts = kit.get("fonts") or {}
    cap = int(limits.get("font_stack_max_chars") or 200)
    for key in ("display", "body"):
        value = str(fonts.get(key, "")).strip()
        if not value or len(value) > cap or not _FONT.match(value):
            raise BrandKitError(f"Font '{key}' must be a list of installed font names, like \"Segoe UI\", Arial, sans-serif.")
    motion = kit.get("motion") or {}
    for key in ("ease_in", "ease_out"):
        if not _EASE.match(str(motion.get(key, "")).strip()):
            raise BrandKitError(f"Motion '{key}' must be an easing such as cubic-bezier(0.2, 0, 0, 1).")
    for key in ("enter_ms", "exit_ms", "stagger_ms", "count_ms"):
        motion[key] = _range(limits, key, motion.get(key), f"Motion '{key}'")
    safe = kit.get("safe_area") or {}
    safe["x_px"] = _range(limits, "safe_x_px", safe.get("x_px"), "The side safe margin")
    safe["y_px"] = _range(limits, "safe_y_px", safe.get("y_px"), "The top and bottom safe margin")
    tone = kit.get("tone", "")
    if not isinstance(tone, str) or len(tone) > int(limits.get("tone_max_chars") or 300):
        raise BrandKitError(f"The tone must be a short description, at most {int(limits.get('tone_max_chars') or 300)} characters.")
    kit["tone"] = " ".join(tone.split())
    return kit


def load(vault_root: Path | None = None) -> dict[str, Any]:
    """The effective kit: the person's overlay over the shipped defaults. A
    broken overlay value falls back to the shipped kit as a whole (logged),
    so a hand-edited file can never stop every render."""
    shipped = _shipped()
    merged = _merge(shipped, _read_overlay(vault_root))
    try:
        return check(merged)
    except BrandKitError as exc:
        log.warning("brand kit overlay rejected (%s); using the defaults", exc.detail)
        return check(copy.deepcopy(shipped))


def editable(kit: dict[str, Any]) -> dict[str, Any]:
    """The keys a person sets (the route's and the panel's view)."""
    return {k: kit.get(k) for k in EDITABLE}


async def save(vault_root: Path, changes: dict[str, Any], *, writer: Any = None) -> dict[str, Any]:
    """Merge ``changes`` into the person's overlay, check the result, write
    it, and return the effective kit. Only editable keys are accepted."""
    import yaml

    if not isinstance(changes, dict):
        raise BrandKitError("Send the brand kit as an object.")
    unknown = sorted(set(changes) - set(EDITABLE))
    if unknown:
        raise BrandKitError(f"Unknown brand kit section {', '.join(unknown)}.")
    overlay = _merge(_read_overlay(vault_root), changes)
    check(_merge(_shipped(), overlay))
    text = "# The person's brand kit (VID1-03). Written by the Look panel and the CLI.\n" + \
        yaml.safe_dump(overlay, sort_keys=True, allow_unicode=True)
    if writer is not None:
        await writer.awrite(OVERLAY_LOGICAL, text, contract_action="edit_video")
    else:
        path = _overlay_path(vault_root)
        assert path is not None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return load(vault_root)


def font_families(kit: dict[str, Any]) -> set[str]:
    """Every family name in the kit's stacks, lower-cased and unquoted."""
    out: set[str] = set()
    for stack in (kit.get("fonts") or {}).values():
        for name in str(stack).split(","):
            name = name.strip().strip("'\"").strip().lower()
            if name:
                out.add(name)
    return out


def css_variables(kit: dict[str, Any]) -> dict[str, str]:
    c, f, m, s = kit["colors"], kit["fonts"], kit["motion"], kit["safe_area"]
    return {
        "--accent": c["accent"], "--text": c["text"], "--panel": c["panel"], "--muted": c["muted"],
        "--contrast-text": c["contrast_text"], "--font-display": f["display"], "--font-body": f["body"],
        "--ease-in": m["ease_in"], "--ease-out": m["ease_out"], "--enter": f"{m['enter_ms']}ms",
        "--exit": f"{m['exit_ms']}ms", "--stagger": f"{m['stagger_ms']}ms", "--count-ms": str(m["count_ms"]),
        "--safe-x": f"{s['x_px']}px", "--safe-y": f"{s['y_px']}px",
    }
