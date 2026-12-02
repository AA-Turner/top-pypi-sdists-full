"""Career CV import — parse a Word / PDF CV into structured items.

The user uploads a CV; the engine extracts text via the file-type registry
(same primitive ``extract_job_from_path`` uses), then asks the LLM at
``capable`` tier to split it into per-item entries grouped by the existing
12 default item categories (work-experience, education, skills, projects,
achievements, certifications, publications, speaking, volunteering,
languages, recommendations, summary).

Two-phase flow (parallel to the JD analyzer's preview/build pattern):

1. ``parse_cv_to_items(path, ...)`` returns a ``CVImportResult`` carrying
   per-category candidate items. NO writes — pure preview data the UI
   renders for user approval.

2. UI: user reviews items, picks per-section append/replace/skip, edits
   titles if needed, then POSTs the accepted subset back.

3. The route layer feeds the accepted subset into
   ``CareerItemsService.create_item`` one-by-one.

This module ONLY does step 1 (extraction + LLM parse + preview build).
Step 3 is the existing CRUD plumbing — no new write surface needed.

Architectural commitments:
- **Pure functions where possible.** ``parse_cv_to_items`` is testable
  in isolation; an LLM stub satisfies the contract.
- **Strategy in YAML** (Rule 12). Every threshold, prompt, model tier
  lives in ``_meta/career-cv-import/config/import.yaml`` with deterministic
  ``_FALLBACK_CONFIG`` tagged ``# arch:deterministic``.
- **Anti-fabrication rules baked into the prompt**: NEVER invent
  employers, dates, degrees not literally in the source. Empty fields
  are correct. Mirrors the JD extractor + fabrication_detector posture.
- **Capable tier by default.** Multi-field structured classification
  with strong category coupling — exactly the workload the
  2026-04-27 night-3 lesson named as needing ≥ capable tier.
- **Fail-soft at every boundary.** Missing LLM, malformed JSON, broken
  extractor — all return ``CVImportResult(items={}, ...)`` with a
  populated ``reason`` field. NEVER raises into the route.
- **Extraction reuses the existing PDF / DOCX primitives** from the
  file-type registry. No new dependencies, no parallel codepath.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agntspace.agent.agent import Agent
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)


# ── Module-level constants ─────────────────────────────────────────────────

# Supported file extensions for CV uploads. PDF and the DOCX/DOC family
# cover ~95% of real-world CVs. Plain text and markdown are accepted as
# fallbacks for users who maintain their CV in those formats.
# arch:deterministic — file-type capability surface of the importer.
_SUPPORTED_EXTS: frozenset[str] = frozenset({  # arch:deterministic — supported CV upload formats
    ".pdf", ".docx", ".doc", ".txt", ".md",
})

# Closed set of categories the LLM is asked to emit. Must be a SUBSET of
# the items service's ``DEFAULT_ITEM_CATEGORIES`` — every category here
# resolves to an existing on-disk subdirectory. Adding a 13th category
# requires touching items.py first.
# arch:deterministic — must mirror items.DEFAULT_ITEM_CATEGORIES.
_TARGET_CATEGORIES: tuple[str, ...] = (  # arch:deterministic — closed enum of LLM-emit categories
    "summary",
    "work-experience",
    "education",
    "skills",
    "projects",
    "achievements",
    "certifications",
    "publications",
    "speaking",
    "memberships",
    "volunteering",
    "languages",
    "recommendations",
)

# arch:deterministic — engine fallback when YAML missing/broken.
_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — engine fallback when YAML missing/broken
    "enabled": True,
    # ── Deterministic structure parser (the DEFAULT path) ──────────────
    # Maps a CV section-header → item category. This is the ONE strategy
    # knob in an otherwise-deterministic parser; lives in YAML so a user
    # with an unusual header ("Career History", "Kompetenser", …) can map
    # it without code. Matched exact-first, then longest-substring.
    "section_aliases": {
        "work-experience": [
            "employment history", "work experience", "experience",
            "professional experience", "career history", "employment",
            "work history",
        ],
        "education": [
            "education", "academic background", "academic qualifications",
            "academic record",
        ],
        "skills": [
            "core competencies", "skills", "technical skills", "competencies",
            "key skills", "areas of expertise", "expertise",
        ],
        "languages": ["languages", "language skills", "language proficiency"],
        "certifications": [
            "professional and post-graduate courses", "post-graduate courses",
            "courses", "certifications", "licenses & certifications",
            "licenses and certifications", "licenses", "licences",
            "training", "professional courses", "qualifications",
            "courses & certifications",
        ],
        "projects": [
            "selected project portfolio", "project portfolio",
            "selected projects", "projects", "key projects",
            "project experience", "portfolio", "notable projects",
        ],
        "summary": [
            "professional summary (bio)", "professional summary", "summary",
            "bio", "profile", "about", "professional profile", "overview",
        ],
        "achievements": [
            "achievements", "awards", "honors", "honours", "accomplishments",
            "awards & honors", "awards and honours",
        ],
        "publications": ["publications", "papers", "research", "selected publications"],
        "speaking": [
            "speaking", "talks", "presentations", "conferences",
            "speaking engagements",
        ],
        "memberships": [
            "professional memberships and industry representation",
            "professional memberships", "memberships",
            "industry representation", "affiliations",
            "memberships & affiliations", "board memberships",
            "board seats", "advisory roles", "advisory board",
            "professional affiliations", "associations",
        ],
        "volunteering": [
            "volunteering", "volunteer", "volunteer work",
            "community", "community service", "pro bono",
            "pro-bono", "charitable work",
        ],
        "recommendations": ["references", "recommendations", "testimonials"],
    },
    # Boilerplate section bodies that carry NO real item (so we don't emit
    # a junk item for "Available upon request" etc.). Lowercased substring.
    "skip_body_phrases": [
        "available upon request", "available on request",
        "references available", "furnished upon request",
    ],
    "llm_tier": "capable",
    # 8000 (not 4000): detailed CVs with full-prose body fields per item
    # routinely blow past 4000 tokens, truncating the JSON mid-structure
    # so the brace-walk never finds a closing brace. 8000 covers a rich
    # 25+-year CV (summary + ~10 jobs + education + ~15 skills + certs).
    "llm_max_tokens": 8000,
    "llm_timeout_seconds": 180,
    "max_text_chars": 60_000,
    "min_text_chars": 100,
    # 200 (not 40): a senior CV legitimately has ~90+ projects, dozens of
    # courses, etc. A low cap silently drops the long tail — the SAME
    # under-extraction the deterministic parser exists to fix. The cap is a
    # runaway guard, not a sampling knob; clamping is surfaced as a warning.
    "max_items_per_category": 200,
    # Per-category extraction (the default path — see parse_cv_per_category).
    # Each focused call re-sends the CV text in context, so the timeout is
    # comparable to the single-call path; the OUTPUT is small (one array).
    "per_category_timeout_seconds": 120,
    # Triage: one cheap call that returns which categories the CV contains,
    # so we only fire extraction calls for present categories (bounds the
    # total call count to 1 + N-present instead of all 12). Falls back to
    # all categories when triage fails.
    "triage_prompt_template": (
        "Below is a CV / resume. Which of these career categories does it "
        "contain ANY content for?\n\n"
        "Categories: {categories}\n\n"
        "Return ONLY a JSON array of the category slugs that have content "
        '(e.g. ["work-experience", "education", "skills"]). No prose, no '
        "fences. If unsure about a category, include it.\n\n"
        "CV text:\n{raw_text}"
    ),
    "per_category_prompt_template": (
        "From the CV / resume below, extract EVERY single {category_label} "
        "entry — be exhaustive. Do NOT sample, summarize, or pick only the "
        "notable ones. If the CV lists 20 of them, return all 20.\n\n"
        "Return ONLY a JSON ARRAY of items. Each item is an object:\n"
        '  "title"  (string, REQUIRED — short headline distinguishing this '
        "entry from others)\n"
        '  "body"   (string — CONCISE description, 1-2 sentences max; empty '
        "for short entries like a single skill or language)\n"
        '  "frontmatter" (object — structured fields; omit any not stated)\n\n'
        "Suggested frontmatter fields for {category_label}: {suggested_fields}\n\n"
        "STRICT RULES:\n"
        "- EXHAUSTIVE: every distinct entry becomes its own array item. "
        "Completeness matters more than detail — keep bodies terse so you "
        "have room to list them ALL.\n"
        "- NEVER invent organizations, dates, titles, or any value not "
        "literally in the CV. Omit unknown fields.\n"
        "- Output ONLY the JSON array. No preamble, no fences, no commentary.\n"
        "- If the CV has no {category_label} content, return [].\n\n"
        "CV text:\n{raw_text}"
    ),
    "prompt_template": (
        "You are extracting structured CV items from a user's resume. "
        "Split the resume into individual items grouped by category. Return "
        "a SINGLE JSON object whose keys are category slugs and whose values "
        "are LISTS of items.\n\n"
        "Valid category slugs (use ONLY these):\n"
        "  summary, work-experience, education, skills, projects, "
        "achievements, certifications, publications, speaking, "
        "volunteering, languages, recommendations\n\n"
        "Each item is an object with these fields:\n"
        '  "title"  (string, REQUIRED — short headline, e.g. job title at company, '
        'degree name, skill name, project name)\n'
        '  "body"   (string — full prose description, multi-line allowed; '
        'empty for short items like single skills)\n'
        '  "frontmatter" (object — structured fields specific to the category, '
        'see below; omit unknown fields)\n\n'
        "Suggested frontmatter fields per category:\n"
        "  - work-experience: organization, start_date (YYYY-MM), "
        "end_date (YYYY-MM or 'present'), current (bool), location, tech_stack (list)\n"
        "  - education: institution, field, start_date, end_date, gpa, honors\n"
        "  - skills: subcategory, proficiency, years_experience\n"
        "  - projects: role, start_date, end_date, url, tech_stack (list), outcome\n"
        "  - achievements: year, context, impact\n"
        "  - certifications: issuer, credential_id, issued_at, expires_at, url\n"
        "  - publications: venue, authors, published_at, url, doi\n"
        "  - speaking: venue, date, audience_size, url, topic\n"
        "  - volunteering: organization, role, start_date, end_date, impact\n"
        "  - languages: fluency, native (bool), certifications (list)\n"
        "  - recommendations: from, relationship, contact, quote\n\n"
        "STRICT RULES:\n"
        "- NEVER invent organizations, dates, titles, or any value not "
        "literally present in the source CV. If a field is not stated, OMIT it.\n"
        "- One item per discrete fact: each job = one work-experience item; "
        "each degree = one education item; each skill = one skills item; etc.\n"
        "- Title is the headline that distinguishes this item from others "
        "in the same category. Example: 'Senior Engineer @ Acme Corp', "
        "'MSc Computer Science, KTH', 'Python', 'AWS Solutions Architect'.\n"
        "- For skills, EACH skill is its own item — do NOT bundle multiple "
        "skills into one item's body.\n"
        "- Output ONLY the JSON object. No preamble, no markdown fences, "
        "no commentary, no explanation.\n"
        "- Empty categories are OK: omit them or use [] (both accepted).\n\n"
        "Source CV text:\n{raw_text}"
    ),
}


# ── Data classes ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ExtractedItem:
    """One candidate item parsed from the CV. Caller turns these into
    ``create_item`` calls after the user approves.
    """
    category: str
    title: str
    body: str = ""
    frontmatter: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CVImportResult:
    """Preview payload returned by ``parse_cv_to_items``.

    ``items`` is keyed by category — empty dict when extraction failed.
    ``reason`` carries a short machine-readable code on failure
    (unsupported_ext / extract_empty / text_too_short / llm_unavailable /
    llm_timeout / llm_failed / llm_empty_response / llm_truncated /
    llm_unparseable / disabled), empty string on success.
    ``warnings`` collects non-fatal issues (e.g. dropped unknown
    categories, or "output was truncated, recovered N items").
    ``raw_output_preview`` / ``raw_output_length`` capture what the LLM
    actually returned — the observability surface that lets the user / a
    debug panel see WHY a parse failed instead of guessing.
    """
    items: dict[str, list[ExtractedItem]] = field(default_factory=dict)
    reason: str = ""
    warnings: list[str] = field(default_factory=list)
    raw_text_length: int = 0
    truncated: bool = False
    raw_output_preview: str = ""   # first ~2000 chars of the LLM output (observability)
    raw_output_length: int = 0     # full length of the LLM output

    @property
    def total_items(self) -> int:
        return sum(len(v) for v in self.items.values())

    @property
    def is_empty(self) -> bool:
        return self.total_items == 0

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the API response. Lists of items become lists of
        dicts so the UI doesn't need to know about the dataclass shape.
        """
        return {
            "items": {
                category: [
                    {
                        "category": it.category,
                        "title": it.title,
                        "body": it.body,
                        "frontmatter": dict(it.frontmatter),
                    }
                    for it in entries
                ]
                for category, entries in self.items.items()
            },
            "reason": self.reason,
            "warnings": list(self.warnings),
            "raw_text_length": self.raw_text_length,
            "truncated": self.truncated,
            "total_items": self.total_items,
            "raw_output_preview": self.raw_output_preview,
            "raw_output_length": self.raw_output_length,
        }


