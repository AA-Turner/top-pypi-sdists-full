"""The overlay template library (VID1-03 spec 3.2).

A template is a folder holding ``template.yaml`` (kind, when to use it, its
parameters and their limits, durations, track) and ``template.html`` (a body
fragment with ``{{name}}`` slots). Shipped templates live in
``_meta/video-templates/templates/``; a person's own templates live in the
vault at ``agntspace/system/video-templates/`` and pass the same lint
(``composition.lint``). A vault template with a shipped id is refused, never
allowed to shadow the shipped one.

Parameter validation is schema enforcement against the YAML-declared types
(Rule 12): what a template accepts is data, the checking is code.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["TemplateParamError", "TemplateSpec", "load_templates", "validate_params", "catalogue"]

# arch:deterministic — the closed vocabulary of parameter types the engine can check and render.
PARAM_TYPES = ("text", "number", "list", "choice", "region", "asset")
KINDS = ("overlay", "annotation")


class TemplateParamError(ValueError):
    """Parameters that do not fit their template; ``detail`` says which and why."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


@dataclass
class TemplateSpec:
    id: str
    kind: str
    title: str
    use_when: str
    params: dict[str, dict[str, Any]]
    default_ms: int
    min_ms: int
    max_ms: int
    track: int
    html: str
    origin: str = "shipped"
    path: Path | None = None
    tokens: list[str] = field(default_factory=list)

    def public(self) -> dict[str, Any]:
        """What the catalogue route, the agent tool and the inspector read."""
        return {"id": self.id, "kind": self.kind, "title": self.title, "use_when": self.use_when,
                "params": self.params, "duration": {"default_ms": self.default_ms, "min_ms": self.min_ms,
                                                    "max_ms": self.max_ms},
                "track": self.track, "origin": self.origin}


def _shipped_dir() -> Path | None:
    try:
        from agntspace.setup.init import _find_defaults_dir

        d = _find_defaults_dir() / "skills" / "_meta" / "video-templates" / "templates"
        return d if d.is_dir() else None
    except Exception:  # noqa: BLE001
        log.debug("shipped video templates unavailable", exc_info=True)
        return None


def _read(folder: Path, origin: str) -> TemplateSpec | None:
    import yaml

    meta_path, html_path = folder / "template.yaml", folder / "template.html"
    if not meta_path.is_file() or not html_path.is_file():
        return None
    try:
        meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
        html = html_path.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        log.warning("video template %s unreadable: %s", folder.name, exc)
        return None
    if not isinstance(meta, dict) or meta.get("kind") not in KINDS:
        log.warning("video template %s has no valid kind", folder.name)
        return None
    params = meta.get("params") or {}
    if not isinstance(params, dict) or any(not isinstance(p, dict) or p.get("type") not in PARAM_TYPES
                                           for p in params.values()):
        log.warning("video template %s has an invalid parameter", folder.name)
        return None
    dur = meta.get("duration") or {}
    default_ms = int(dur.get("default_ms") or 4000)
    return TemplateSpec(
        id=str(meta.get("id") or folder.name), kind=str(meta["kind"]), title=str(meta.get("title") or folder.name),
        use_when=str(meta.get("use_when") or ""), params={str(k): dict(v) for k, v in params.items()},
        default_ms=default_ms, min_ms=int(dur.get("min_ms") or min(default_ms, 1500)),
        max_ms=int(dur.get("max_ms") or max(default_ms, 8000)), track=int(meta.get("track") or 1),
        html=html, origin=origin, path=folder, tokens=[str(t) for t in meta.get("tokens") or []],
    )


def load_templates(vault_root: Path | None = None) -> dict[str, TemplateSpec]:
    """Every template: shipped first, then the person's own (a vault id
    that names a shipped template is ignored with a warning)."""
    out: dict[str, TemplateSpec] = {}
    shipped = _shipped_dir()
    if shipped is not None:
        for folder in sorted(p for p in shipped.iterdir() if p.is_dir()):
            spec = _read(folder, "shipped")
            if spec is not None:
                out[spec.id] = spec
    if vault_root is not None:
        user = Path(vault_root) / "agntspace" / "system" / "video-templates"
        if user.is_dir():
            for folder in sorted(p for p in user.iterdir() if p.is_dir()):
                spec = _read(folder, "user")
                if spec is None:
                    continue
                if spec.id in out:
                    log.warning("vault video template %s names a shipped template; ignored", spec.id)
                    continue
                out[spec.id] = spec
    return out


