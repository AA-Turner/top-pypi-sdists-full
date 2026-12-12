"""Build the prompt a developer copies from a ``code`` remedy into a coding agent.

A ``code`` remedy (Rule 26) is the only remedy nobody can carry out from the
card: the fix is a change to AgntSpace itself. With Settings → Developer tools
on, the card offers "Copy prompt for coding agent"; this module writes that
prompt.

Everything in it comes from the server's own records, never from text the page
sends:

- the catalog entry the remedy came from (``prompt_ref`` on the remedy names
  it): a failure rule, re-rendered with the same signal, or a proposal kind;
- for a proposal, the pending row itself (title, summary, payload);
- for a failure, the error text the page showed (evidence, not instructions).

The wording lives in ``_meta/coding-agent-prompt/config/prompt.yaml`` (Rule
12). The engine only fills the template and cuts long inputs, marking the cut.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

SKILL = "coding-agent-prompt"
SOURCES = ("remediation", "proposal")  # arch:deterministic — the two catalogs that stamp prompt_ref

_REQUIRED_SECTIONS = ("title", "summary", "facts", "evidence", "page", "remedy", "remedy_detail", "truncated")  # arch:deterministic — the keys prompt.yaml must define; schema, not policy


class PromptConfigError(RuntimeError):
    """``prompt.yaml`` is missing or does not have the shape the engine needs."""


class _KeepUnknown(dict):
    """Leave a placeholder the engine does not fill visible as ``{name}``."""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


@dataclass(frozen=True)
class PromptConfig:
    template: str
    sections: dict[str, str]
    catalog_files: dict[str, str]
    source_labels: dict[str, str]
    evidence_chars: int
    facts_chars: int
    summary_chars: int


@dataclass
class PromptInput:
    """One catalog entry and what is known about the case in front of the user."""

    source: str  # "remediation" | "proposal"
    entry_id: str  # rule id or proposal kind
    cause: str
    code_remedies: list[dict[str, Any]] = field(default_factory=list)
    title: str = ""
    summary: str = ""
    facts: Any = None
    evidence: str = ""
    page: str = ""


def parse_config(raw: Any) -> PromptConfig:
    """Validate ``prompt.yaml``. Raises :class:`PromptConfigError` with the reason."""
    if not isinstance(raw, dict):
        raise PromptConfigError("prompt.yaml is missing or is not a mapping")
    template = raw.get("template")
    if not isinstance(template, str) or not template.strip():
        raise PromptConfigError("prompt.yaml has no `template`")
    sections = raw.get("sections")
    if not isinstance(sections, dict):
        raise PromptConfigError("prompt.yaml has no `sections` mapping")
    missing = [s for s in _REQUIRED_SECTIONS if not isinstance(sections.get(s), str)]
    if missing:
        raise PromptConfigError(f"prompt.yaml `sections` is missing: {', '.join(missing)}")
    catalog_files = raw.get("catalog_files") or {}
    labels = raw.get("source_labels") or {}
    for name, block in (("catalog_files", catalog_files), ("source_labels", labels)):
        if not isinstance(block, dict) or any(not isinstance(block.get(s), str) for s in SOURCES):
            raise PromptConfigError(f"prompt.yaml `{name}` must name both {' and '.join(SOURCES)}")
    limits = raw.get("limits") or {}
    try:
        evidence_chars = int(limits["evidence_chars"])
        facts_chars = int(limits["facts_chars"])
        summary_chars = int(limits["summary_chars"])
    except (KeyError, TypeError, ValueError) as exc:
        raise PromptConfigError(f"prompt.yaml `limits` is incomplete: {exc}") from exc
    return PromptConfig(
        template=template,
        sections={k: str(v) for k, v in sections.items()},
        catalog_files={k: str(v) for k, v in catalog_files.items()},
        source_labels={k: str(v) for k, v in labels.items()},
        evidence_chars=evidence_chars,
        facts_chars=facts_chars,
        summary_chars=summary_chars,
    )


def load_config(skills: Any) -> PromptConfig:
    """Read ``prompt.yaml`` through the skill loader. Raises on any problem."""
    if skills is None:
        raise PromptConfigError("the skill loader is not available in this process")
    try:
        raw = skills.load_skill_config_file(SKILL, "prompt.yaml")
    except Exception as exc:  # noqa: BLE001 — reported to the caller as the reason
        raise PromptConfigError(f"prompt.yaml could not be read: {exc}") from exc
    return parse_config(raw)


def _fill(text: str, **values: str) -> str:
    return text.format_map(_KeepUnknown(values))


def _cut(text: str, limit: int, cfg: PromptConfig) -> str:
    text = text.strip()
    if limit <= 0 or len(text) <= limit:
        return text
    return text[:limit].rstrip() + _fill(cfg.sections["truncated"], limit=str(limit))


def _facts_text(facts: Any) -> str:
    if facts in (None, "", {}, []):
        return ""
    if isinstance(facts, str):
        return facts
    try:
        return json.dumps(facts, indent=2, ensure_ascii=False, sort_keys=True, default=str)
    except (TypeError, ValueError):
        return str(facts)


def _without_repeats(facts: Any, shown: list[str]) -> Any:
    """Drop top-level text fields that repeat what the prompt already says.

    A capability proposal's payload carries its own title, description and
    rationale, which are the card's title, summary and cause. Printing them
    twice adds length and nothing else.
    """
    if not isinstance(facts, dict):
        return facts
    seen = {" ".join(t.split()) for t in shown if t and t.strip()}
    return {
        k: v for k, v in facts.items()
        if not (isinstance(v, str) and " ".join(v.split()) in seen)
    }


def build_prompt(cfg: PromptConfig, data: PromptInput) -> str:
    """Fill the template. Pure: same config and input, same text."""
    if data.source not in SOURCES:
        raise ValueError(f"unknown prompt source {data.source!r}")
    s = cfg.sections

    remedy_lines = []
    for remedy in data.code_remedies:
        line = _fill(s["remedy"], label=str(remedy.get("label") or "").strip())
        detail = str(remedy.get("detail") or "").strip()
        if detail:
            line += _fill(s["remedy_detail"], detail=" ".join(detail.split()))
        remedy_lines.append(line)

    title = data.title.strip()
    cause = " ".join(data.cause.split())
    summary = data.summary.strip()
    if summary and " ".join(summary.split()) == cause:
        summary = ""  # the card already showed it as the cause; saying it twice adds nothing

    def section(name: str, key: str, value: str) -> str:
        return _fill(s[name], **{key: value}) if value else ""

    return _fill(
        cfg.template,
        heading=cfg.source_labels[data.source],
        title_line=section("title", "title", title),
        cause=cause,
        code_remedies="\n".join(remedy_lines),
        summary_section=section("summary", "summary", _cut(summary, cfg.summary_chars, cfg)),
        facts_section=section(
            "facts", "facts",
            _cut(_facts_text(_without_repeats(data.facts, [title, data.cause, data.summary])), cfg.facts_chars, cfg),
        ),
        evidence_section=section("evidence", "evidence", _cut(data.evidence, cfg.evidence_chars, cfg)),
        entry_id=data.entry_id,
        catalog_file=cfg.catalog_files[data.source],
        page_line=section("page", "page", data.page.strip()),
    ).strip() + "\n"


__all__ = [
    "PromptConfig",
    "PromptConfigError",
    "PromptInput",
    "SKILL",
    "SOURCES",
    "build_prompt",
    "load_config",
    "parse_config",
]