# ── Config loader ──────────────────────────────────────────────────────────

def resolve_config(skill_loader: SkillLoader | None) -> dict[str, Any]:
    """Load the ``career-cv-import`` YAML config with deterministic fallback.

    Returns the merged config (fallback ∪ YAML, YAML wins). Missing /
    malformed YAML → fallback verbatim. Never raises.
    """
    if skill_loader is None:
        return dict(_FALLBACK_CONFIG)
    try:
        cfg = skill_loader.load_skill_config_file(
            "career-cv-import", "import.yaml",
        )
    except Exception:
        log.debug("career-cv-import: YAML load failed, using fallback", exc_info=True)
        return dict(_FALLBACK_CONFIG)
    if not isinstance(cfg, dict) or not cfg:
        return dict(_FALLBACK_CONFIG)
    merged = dict(_FALLBACK_CONFIG)
    for k, v in cfg.items():
        merged[k] = v
    return merged


# ── Text extraction ────────────────────────────────────────────────────────

def extract_text_from_path(path: Path) -> tuple[str, str]:
    """Extract plain text from a CV file. Returns ``(text, reason)``.

    On success: ``(extracted_text, "")``.
    On failure: ``("", reason_code)`` where reason_code is one of
    ``unsupported_ext`` / ``file_missing`` / ``extract_empty`` /
    ``extract_failed``.

    Reuses the existing ``pdfplumber`` (PDF) and ``python-docx`` (DOCX)
    primitives from the kb file-type registry — same dependency surface,
    same fail-soft posture. Never raises.
    """
    if not isinstance(path, Path):
        return ("", "unsupported_ext")
    if not path.is_file():
        return ("", "file_missing")
    ext = path.suffix.lower()
    if ext not in _SUPPORTED_EXTS:
        return ("", "unsupported_ext")

    try:
        if ext == ".pdf":
            text = _extract_pdf(path)
        elif ext in (".docx", ".doc"):
            text = _extract_docx(path)
        else:
            # .txt / .md — read as UTF-8 with latin-1 fallback.
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return ("", "extract_failed")
    except Exception:  # noqa: BLE001 — fail-soft per architectural rule
        log.debug("career-cv-import: extraction raised on %s", path, exc_info=True)
        return ("", "extract_failed")

    text = (text or "").strip()
    if not text:
        return ("", "extract_empty")
    return (text, "")


