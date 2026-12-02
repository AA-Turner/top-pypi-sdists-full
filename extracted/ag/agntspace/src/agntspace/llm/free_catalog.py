"""Free local model catalog — which Ollama tags the platform offers.

The list itself lives in ``models.yaml`` under ``ollama.free_models``.
This module only parses that list and decides which installed tag Auto
may use. A paid cloud model is never chosen here.
"""

from __future__ import annotations

from typing import Any

from agntspace.llm.ollama_discovery import _EXCLUDED_PATTERNS

# Used only when the YAML catalog has no chat row (a test router, or a
# broken file). The shipped list always names a chat model.
_FALLBACK_PULL = "ollama pull gpt-oss:20b"  # arch:deterministic — last-resort pull when the YAML catalog has no chat row


def bare_ollama_tag(name: str) -> str:
    """``ollama/gemma3:27b`` and ``gemma3:27b`` → ``gemma3:27b``."""
    text = (name or "").strip()
    if text.startswith("ollama/"):
        return text[len("ollama/"):]
    return text


def is_paid_ollama_proxy(name: str) -> bool:
    """Ollama ``:cloud`` tags are proxied to ollama.com and can bill."""
    return bare_ollama_tag(name).endswith(":cloud")


def is_embedding_model(name: str) -> bool:
    """Embedding / clip tags are not chat models. Same substrings as discovery."""
    low = bare_ollama_tag(name).lower()
    return any(part in low for part in _EXCLUDED_PATTERNS)


def parse_free_models(raw: Any) -> list[dict[str, Any]]:
    """Normalise the YAML list. Drops rows without a tag and ``:cloud`` tags."""
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in raw:
        if not isinstance(row, dict):
            continue
        tag = bare_ollama_tag(str(row.get("tag") or ""))
        if not tag or tag in seen or is_paid_ollama_proxy(tag):
            continue
        role = str(row.get("role") or "chat").strip().lower()
        if role not in ("chat", "vision"):
            role = "chat"
        try:
            rank = int(row.get("auto_rank", 1000))
        except (TypeError, ValueError):
            rank = 1000
        seen.add(tag)
        out.append({"tag": tag, "role": role, "auto_rank": rank})
    return out


def pick_free_chat_model(
    installed: set[str] | list[str],
    catalog: list[dict[str, Any]],
    local_capable: str = "",
) -> str | None:
    """Best free model for Auto, or None when nothing usable is installed.

    Order: the configured local capable tag when it is installed (that is
    the model the local profile already keeps warm), then the lowest
    ``auto_rank`` installed chat row, then any other installed non-embedding
    model. ``:cloud`` tags are never chosen.
    """
    usable = {
        bare_ollama_tag(name)
        for name in installed
        if bare_ollama_tag(name)
        and not is_paid_ollama_proxy(name)
        and not is_embedding_model(name)
    }
    capable = bare_ollama_tag(local_capable)
    if capable and capable in usable:
        return f"ollama/{capable}"
    chat = [row for row in catalog if row.get("role") == "chat" and row.get("tag") in usable]
    if chat:
        best = min(chat, key=lambda row: (int(row["auto_rank"]), str(row["tag"])))
        return f"ollama/{best['tag']}"
    rest = sorted(usable)
    if rest:
        return f"ollama/{rest[0]}"
    return None


def suggest_pull(catalog: list[dict[str, Any]]) -> str:
    """The pull command to show when no free chat model is installed."""
    chat = [row for row in catalog if row.get("role") == "chat" and row.get("tag")]
    if not chat:
        return _FALLBACK_PULL
    best = min(chat, key=lambda row: (int(row["auto_rank"]), str(row["tag"])))
    return f"ollama pull {best['tag']}"


def merge_local_rows(
    installed: list[str],
    catalog: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Installed models first, then catalog tags that still need ``ollama pull``.

    ``:cloud`` tags stay in the list with ``billing="paid"`` so they can be
    chosen, and they are not offered as the free default.
    """
    installed_tags: list[str] = []
    seen: set[str] = set()
    for raw in installed:
        tag = bare_ollama_tag(raw)
        if not tag or tag in seen:
            continue
        seen.add(tag)
        installed_tags.append(tag)
    by_tag = {row["tag"]: row for row in catalog}

    def _row(tag: str, *, installed_flag: bool, billing: str) -> dict[str, Any]:
        cat = by_tag.get(tag) or {}
        return {
            "name": f"ollama/{tag}",
            "tag": tag,
            "installed": installed_flag,
            "billing": billing,
            "pull": "" if billing == "paid" else f"ollama pull {tag}",
            "role": str(cat.get("role") or ""),
            "auto_rank": int(cat.get("auto_rank", 1000)),
        }

    def _sort_key(row: dict[str, Any]) -> tuple:
        known = 0 if row["tag"] in by_tag else 1
        role = 0 if row["role"] == "chat" else 1
        return (known, role, row["auto_rank"], row["tag"])

    free: list[dict[str, Any]] = []
    paid: list[dict[str, Any]] = []
    for tag in installed_tags:
        if is_paid_ollama_proxy(tag):
            paid.append(_row(tag, installed_flag=True, billing="paid"))
        else:
            free.append(_row(tag, installed_flag=True, billing="free"))
    free.sort(key=_sort_key)
    missing = [
        _row(row["tag"], installed_flag=False, billing="free")
        for row in catalog
        if row["tag"] not in seen
    ]
    missing.sort(key=lambda row: (0 if row["role"] == "chat" else 1, row["auto_rank"], row["tag"]))
    return free + missing + paid
