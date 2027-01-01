# @scry.entry
# id: code.dashboard-custom-palettes~4945322f
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:theming", "theming",
#        "topic:custom-palette", "custom-palette", "topic:validation", "validation",
#        "topic:react-migration", "react-migration", "scope:reflect-mcp"]
# summary: >
#   Server validation for the theme.custom_palettes settings entry (React
#   migration unit TH5, design 7.7). A user's custom palettes are a list
#   of {name, base, mode, variables}: base is a preset palette id in the
#   bundle manifest, mode is always the base's mode (the server writes
#   it), variables is a sparse map from a colour token named in the
#   manifest's color_tokens to a hex colour (#rgb, #rrggbb, #rrggbbaa) and
#   nothing else, because the gate writes the values into a style
#   attribute at first paint. A name may not be a preset id and names are
#   unique. validate() raises PaletteError with a message naming the bad
#   field; find() looks up a saved palette by name; inline_values()
#   re-checks values before the gate writes them. Also: custom palette
#   validation, hex colour check, theme.custom_palettes, css injection
#   guard, style attribute values, palette name, base palette, pin.
# rationale: >
#   The gate copies custom values into the served document, so anything
#   that is not a plain hex colour on a known token must be refused before
#   it is saved and skipped again before it is written.
# applies: >
#   saving a custom palette, changing the custom palette shape, writing
#   custom palette values into the SPA document, debugging a refused import
# seeded_questions:
#   - "How does the server validate a custom palette?"
#   - "theme.custom_palettes hex validation"
#   - "Can a custom palette name be a preset id?"
# @scry.entry.end
# @scry.bind th5 design.reflect-dashboard-react-migration~5ce94ef1 section 7.7
"""Validation of the theme.custom_palettes settings entry (design 7.7)."""
from __future__ import annotations

import re
from typing import Any

HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
MAX_PALETTES = 20
MAX_NAME = 60
DEFAULT_NAME = "Custom palette"


class PaletteError(ValueError):
    """A custom palette the server will not save; the message names the fault."""


def is_hex(v: Any) -> bool:
    return isinstance(v, str) and HEX_RE.fullmatch(v) is not None


def _palettes(themes: dict) -> dict[str, dict]:
    return {e["id"]: e for e in themes.get("palettes", ())
            if isinstance(e, dict) and isinstance(e.get("id"), str)}


def _tokens(themes: dict) -> set[str]:
    return {t for t in themes.get("color_tokens", ()) if isinstance(t, str)}


def _name(raw: Any, i: int) -> str:
    if not isinstance(raw, str):
        raise PaletteError(f"Palette {i + 1}: the name must be text.")
    name = " ".join(raw.split())
    if not name:
        raise PaletteError(f"Palette {i + 1}: the name is empty.")
    if len(name) > MAX_NAME:
        raise PaletteError(f"Palette {i + 1}: the name is longer than {MAX_NAME} characters.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        raise PaletteError(f"Palette {i + 1}: the name has a control character.")
    return name


def validate(value: Any, themes: dict) -> list[dict]:
    """The normalised list to save, or PaletteError.

    Hex values are lower-cased; mode is set from the base palette.
    """
    if not isinstance(value, list):
        raise PaletteError("Custom palettes must be a list.")
    if len(value) > MAX_PALETTES:
        raise PaletteError(f"At most {MAX_PALETTES} custom palettes.")
    presets, tokens = _palettes(themes), _tokens(themes)
    out: list[dict] = []
    seen: set[str] = set()
    for i, p in enumerate(value):
        if not isinstance(p, dict):
            raise PaletteError(f"Palette {i + 1} is not an object.")
        name = _name(p.get("name"), i)
        if name in presets:
            raise PaletteError(f"{name!r} is the id of a preset palette; pick another name.")
        if name.casefold() in seen:
            raise PaletteError(f"Two custom palettes are named {name!r}.")
        seen.add(name.casefold())
        base = p.get("base")
        if base not in presets:
            raise PaletteError(f"{name!r}: {base!r} is not a palette in this build.")
        variables = p.get("variables") or {}
        if not isinstance(variables, dict):
            raise PaletteError(f"{name!r}: variables must be a map of colour to value.")
        clean: dict[str, str] = {}
        for k, v in variables.items():
            if k not in tokens:
                raise PaletteError(f"{name!r}: {k!r} is not a colour token.")
            if not is_hex(v):
                raise PaletteError(f"{name!r}: {k} {v!r} is not a hex colour (#rgb, #rrggbb or #rrggbbaa).")
            clean[k] = v.lower()
        mode = presets[base].get("mode")
        out.append({"name": name, "base": base,
                    "mode": mode if mode in ("light", "dark") else "light",
                    "variables": clean})
    return out


def saved_list(saved: dict) -> list[dict]:
    """The user's saved palettes, skipping anything malformed."""
    raw = saved.get("theme.custom_palettes")
    if not isinstance(raw, list):
        return []
    return [p for p in raw if isinstance(p, dict) and isinstance(p.get("name"), str)]


def find(saved: dict, name: Any) -> dict | None:
    if not isinstance(name, str):
        return None
    return next((p for p in saved_list(saved) if p["name"] == name), None)


def inline_values(palette: dict, themes: dict) -> tuple[tuple[str, str], ...]:
    """(token, hex) pairs safe to write into a style attribute; others are dropped."""
    tokens = _tokens(themes)
    variables = palette.get("variables")
    if not isinstance(variables, dict):
        return ()
    return tuple((k, v.lower()) for k, v in variables.items() if k in tokens and is_hex(v))