def _extract_pdf(path: Path) -> str:
    """PDF text extraction via pdfplumber. Returns empty on failure."""
    try:
        import pdfplumber
    except ImportError:
        log.warning(
            "career-cv-import: pdfplumber not installed — PDF extraction "
            "unavailable. Install with `pip install agntspace[documents]`."
        )
        return ""
    try:
        with pdfplumber.open(path) as pdf:
            parts: list[str] = []
            for page in pdf.pages:
                try:
                    txt = page.extract_text() or ""
                except Exception:
                    continue
                if txt.strip():
                    parts.append(txt)
            return "\n\n".join(parts).strip()
    except Exception:
        log.debug("career-cv-import: PDF parse failed", exc_info=True)
        return ""


def _extract_docx(path: Path) -> str:
    """DOCX text extraction via python-docx. Returns empty on failure.

    Walks paragraphs in document order. Tables are flattened to
    pipe-separated rows so the LLM sees structured-ish content.
    """
    try:
        from docx import Document  # type: ignore[import-untyped]
    except ImportError:
        log.warning(
            "career-cv-import: python-docx not installed — DOCX extraction "
            "unavailable. Install with `pip install agntspace[documents]`."
        )
        return ""
    try:
        doc = Document(str(path))
    except Exception:
        log.debug("career-cv-import: DOCX parse failed", exc_info=True)
        return ""

    parts: list[str] = []
    # Paragraphs.
    for para in doc.paragraphs:
        text = (para.text or "").strip()
        if text:
            parts.append(text)
    # Tables — flatten each row to a single pipe-joined line.
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts).strip()


# ── LLM parse ──────────────────────────────────────────────────────────────

# Reasoning models (deepseek-r1, qwen3-thinking, etc.) wrap their chain of
# thought in <think>...</think> before the real answer. Strip it so the
# brace-walk doesn't lock onto a `{` inside the reasoning block.
_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _strip_think_blocks(text: str) -> str:
    """Remove <think>...</think> reasoning blocks. Never raises."""
    if not text:
        return ""
    return _THINK_BLOCK_RE.sub("", text)


def _clean_fences(text: str) -> str:
    """Strip a leading markdown code fence (```json / ```) + trailing ```."""
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2:
            inner = "\n".join(lines[1:])
            if inner.rstrip().endswith("```"):
                inner = inner.rstrip()[:-3].rstrip()
            cleaned = inner.strip()
    return cleaned


def _find_balanced_end(text: str, start: int) -> int:
    """Return the index AFTER the brace that closes the object at ``start``.

    STRING-AWARE: braces/brackets inside JSON string values are ignored, so
    a body like ``"used {curly} braces in code"`` no longer mis-counts depth
    (a latent bug in the original non-string-aware walk). Returns ``-1`` when
    the structure never balances (truncated output).
    """
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return i + 1
    return -1


def _classify_parse_failure(output: str) -> str:
    """Why did parsing fail? Returns ``no_object`` / ``truncated`` / ``malformed``.

    - ``no_object``  — no ``{`` found at all (the model returned prose only).
    - ``truncated``  — an object opened but never balanced (ran out of tokens).
    - ``malformed``  — a balanced span exists but ``json.loads`` rejected it
      (unescaped quote, trailing comma, smart quotes inside a body, etc.).

    Distinct codes drive accurate UI guidance: ``truncated`` is NOT transient
    (retry truncates again — increase max_tokens / split the CV), whereas
    ``malformed`` often clears on retry.
    """
    cleaned = _clean_fences(_strip_think_blocks(output or ""))
    if not cleaned:
        return "no_object"
    start = cleaned.find("{")
    if start < 0:
        return "no_object"
    if _find_balanced_end(cleaned, start) < 0:
        return "truncated"
    return "malformed"


def _repair_truncated_json(output: str) -> dict[str, Any] | None:
    """Best-effort salvage of TRUNCATED CV-extraction JSON.

    Walks the (string-aware) brace structure of our specific shape
    ``{"category": [ {item}, {item}, ... ], ...}`` and, when the output was
    cut off mid-generation, rewinds to the last position where an item object
    closed back into a top-level category array, then closes the open array +
    object. Result: every COMPLETE item is recovered; only the partial
    trailing item is dropped. Returns ``None`` when nothing complete exists.
    """
    cleaned = _clean_fences(_strip_think_blocks(output or ""))
    start = cleaned.find("{")
    if start < 0:
        return None
    stack: list[str] = []
    in_str = False
    esc = False
    last_checkpoint = -1
    for i in range(start, len(cleaned)):
        c = cleaned[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c in "{[":
            stack.append(c)
        elif c in "}]":
            if not stack:
                return None  # unbalanced close → malformed, not salvageable here
            stack.pop()
            # Checkpoint: just closed an object and we're now sitting directly
            # inside the top-level category array (stack == ['{', '[']). That's
            # a complete item boundary we can safely truncate + close at.
            if c == "}" and stack == ["{", "["]:
                last_checkpoint = i + 1
    if not stack:
        return None  # actually balanced — caller shouldn't have reached salvage
    if last_checkpoint < 0:
        return None  # not even one complete item finished
    candidate = cleaned[start:last_checkpoint] + "]}"
    try:
        parsed = json.loads(candidate)
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) else None


def _parse_llm_json(output: str) -> dict[str, Any] | None:
    """Parse LLM output as a JSON object.

    Strips ``<think>`` blocks + markdown fences, then extracts the first
    complete (string-aware) ``{...}`` object. Returns ``None`` on any
    failure — caller uses ``_classify_parse_failure`` + ``_repair_truncated_json``
    to decide the reason code + attempt salvage.
    """
    if not output or not isinstance(output, str):
        return None
    cleaned = _clean_fences(_strip_think_blocks(output))
    start = cleaned.find("{")
    if start < 0:
        return None
    end = _find_balanced_end(cleaned, start)
    if end < 0:
        return None
    try:
        parsed = json.loads(cleaned[start:end])
    except Exception:
        return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def _parse_llm_json_array(output: str) -> list[Any] | None:
    """Parse LLM output as a JSON ARRAY (per-category extraction shape).

    Strips ``<think>`` blocks + fences, then extracts the first complete
    (string-aware) ``[...]`` array. Returns ``None`` on any failure. Used
    by the per-category extraction path where each focused call returns a
    list of items rather than the full category→items object.
    """
    if not output or not isinstance(output, str):
        return None
    cleaned = _clean_fences(_strip_think_blocks(output))
    start = cleaned.find("[")
    if start < 0:
        return None
    end = _find_balanced_end(cleaned, start)
    if end < 0:
        return None
    try:
        parsed = json.loads(cleaned[start:end])
    except Exception:
        return None
    return parsed if isinstance(parsed, list) else None