def catalogue(templates: dict[str, TemplateSpec]) -> list[dict[str, Any]]:
    return [t.public() for t in sorted(templates.values(), key=lambda t: (t.kind, t.id))]


def _text(name: str, rule: dict[str, Any], value: Any) -> str:
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise TemplateParamError(f"'{name}' must be text.")
    text = " ".join(str(value).split())
    limit = rule.get("max_chars")
    if limit and len(text) > int(limit):
        raise TemplateParamError(f"'{name}' is {len(text)} characters; this template allows {int(limit)}.")
    words = rule.get("max_words")
    if words and len(text.split()) > int(words):
        raise TemplateParamError(f"'{name}' has {len(text.split())} words; this template allows {int(words)}.")
    return text


def _one(name: str, rule: dict[str, Any], value: Any) -> Any:
    kind = rule["type"]
    if kind == "text":
        return _text(name, rule, value)
    if kind == "number":
        if isinstance(value, bool):
            raise TemplateParamError(f"'{name}' must be a number.")
        try:
            num = float(value)
        except (TypeError, ValueError):
            raise TemplateParamError(f"'{name}' must be a number.") from None
        if not math.isfinite(num):
            raise TemplateParamError(f"'{name}' must be a finite number.")
        lo, hi = rule.get("min"), rule.get("max")
        if lo is not None and num < float(lo) or hi is not None and num > float(hi):
            raise TemplateParamError(f"'{name}' must be between {lo} and {hi}.")
        return int(num) if rule.get("integer") else num
    if kind == "choice":
        options = [str(o) for o in rule.get("options") or []]
        if str(value) not in options:
            raise TemplateParamError(f"'{name}' must be one of {', '.join(options)}.")
        return str(value)
    if kind == "list":
        if not isinstance(value, list):
            raise TemplateParamError(f"'{name}' must be a list.")
        lo, hi = int(rule.get("min_items") or 1), int(rule.get("max_items") or 6)
        if not lo <= len(value) <= hi:
            raise TemplateParamError(f"'{name}' needs {lo} to {hi} items; got {len(value)}.")
        item_rule = {"type": "text", "max_chars": rule.get("item_max_chars"), "max_words": rule.get("item_max_words")}
        return [_text(f"{name}[{i}]", item_rule, v) for i, v in enumerate(value)]
    if kind == "asset":
        # VID1-17: an asset id; the composition gets the picture as a data URI.
        if not isinstance(value, str) or not value.startswith("va_") or not value[3:].isalnum():
            raise TemplateParamError(f"'{name}' must name an image asset (an id like va_1a2b3c4d5e).")
        return value
    if kind == "region":
        if not isinstance(value, dict):
            raise TemplateParamError(f"'{name}' must be a region with x, y, w and h.")
        out: dict[str, float] = {}
        for k in ("x", "y", "w", "h"):
            try:
                out[k] = float(value.get(k))
            except (TypeError, ValueError):
                raise TemplateParamError(f"'{name}.{k}' must be a number between 0 and 1.") from None
            if not 0.0 <= out[k] <= 1.0:
                raise TemplateParamError(f"'{name}.{k}' must be between 0 and 1.")
        if out["w"] <= 0 or out["h"] <= 0 or out["x"] + out["w"] > 1.0001 or out["y"] + out["h"] > 1.0001:
            raise TemplateParamError(f"'{name}' must lie inside the frame.")
        return out
    raise TemplateParamError(f"'{name}' has an unknown type.")


def validate_params(spec: TemplateSpec, params: Any) -> dict[str, Any]:
    """The cleaned parameters, or :class:`TemplateParamError`. Unknown keys
    are refused, so a typo is reported instead of silently ignored."""
    if params is None:
        params = {}
    if not isinstance(params, dict):
        raise TemplateParamError("params must be an object.")
    unknown = sorted(set(params) - set(spec.params))
    if unknown:
        raise TemplateParamError(f"{spec.id} has no parameter {', '.join(map(repr, unknown))}; "
                                 f"it takes {', '.join(spec.params) or 'none'}.")
    out: dict[str, Any] = {}
    for name, rule in spec.params.items():
        value = params.get(name)
        empty = value is None or (isinstance(value, str) and not value.strip()) or value == []
        if empty:
            if rule.get("required"):
                raise TemplateParamError(f"{spec.id} needs '{name}'.")
            if "default" in rule:
                out[name] = rule["default"]
            continue
        out[name] = _one(name, rule, value)
    return out
