"Render documentation and JSON for configuration flags."

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import fields


def render_doc() -> str:
    "Render configuration flags as a plain-text table."
    from tkv.config import _REGISTRY

    lines = ["TKV_* environment flags (source: tkv.config)", ""]
    for spec in _REGISTRY.values():
        choices = f"  choices={list(spec.choices)}" if spec.choices else ""
        lines.append(
            f"{spec.env}  [{spec.type}]  ({spec.stability})  default={spec.default!r}{choices}"
        )
        lines.append(f"    {spec.doc}")
        lines.append("")
    return "\n".join(lines)


def render_json(environ: Mapping[str, str] | None = None) -> str:
    "Render flag metadata and current environment values as JSON."
    from tkv.config import _REGISTRY

    source = os.environ if environ is None else environ
    flags = []
    for name, spec in _REGISTRY.items():
        flags.append(
            {
                "name": name,
                "env": spec.env,
                "type": spec.type,
                "stability": spec.stability,
                "default": spec.default,
                "choices": list(spec.choices) if spec.choices else None,
                "doc": spec.doc,
                "set": source.get(spec.env),
            }
        )
    return json.dumps({"flags": flags}, indent=2, sort_keys=False)


def _field_default_mismatches() -> list[str]:
    "Return fields whose dataclass defaults differ from registry defaults."
    from tkv.config import _REGISTRY, TkvFlags

    out = []
    field_defaults = {f.name: f.default for f in fields(TkvFlags)}
    for name, spec in _REGISTRY.items():
        if field_defaults.get(name) != spec.default:
            out.append(f"{name}: dataclass={field_defaults.get(name)!r} spec={spec.default!r}")
    return out