def _coerce_category_items(
    category: str,
    raw_entries: list[Any],
    *,
    max_items: int,
) -> list[ExtractedItem]:
    """Coerce a per-category JSON array into ``ExtractedItem`` list.

    Mirrors ``_coerce_items``' per-item validation but for a single
    category's array. Drops title-less + non-dict entries; clamps to
    ``max_items``; strips empty-value frontmatter keys.
    """
    coerced: list[ExtractedItem] = []
    for raw in raw_entries:
        if not isinstance(raw, dict):
            continue
        title = raw.get("title")
        if not isinstance(title, str) or not title.strip():
            continue
        title = title.strip()
        body = raw.get("body", "")
        if not isinstance(body, str):
            body = str(body) if body is not None else ""
        body = body.strip()
        fm_raw = raw.get("frontmatter", {})
        if not isinstance(fm_raw, dict):
            frontmatter = {}
        else:
            frontmatter = {
                k: v
                for k, v in fm_raw.items()
                if isinstance(k, str) and v not in (None, "")
            }
        coerced.append(ExtractedItem(
            category=category,
            title=title,
            body=body,
            frontmatter=frontmatter,
        ))
        if len(coerced) >= max_items:
            break
    return coerced


def _coerce_items(
    parsed: dict[str, Any],
    *,
    max_items_per_category: int,
) -> tuple[dict[str, list[ExtractedItem]], list[str]]:
    """Build per-category lists of ``ExtractedItem`` from a parsed JSON dict.

    Returns ``(items_map, warnings)``. Drops invalid categories, invalid
    item shapes (missing title), and clamps per-category lists to
    ``max_items_per_category``. Warnings are surfaced to the API response
    so the UI can flag unusual extractions to the user.
    """
    items: dict[str, list[ExtractedItem]] = {}
    warnings: list[str] = []
    valid_categories = set(_TARGET_CATEGORIES)

    for raw_cat, raw_entries in parsed.items():
        if not isinstance(raw_cat, str):
            warnings.append(f"dropped non-string category key {raw_cat!r}")
            continue
        if raw_cat not in valid_categories:
            warnings.append(f"unknown category {raw_cat!r} (dropped)")
            continue
        if not isinstance(raw_entries, list):
            warnings.append(f"category {raw_cat!r} not a list (dropped)")
            continue
        coerced: list[ExtractedItem] = []
        for raw in raw_entries:
            if not isinstance(raw, dict):
                continue
            title = raw.get("title")
            if not isinstance(title, str) or not title.strip():
                continue  # silently drop title-less items
            title = title.strip()
            body = raw.get("body", "")
            if not isinstance(body, str):
                body = str(body) if body is not None else ""
            body = body.strip()
            frontmatter_raw = raw.get("frontmatter", {})
            if not isinstance(frontmatter_raw, dict):
                frontmatter = {}
            else:
                # Drop any frontmatter keys whose value is None or empty
                # string — these are NO-OPs but pollute the preview.
                frontmatter = {
                    k: v
                    for k, v in frontmatter_raw.items()
                    if isinstance(k, str) and v not in (None, "")
                }
            coerced.append(ExtractedItem(
                category=raw_cat,
                title=title,
                body=body,
                frontmatter=frontmatter,
            ))
            if len(coerced) >= max_items_per_category:
                warnings.append(
                    f"category {raw_cat!r} clamped to "
                    f"{max_items_per_category} items"
                )
                break
        if coerced:
            items[raw_cat] = coerced
    return items, warnings


async def parse_cv_to_items(
    path: Path,
    *,
    agent: Agent | None,
    skill_loader: SkillLoader | None = None,
) -> CVImportResult:
    """Parse a CV file into per-category candidate items.

    Returns a ``CVImportResult`` with ``items`` keyed by category.
    Every failure mode populates ``reason`` and returns empty items.
    NEVER raises into the caller.
    """
    cfg = resolve_config(skill_loader)
    if not cfg.get("enabled", True):
        return CVImportResult(items={}, reason="disabled")

    if not isinstance(path, Path) or not path.is_file():
        return CVImportResult(items={}, reason="file_missing")

    # ── 1. Extract text ────────────────────────────────────────────────
    text, reason = extract_text_from_path(path)
    if reason:
        return CVImportResult(items={}, reason=reason)

    raw_len = len(text)
    min_chars = int(cfg.get("min_text_chars", 100))
    if raw_len < min_chars:
        return CVImportResult(
            items={},
            reason="text_too_short",
            raw_text_length=raw_len,
        )

    max_chars = int(cfg.get("max_text_chars", 60_000))
    truncated = False
    if raw_len > max_chars:
        text = text[:max_chars] + "\n\n[... truncated ...]"
        truncated = True

    # ── 2. LLM call ────────────────────────────────────────────────────
    if agent is None:
        return CVImportResult(
            items={},
            reason="llm_unavailable",
            raw_text_length=raw_len,
            truncated=truncated,
        )

    template = str(cfg.get("prompt_template", _FALLBACK_CONFIG["prompt_template"]))
    try:
        prompt = template.format(raw_text=text)
    except (KeyError, ValueError):
        prompt = _FALLBACK_CONFIG["prompt_template"].format(raw_text=text)

    tier = str(cfg.get("llm_tier", "capable"))
    timeout_seconds = float(cfg.get("llm_timeout_seconds", 180))

    try:
        result = await asyncio.wait_for(
            agent.process_task(prompt, model_tier=tier),
            timeout=timeout_seconds,
        )
    except TimeoutError:
        log.warning(
            "career-cv-import: LLM call timed out after %.1fs (tier=%s).",
            timeout_seconds,
            tier,
        )
        return CVImportResult(
            items={},
            reason="llm_timeout",
            raw_text_length=raw_len,
            truncated=truncated,
        )
    except Exception:
        log.debug("career-cv-import: LLM call failed", exc_info=True)
        return CVImportResult(
            items={},
            reason="llm_failed",
            raw_text_length=raw_len,
            truncated=truncated,
        )

    if not isinstance(result, str) or not result.strip():
        return CVImportResult(
            items={},
            reason="llm_empty_response",
            raw_text_length=raw_len,
            truncated=truncated,
        )

    # Capture the raw LLM output for observability — this is the surface that
    # lets the user / a debug panel SEE what the model actually returned
    # instead of guessing why a parse failed. Bounded to keep the response
    # + activity event small.
    raw_preview = result[:2000]
    raw_len_out = len(result)

    max_per_cat = int(cfg.get("max_items_per_category", 40))

    parsed = _parse_llm_json(result)
    if parsed is None:
        kind = _classify_parse_failure(result)
        # Attempt salvage when the output was truncated mid-generation —
        # recover every COMPLETE item, drop only the partial trailing one.
        if kind == "truncated":
            repaired = _repair_truncated_json(result)
            if repaired is not None:
                items, warnings = _coerce_items(
                    repaired, max_items_per_category=max_per_cat,
                )
                if items:
                    warnings = list(warnings)
                    warnings.insert(
                        0,
                        "The AI output was cut off at the token limit — recovered "
                        f"{sum(len(v) for v in items.values())} complete item(s); the "
                        "last entry may have been dropped. For full coverage, raise "
                        "llm_max_tokens in the career-cv-import skill config or split "
                        "the CV before importing.",
                    )
                    log.warning(
                        "career-cv-import: LLM output truncated (%d chars); salvaged "
                        "%d items. Consider raising llm_max_tokens.",
                        raw_len_out,
                        sum(len(v) for v in items.values()),
                    )
                    return CVImportResult(
                        items=items,
                        reason="",
                        warnings=warnings,
                        raw_text_length=raw_len,
                        truncated=truncated,
                        raw_output_preview=raw_preview,
                        raw_output_length=raw_len_out,
                    )
        # Could not salvage. WARNING (not DEBUG) + capture the tail so the
        # failure mode is visible. Distinct reason → accurate UI guidance:
        # truncated is NOT transient (retry re-truncates).
        reason = "llm_truncated" if kind == "truncated" else "llm_unparseable"
        log.warning(
            "career-cv-import: LLM output unusable (kind=%s, reason=%s, %d chars). "
            "Head: %r ... Tail: %r",
            kind,
            reason,
            raw_len_out,
            result[:200],
            result[-200:],
        )
        return CVImportResult(
            items={},
            reason=reason,
            raw_text_length=raw_len,
            truncated=truncated,
            raw_output_preview=raw_preview,
            raw_output_length=raw_len_out,
        )

    # ── 3. Coerce to ExtractedItem dataclasses ─────────────────────────
    items, warnings = _coerce_items(parsed, max_items_per_category=max_per_cat)

    return CVImportResult(
        items=items,
        reason="",
        warnings=warnings,
        raw_text_length=raw_len,
        truncated=truncated,
        raw_output_preview=raw_preview,
        raw_output_length=raw_len_out,
    )


