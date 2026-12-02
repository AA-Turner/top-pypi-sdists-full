"""One sentence for a market-provider failure. The raw error stays in the log.

Which phrases count as a plan refusal, and what the card says, live in
``defaults/skills/investing/market-data/config/explain.yaml``. A missing
file is an error, not a reason to invent a sentence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from agntspace.infra.pii_redaction import redact

_CONFIG_FILE = "explain.yaml"
_URL = re.compile(r"https?://\S+")


@dataclass(frozen=True)
class _Copy:
    plan_needles: tuple[str, ...]
    reason_codes: frozenset[str]
    empty_series_code: str
    empty_series_needles: tuple[str, ...]
    plan_sentence: str
    empty_series_sentence: str
    undated_sentence: str


def explain_market_failure(error: object) -> str:
    """What to show a person. Secrets and vendor URLs are already gone."""
    text = redact(str(error or "")).replace("\n", " ").strip()
    if not text:
        return ""
    copy = _copy()
    if text.startswith("providers_declined:"):
        body = text.split(":", 1)[1].strip()
        parts = [_one(part.strip(), copy) for part in body.split(";") if part.strip()]
        return "; ".join(part for part in parts if part)
    return _one(text, copy)


def _one(part: str, copy: _Copy) -> str:
    name, sep, rest = part.partition(": ")
    low = part.lower()
    who = ""
    if (
        sep
        and " " not in name
        and name.lower() not in copy.reason_codes
        and not name.lower().startswith("http")
    ):
        who = name.strip()
    if any(needle in low for needle in copy.plan_needles):
        sentence = copy.plan_sentence
    elif copy.empty_series_code in low and any(
        needle in low for needle in copy.empty_series_needles
    ):
        sentence = copy.empty_series_sentence
    elif copy.empty_series_code in low:
        sentence = copy.undated_sentence
    else:
        sentence = _URL.sub("", rest if sep else part)
        sentence = re.sub(r"\s{2,}", " ", sentence).strip(" :;-")
    if who:
        return f"{who}: {sentence}"
    return sentence


def _shipped_path() -> Path:
    repo = (
        Path(__file__).resolve().parents[5]
        / "defaults"
        / "skills"
        / "investing"
        / "market-data"
        / "config"
        / _CONFIG_FILE
    )
    if repo.is_file():
        return repo
    import importlib.resources

    ref = (
        importlib.resources.files("agntspace")
        / "defaults"
        / "skills"
        / "investing"
        / "market-data"
        / "config"
        / _CONFIG_FILE
    )
    pkg = Path(str(ref))
    if pkg.is_file():
        return pkg
    raise FileNotFoundError(
        "market-data explain.yaml is not in the shipped defaults"
    )


def _vault_path() -> Path | None:
    """The vault copy wins when the sync has landed it. A missing file is not an error."""
    try:
        from agntspace.infra.config import get_settings

        path = (
            get_settings().skills_dir
            / "investing"
            / "market-data"
            / "config"
            / _CONFIG_FILE
        )
    except (OSError, ValueError):
        return None
    return path if path.is_file() else None


def _strings(raw: dict, key: str) -> tuple[str, ...]:
    value = raw.get(key)
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError(f"explain.yaml {key} must be a non-empty list of strings")
    return tuple(item.strip().lower() for item in value)


def _sentence(raw: dict, key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"explain.yaml {key} must be a sentence")
    return value.strip()


@lru_cache(maxsize=1)
def _copy() -> _Copy:
    path = _vault_path() or _shipped_path()
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError(f"explain.yaml at {path} is not a mapping")
    code = loaded.get("empty_series_code")
    if not isinstance(code, str) or not code.strip():
        raise ValueError("explain.yaml empty_series_code must be a reason code")
    return _Copy(
        plan_needles=_strings(loaded, "plan_needles"),
        reason_codes=frozenset(_strings(loaded, "reason_codes")),
        empty_series_code=code.strip().lower(),
        empty_series_needles=_strings(loaded, "empty_series_needles"),
        plan_sentence=_sentence(loaded, "plan_sentence"),
        empty_series_sentence=_sentence(loaded, "empty_series_sentence"),
        undated_sentence=_sentence(loaded, "undated_sentence"),
    )