# ── Per-category extraction (the default path) ──────────────────────────────
#
# A single LLM call asked to extract a large, richly-structured CV into one
# giant JSON object under-extracts (the model samples instead of listing every
# item), truncates, OR makes a syntax slip — all worse the bigger the output.
# Per-category extraction fixes this: one FOCUSED call per category
# ("extract EVERY project") produces a small, reliable array, and a focused
# "list them all" prompt actually returns exhaustive results.


def _category_label(category: str) -> str:
    """Human label for a category slug (for the per-category prompt)."""
    try:
        from agntspace.career.items import CATEGORY_METADATA
        meta = CATEGORY_METADATA.get(category)
        if isinstance(meta, dict):
            label = meta.get("label")
            if isinstance(label, str) and label.strip():
                return label.strip().lower()
    except Exception:  # noqa: BLE001
        pass
    return category.replace("-", " ")


def _category_suggested_fields(category: str) -> str:
    """Comma-joined suggested frontmatter fields for a category, for the prompt."""
    try:
        from agntspace.career.items import CATEGORY_METADATA
        meta = CATEGORY_METADATA.get(category)
        if isinstance(meta, dict):
            fields = meta.get("suggested_fields")
            if isinstance(fields, list) and fields:
                return ", ".join(str(f) for f in fields)
    except Exception:  # noqa: BLE001
        pass
    return "(none specific)"


async def _triage_present_categories(
    text: str,
    *,
    agent: Agent,
    cfg: dict[str, Any],
) -> list[str]:
    """One cheap LLM call → which categories the CV contains content for.

    Returns a subset of ``_TARGET_CATEGORIES`` (preserving canonical order).
    Falls back to ALL categories on any failure — better to fire a few extra
    empty-returning extraction calls than to silently skip a present category.
    """
    template = str(cfg.get("triage_prompt_template", _FALLBACK_CONFIG["triage_prompt_template"]))
    try:
        prompt = template.format(
            categories=", ".join(_TARGET_CATEGORIES),
            raw_text=text,
        )
    except (KeyError, ValueError):
        return list(_TARGET_CATEGORIES)
    tier = str(cfg.get("llm_tier", "capable"))
    timeout_seconds = float(cfg.get("per_category_timeout_seconds", 120))
    try:
        result = await asyncio.wait_for(
            agent.process_task(prompt, model_tier=tier),
            timeout=timeout_seconds,
        )
    except Exception:  # noqa: BLE001 — triage failure → extract all
        log.debug("career-cv-import: triage call failed, extracting all categories", exc_info=True)
        return list(_TARGET_CATEGORIES)
    arr = _parse_llm_json_array(result if isinstance(result, str) else "")
    if not arr:
        return list(_TARGET_CATEGORIES)
    valid = set(_TARGET_CATEGORIES)
    present = [c for c in _TARGET_CATEGORIES if c in {str(x) for x in arr} and c in valid]
    # If triage returned nothing usable, be safe and extract all.
    return present or list(_TARGET_CATEGORIES)


async def parse_cv_per_category(
    path: Path,
    *,
    agent: Agent | None,
    skill_loader: SkillLoader | None = None,
    progress: Any = None,
) -> CVImportResult:
    """Extract CV items with ONE focused LLM call per category.

    This is the default extraction path (the user chose it over the single
    big-blob call). Exhaustive + reliable: each category's output is a small
    JSON array that can't blow the token budget or under-extract the way one
    giant object does.

    ``progress`` is an optional ``ProgressHandle`` (from
    ``infra.job_registry``) — when provided, ``set_total`` / ``set_phase`` /
    ``tick`` report live progress so a multi-minute extraction isn't a silent
    spinner. Honors ``progress.cancelled()`` between categories.

    Returns a ``CVImportResult``. A per-category call that fails to parse is
    recorded in ``warnings`` and skipped — one bad category never aborts the
    rest. ``reason`` is set only when the WHOLE extraction couldn't start
    (file/text/agent/disabled) OR every category failed.
    NEVER raises into the caller.
    """
    cfg = resolve_config(skill_loader)
    if not cfg.get("enabled", True):
        return CVImportResult(items={}, reason="disabled")
    if not isinstance(path, Path) or not path.is_file():
        return CVImportResult(items={}, reason="file_missing")

    text, reason = extract_text_from_path(path)
    if reason:
        return CVImportResult(items={}, reason=reason)

    raw_len = len(text)
    min_chars = int(cfg.get("min_text_chars", 100))
    if raw_len < min_chars:
        return CVImportResult(items={}, reason="text_too_short", raw_text_length=raw_len)

    max_chars = int(cfg.get("max_text_chars", 60_000))
    truncated = False
    if raw_len > max_chars:
        text = text[:max_chars] + "\n\n[... truncated ...]"
        truncated = True

    if agent is None:
        return CVImportResult(
            items={}, reason="llm_unavailable",
            raw_text_length=raw_len, truncated=truncated,
        )

    max_per_cat = int(cfg.get("max_items_per_category", 40))
    tier = str(cfg.get("llm_tier", "capable"))
    timeout_seconds = float(cfg.get("per_category_timeout_seconds", 120))
    template = str(
        cfg.get("per_category_prompt_template", _FALLBACK_CONFIG["per_category_prompt_template"])
    )

    # ── Triage: which categories does the CV actually contain? ─────────
    if progress is not None:
        try:
            progress.set_phase("Scanning CV sections")
        except Exception:  # noqa: BLE001
            pass
    categories = await _triage_present_categories(text, agent=agent, cfg=cfg)

    if progress is not None:
        try:
            progress.set_total(len(categories))
            progress.set_processed(0)
        except Exception:  # noqa: BLE001
            pass

    items: dict[str, list[ExtractedItem]] = {}
    warnings: list[str] = []
    failed_categories: list[str] = []

    for cat in categories:
        # Cooperative cancel between categories.
        if progress is not None:
            try:
                if progress.cancelled():
                    warnings.insert(0, "Extraction cancelled — partial results shown.")
                    break
                progress.set_phase(f"Extracting {_category_label(cat)}")
            except Exception:  # noqa: BLE001
                pass

        try:
            prompt = template.format(
                category_label=_category_label(cat),
                suggested_fields=_category_suggested_fields(cat),
                raw_text=text,
            )
        except (KeyError, ValueError):
            prompt = _FALLBACK_CONFIG["per_category_prompt_template"].format(
                category_label=_category_label(cat),
                suggested_fields=_category_suggested_fields(cat),
                raw_text=text,
            )

        try:
            result = await asyncio.wait_for(
                agent.process_task(prompt, model_tier=tier),
                timeout=timeout_seconds,
            )
        except TimeoutError:
            log.warning("career-cv-import: per-category '%s' timed out", cat)
            failed_categories.append(cat)
            if progress is not None:
                try:
                    progress.tick()
                except Exception:  # noqa: BLE001
                    pass
            continue
        except Exception:  # noqa: BLE001
            log.debug("career-cv-import: per-category '%s' raised", cat, exc_info=True)
            failed_categories.append(cat)
            if progress is not None:
                try:
                    progress.tick()
                except Exception:  # noqa: BLE001
                    pass
            continue

        arr = _parse_llm_json_array(result if isinstance(result, str) else "")
        if arr is None:
            log.warning(
                "career-cv-import: per-category '%s' output not parseable as array",
                cat,
            )
            failed_categories.append(cat)
        else:
            coerced = _coerce_category_items(cat, arr, max_items=max_per_cat)
            if coerced:
                items[cat] = coerced

        if progress is not None:
            try:
                progress.tick()
            except Exception:  # noqa: BLE001
                pass

    if failed_categories:
        warnings.append(
            "Some sections could not be parsed and were skipped: "
            + ", ".join(_category_label(c) for c in failed_categories)
            + ". You can retry to attempt them again."
        )

    # Whole-extraction failure: nothing parsed AND at least one category was
    # attempted + failed → surface a reason so the UI shows an error state.
    reason = ""
    if not items and failed_categories:
        reason = "llm_unparseable"

    return CVImportResult(
        items=items,
        reason=reason,
        warnings=warnings,
        raw_text_length=raw_len,
        truncated=truncated,
    )


# ════════════════════════════════════════════════════════════════════════════
# DETERMINISTIC STRUCTURE PARSER  (the DEFAULT extraction path)
# ════════════════════════════════════════════════════════════════════════════
#
# A professional CV is a STRUCTURED document: the DOCX paragraph styles
# (``Heading 1`` = section, ``List Bullet`` = item, ``Heading 3`` = project,
# ``Heading 2`` = employer) already mark every item boundary AND every date.
# The LLM-blob approach flattened that structure away and asked the model to
# re-derive it — which under-extracted (a 94-project portfolio became 5) and
# dropped dates. This parser walks the structure directly: complete (every
# item captured), deterministic (same input → same output), professional
# (dates parsed from the document's own text). No LLM in the extraction path.
#
# DOCX → style-driven walk (the gold path; styles ARE the structure).
# PDF / TXT / MD → heuristic structural walk over plain lines (section-header
# detection + bullet detection + date regex) — deterministic, captures most
# structured text CVs even without style metadata.

# Date primitives. CVs use en-dash (U+2013), em-dash (U+2014), or hyphen.
# NOTE: keep the bare char set separate from the wrapped class so we can embed
# the chars inside a LARGER class (``[…:,]``) without a nested-set FutureWarning.
_DASH_CHARS = r"–—\-"
_DASH = rf"[{_DASH_CHARS}]"
_YEAR = r"\d{4}(?:[-/.]\d{1,2})?"                       # 2010 or 2010-03
_END_TOKEN = rf"present|ongoing|current|now|{_YEAR}"

# Leading "YYYY–YYYY" / "YYYY–present" range (Employment/Education/Course bullets).
_LEADING_RANGE_RE = re.compile(
    rf"^\s*\(?\s*({_YEAR})\s*{_DASH}\s*({_END_TOKEN})\s*\)?",
    re.IGNORECASE,
)
# Leading single "YYYY" (course bullets like "2024 – Vattenfall, …").
_LEADING_SINGLE_RE = re.compile(
    rf"^\s*\(?\s*({_YEAR})\s*\)?(?=\s*(?:{_DASH}|,|:|\)|$))",
    re.IGNORECASE,
)
# Leading "since YYYY".
_LEADING_SINCE_RE = re.compile(rf"^\s*\(?\s*since\s+({_YEAR})\s*\)?", re.IGNORECASE)
# Trailing "(YYYY–present)" / "(YYYY–YYYY)" (project headings + memberships).
_TRAILING_RANGE_RE = re.compile(
    rf"\s*\(\s*({_YEAR})\s*{_DASH}\s*({_END_TOKEN})\s*\)\s*$",
    re.IGNORECASE,
)
# Trailing "(since YYYY)" (licenses).
_TRAILING_SINCE_RE = re.compile(rf"\s*\(\s*since\s+({_YEAR})\s*\)\s*$", re.IGNORECASE)
# Trailing "(YYYY)" single year.
_TRAILING_SINGLE_RE = re.compile(rf"\s*\(\s*({_YEAR})\s*\)\s*$")
# A leading separator left after stripping a date (" – ", ", ", ": ").
_LEADING_SEP_RE = re.compile(rf"^\s*[{_DASH_CHARS}:,]\s*")

_PRESENT_TOKENS = {"present", "ongoing", "current", "now"}  # arch:deterministic — date-end vocabulary for open-ended ranges (parsing primitive, not strategy)

# Leading bullet glyphs / whitespace to strip from a raw item line.
_BULLET_LSTRIP_RE = re.compile(r"^[\s•·▪◦‣⁃*–—\-]+")


def _norm_year(token: str) -> str:
    """Normalise a captured date token. ``present``/``ongoing``/… → 'present'."""
    t = (token or "").strip().lower()
    if t in _PRESENT_TOKENS:
        return "present"
    return token.strip()


def _date_frontmatter(start: str, end: str) -> dict[str, Any]:
    """Build the date frontmatter block from a parsed (start, end) pair.

    Always includes ``date_text`` (human display) + ``start_date``; includes
    ``end_date`` + ``current`` only when an end is known. Never fabricates.

    Preserves the user's own end word in ``date_text`` (so a CV that says
    "2025–ongoing" displays "2025–ongoing", not a canonicalised "present"),
    while ``current=True`` flags the open-ended range for any consumer that
    keys on it.
    """
    start = (start or "").strip()
    raw_end = (end or "").strip()
    fm: dict[str, Any] = {}
    if not start:
        return fm
    fm["start_date"] = start
    if raw_end:
        if raw_end.lower() in _PRESENT_TOKENS:
            fm["current"] = True
            fm["date_text"] = f"{start}–{raw_end}"  # keep the user's word
        else:
            fm["end_date"] = raw_end
            fm["date_text"] = (start if start == raw_end else f"{start}–{raw_end}")
    else:
        fm["date_text"] = start
    return fm


def _extract_date_and_title(text: str) -> tuple[str, dict[str, Any]]:
    """Split a CV item line into ``(title_text, date_frontmatter)``.

    Tries, in order: leading range, leading single year, leading "since",
    trailing parens range, trailing "since", trailing single year. Strips the
    matched date + any orphan separator. Returns the whole text + empty dict
    when no date is present (NEVER fabricates a date). Deterministic.
    """
    s = (text or "").strip()
    if not s:
        return ("", {})

    # ── Leading forms (bullets in Employment / Education / Courses) ──
    m = _LEADING_RANGE_RE.match(s)
    if m:
        fm = _date_frontmatter(m.group(1), m.group(2))
        rest = _LEADING_SEP_RE.sub("", s[m.end():]).strip()
        return (rest or s, fm)
    m = _LEADING_SINCE_RE.match(s)
    if m:
        fm = _date_frontmatter(m.group(1), "present")
        rest = _LEADING_SEP_RE.sub("", s[m.end():]).strip()
        return (rest or s, fm)
    m = _LEADING_SINGLE_RE.match(s)
    if m:
        fm = _date_frontmatter(m.group(1), "")
        rest = _LEADING_SEP_RE.sub("", s[m.end():]).strip()
        return (rest or s, fm)

    # ── Trailing forms (project headings, memberships, licenses) ──
    m = _TRAILING_RANGE_RE.search(s)
    if m:
        fm = _date_frontmatter(m.group(1), m.group(2))
        return (s[: m.start()].strip() or s, fm)
    m = _TRAILING_SINCE_RE.search(s)
    if m:
        fm = _date_frontmatter(m.group(1), "present")
        return (s[: m.start()].strip() or s, fm)
    m = _TRAILING_SINGLE_RE.search(s)
    if m:
        fm = _date_frontmatter(m.group(1), "")
        return (s[: m.start()].strip() or s, fm)

    return (s, {})


def _section_to_category(header: str, aliases: dict[str, list[str]]) -> str | None:
    """Map a section-header string → item category slug, or None.

    Exact (normalised) match first, then longest-substring containment so
    "language skills" resolves to languages (not skills) and "Professional
    Summary (BIO)" resolves to summary. Deterministic.
    """
    norm = " ".join((header or "").lower().split()).strip(" :")
    if not norm:
        return None
    # Exact.
    for cat, al_list in aliases.items():
        for al in al_list:
            if norm == " ".join(str(al).lower().split()).strip(" :"):
                return cat
    # Longest substring containment.
    best: tuple[int, str] | None = None
    for cat, al_list in aliases.items():
        for al in al_list:
            a = " ".join(str(al).lower().split()).strip(" :")
            if a and a in norm and (best is None or len(a) > best[0]):
                best = (len(a), cat)
    return best[1] if best else None


def _is_boilerplate_body(text: str, skip_phrases: list[str]) -> bool:
    """True when a section body is pure boilerplate (no real item)."""
    low = (text or "").strip().lower()
    if not low:
        return True
    return any(p in low for p in skip_phrases)


def _build_item_from_line(
    category: str,
    line: str,
    *,
    skip_phrases: list[str],
) -> ExtractedItem | None:
    """Turn one bullet/line into an ``ExtractedItem`` for ``category``.

    Strips the date into frontmatter; applies a small, SAFE per-category
    refinement (work-experience/education split title vs org on the first
    comma; languages split name vs fluency on the first dash). Everything
    else keeps the full remainder as the title — complete + never mis-split.
    Returns None for empty / boilerplate lines.
    """
    raw = _BULLET_LSTRIP_RE.sub("", (line or "").strip()).strip()
    if not raw or _is_boilerplate_body(raw, skip_phrases):
        return None
    title, fm = _extract_date_and_title(raw)
    title = title.strip()
    if not title:
        return None

    if category == "work-experience" and "," in title:
        # This section is reliably "Role, Company" — safe to split the org out.
        role, org = title.split(",", 1)
        if role.strip() and org.strip():
            fm = {**fm, "organization": org.strip()}
            title = role.strip()
    # NOTE: education is deliberately NOT comma-split. Real CVs mix
    # "Degree, Institution" with "Institution, Faculty, Country" — a
    # first-comma split mis-assigns the institution-first form. Keeping the
    # full line as the title is complete + never wrong (the deterministic
    # rule: mis-splitting is worse than not splitting).
    elif category == "languages":
        m = re.search(_DASH, title)
        if m:
            name = title[: m.start()].strip()
            fluency = title[m.end():].strip()
            if name and fluency:
                fm = {**fm, "fluency": fluency}
                title = name

    return ExtractedItem(category=category, title=title, body="", frontmatter=fm)


def _parse_docx_structured(
    path: Path, cfg: dict[str, Any]
) -> dict[str, list[ExtractedItem]] | None:
    """Style-driven deterministic walk of a DOCX CV.

    Returns ``{category: [ExtractedItem, …]}`` or None when python-docx is
    unavailable / the file won't open (caller falls back to the text path).

    Rules:
    - ``Heading 1`` sets the active section → category via section_aliases.
    - ``List Bullet`` under a non-projects section → one item per bullet.
    - In a *projects* section: ``Heading 2`` = employer (org + its dates),
      ``Heading 3`` = one project (title + trailing date, org from H2),
      following ``Normal`` paragraphs = that project's body.
    """
    try:
        from docx import Document  # type: ignore[import-untyped]
    except ImportError:
        return None
    try:
        doc = Document(str(path))
    except Exception:  # noqa: BLE001
        log.debug("career-cv-import: structured DOCX open failed", exc_info=True)
        return None

    aliases = cfg.get("section_aliases") or _FALLBACK_CONFIG["section_aliases"]
    skip_phrases = [
        str(p).lower() for p in (cfg.get("skip_body_phrases") or _FALLBACK_CONFIG["skip_body_phrases"])
    ]

    items: dict[str, list[ExtractedItem]] = {}
    active_category: str | None = None
    in_projects = False
    current_org = ""
    current_project: ExtractedItem | None = None
    project_body_parts: list[str] = []

    def _flush_project() -> None:
        nonlocal current_project, project_body_parts
        if current_project is not None:
            body = " ".join(p.strip() for p in project_body_parts if p.strip()).strip()
            finished = ExtractedItem(
                category=current_project.category,
                title=current_project.title,
                body=body,
                frontmatter=current_project.frontmatter,
            )
            items.setdefault("projects", []).append(finished)
        current_project = None
        project_body_parts = []

    def _add(item: ExtractedItem | None) -> None:
        # Accumulate ALL items; clamping happens once in parse_cv_structured
        # with a visible warning (never silently drop the long tail).
        if item is None:
            return
        items.setdefault(item.category, []).append(item)

    for para in doc.paragraphs:
        style = (para.style.name if para.style else "") or ""
        text = (para.text or "").strip()
        if not text:
            continue

        if style.startswith("Heading 1") or style == "Title":
            _flush_project()
            cat = _section_to_category(text, aliases)
            active_category = cat
            in_projects = cat == "projects"
            current_org = ""
            continue

        if in_projects:
            if style.startswith("Heading 2"):
                _flush_project()
                org_title, _org_fm = _extract_date_and_title(text)
                current_org = org_title.strip()
                continue
            if style.startswith("Heading 3"):
                _flush_project()
                title, fm = _extract_date_and_title(text)
                if current_org:
                    fm = {**fm, "organization": current_org}
                current_project = ExtractedItem(
                    category="projects", title=title.strip(), body="", frontmatter=fm,
                )
                continue
            # Normal text under a project heading → project body.
            if current_project is not None:
                project_body_parts.append(text)
                continue
            # Normal text before any H3 in the projects section → ignore.
            continue

        # Non-projects sections: List Bullet items are the gold signal.
        if active_category and (style.startswith("List") or style == "List Bullet"):
            _add(_build_item_from_line(active_category, text, skip_phrases=skip_phrases))
            continue
        # A lone summary paragraph (no bullets) under a summary section.
        if active_category == "summary" and style == "Normal":
            if not _is_boilerplate_body(text, skip_phrases):
                _add(ExtractedItem(category="summary", title="Professional Summary", body=text))
                # only the first summary paragraph becomes the item title-body;
                # subsequent paragraphs append to it.
                # (kept simple: one summary item, first paragraph wins.)
                active_category = None  # stop after first summary para
            continue

    _flush_project()
    # Drop empty buckets; clamping is deferred to parse_cv_structured.
    for cat in list(items.keys()):
        if not items[cat]:
            del items[cat]
    return items


def _looks_like_section_header(line: str, aliases: dict[str, list[str]]) -> str | None:
    """Heuristic: is this plain-text line a section header? → category or None.

    Used by the PDF/TXT path where style metadata is absent. An EXACT alias
    match ("Skills", "Employment History") is always a header. Otherwise the
    line must be *header-shaped* — short, no trailing sentence punctuation, no
    comma, ≤ 6 words — so a body SENTENCE that merely contains an alias word
    ("…25 years experience.") is NOT mistaken for a section header.
    """
    s = line.strip()
    if not s or len(s) > 70:
        return None
    if s[0] in "•·▪◦‣⁃-*–—":
        return None
    norm = " ".join(s.lower().split()).strip(" :")
    if not norm:
        return None
    # Exact alias match → definitely a header.
    for cat, al_list in aliases.items():
        for al in al_list:
            if norm == " ".join(str(al).lower().split()).strip(" :"):
                return cat
    # Otherwise require header-shape to avoid sentence false-positives.
    if s.rstrip()[-1:] in ".!?":
        return None
    if "," in s:
        return None
    if len(norm.split()) > 6:
        return None
    return _section_to_category(s, aliases)


_TEXT_BULLET_RE = re.compile(r"^\s*(?:[••–—*]|\d{4}\b)")


def _parse_text_structured(
    text: str, cfg: dict[str, Any]
) -> dict[str, list[ExtractedItem]]:
    """Heuristic deterministic walk of a plain-text / PDF-extracted CV.

    Detects section headers (alias match on short non-bullet lines), then
    treats subsequent bullet-shaped OR date-prefixed lines as items for the
    active section. Less perfect than the DOCX style walk but deterministic
    and captures most structured text CVs. Never fabricates.
    """
    aliases = cfg.get("section_aliases") or _FALLBACK_CONFIG["section_aliases"]
    skip_phrases = [
        str(p).lower() for p in (cfg.get("skip_body_phrases") or _FALLBACK_CONFIG["skip_body_phrases"])
    ]

    items: dict[str, list[ExtractedItem]] = {}
    active: str | None = None
    summary_captured = False

    for raw_line in (text or "").splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        cat = _looks_like_section_header(line, aliases)
        if cat is not None:
            active = cat
            continue
        if not active:
            continue
        if active == "summary":
            if not summary_captured and not _is_boilerplate_body(line, skip_phrases):
                bucket = items.setdefault("summary", [])
                bucket.append(ExtractedItem(
                    category="summary", title="Professional Summary", body=line.strip(),
                ))
                summary_captured = True
            continue
        # An item line: bullet-shaped OR carries a leading/trailing date.
        is_bullet = bool(_TEXT_BULLET_RE.match(line))
        _t, _fm = _extract_date_and_title(line.strip())
        has_date = bool(_fm)
        if not (is_bullet or has_date):
            continue
        item = _build_item_from_line(active, line, skip_phrases=skip_phrases)
        if item is not None:
            items.setdefault(active, []).append(item)

    for cat in list(items.keys()):
        if not items[cat]:
            del items[cat]
    return items


def parse_cv_structured(
    path: Path,
    *,
    skill_loader: SkillLoader | None = None,
) -> CVImportResult:
    """DEFAULT extraction path — deterministic, complete, no LLM.

    Walks the CV's own structure (DOCX paragraph styles, else heuristic text
    structure) to capture EVERY item with its dates. Same input → same output.
    Returns a ``CVImportResult`` (same shape the preview/commit flow already
    consumes). Sub-second; no token budget, no truncation, no under-extraction.

    Failure modes populate ``reason`` (disabled / file_missing /
    unsupported_ext / extract_empty / text_too_short / no_structure_found)
    and return empty items. NEVER raises into the caller.
    """
    cfg = resolve_config(skill_loader)
    if not cfg.get("enabled", True):
        return CVImportResult(items={}, reason="disabled")
    if not isinstance(path, Path) or not path.is_file():
        return CVImportResult(items={}, reason="file_missing")
    ext = path.suffix.lower()
    if ext not in _SUPPORTED_EXTS:
        return CVImportResult(items={}, reason="unsupported_ext")

    items: dict[str, list[ExtractedItem]] | None = None
    raw_len = 0

    if ext in (".docx", ".doc"):
        items = _parse_docx_structured(path, cfg)
        # Measure text length for the response + min-length gate.
        text, _r = extract_text_from_path(path)
        raw_len = len(text)

    if items is None:
        # PDF / TXT / MD, OR DOCX that couldn't open by style → text path.
        text, reason = extract_text_from_path(path)
        if reason:
            return CVImportResult(items={}, reason=reason)
        raw_len = len(text)
        min_chars = int(cfg.get("min_text_chars", 100))
        if raw_len < min_chars:
            return CVImportResult(items={}, reason="text_too_short", raw_text_length=raw_len)
        items = _parse_text_structured(text, cfg)

    if not items:
        return CVImportResult(
            items={}, reason="no_structure_found", raw_text_length=raw_len,
        )

    # ── Single visible clamp (Rule 20: a cap must never silently drop) ──
    max_per_cat = int(cfg.get("max_items_per_category", 200))
    warnings: list[str] = []
    for cat in list(items.keys()):
        n = len(items[cat])
        if n > max_per_cat:
            items[cat] = items[cat][:max_per_cat]
            warnings.append(
                f"{cat}: found {n} items, showing the first {max_per_cat} "
                f"(raise max_items_per_category in the career-cv-import config "
                f"to see them all)."
            )
            log.warning(
                "career-cv-import: clamped %s from %d to %d items.",
                cat, n, max_per_cat,
            )

    total = sum(len(v) for v in items.values())
    log.info(
        "career-cv-import: deterministic parse of %s → %d items across %d categories.",
        path.name, total, len(items),
    )
    return CVImportResult(
        items=items, reason="", warnings=warnings, raw_text_length=raw_len,
    )


__all__ = [
    "ExtractedItem",
    "CVImportResult",
    "extract_text_from_path",
    "parse_cv_to_items",
    "parse_cv_per_category",
    "parse_cv_structured",
    "resolve_config",
    "_classify_parse_failure",
    "_repair_truncated_json",
    "_strip_think_blocks",
    "_parse_llm_json_array",
    "_coerce_category_items",
    "_extract_date_and_title",
    "_section_to_category",
    "_build_item_from_line",
    "_parse_docx_structured",
    "_parse_text_structured",
]
