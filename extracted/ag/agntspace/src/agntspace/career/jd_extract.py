"""Career JD extraction — fetch URLs, parse PDFs/text, LLM-extract structured fields.

Phase 2.5 (2026-05-19 night). Three consumers share one engine:

- ``CareerInboxWatcher``: file drops in ``agntspace-career/inbox/``
  (PDF / .txt / .md / .html → ``ExtractedJob`` → ``CareerService.create_listing``).
- ``POST /api/career/listings/from-url``: user pastes a URL in the UI,
  agent fetches + extracts + creates listing in one call.
- Reserved for a future agent tool (``extract_job_description``).

**Architectural commitments**:

- **Pure functions where possible.** ``fetch_url_text`` and the LLM-driven
  ``extract_job_via_llm`` are testable in isolation — the watcher and the
  route compose them.
- **Strategy in YAML** (Rule 12): every threshold, every prompt token,
  every model tier lives in ``_meta/career-jd-extract/config/extract.yaml``.
  Engine reads via ``SkillLoader.load_skill_config_file`` with a
  deterministic ``_FALLBACK_CONFIG`` tagged ``# arch:deterministic``.
- **URL safety gate** before every outbound fetch — refuses non-HTTP schemes,
  private/loopback IPs, hostname blocklist matches. Same primitive every
  other outbound-fetching surface uses
  (``agntspace.infra.url_safety.classify_url``).
- **THE JD BODY IS THE SOURCE TEXT, VERBATIM — 1:1, NEVER LLM-WRITTEN
  (2026-08-16).** ``ExtractedJob.body`` is always the normalized source
  text as fetched/parsed; the LLM extracts STRUCTURED FIELDS ONLY and its
  output can never replace, trim or "clean up" the description. Before this
  the prompt asked the model to re-emit the whole JD as ``body`` under a
  2000-token output cap — a rewrite that silently truncated long postings
  and could drop requirements. Deterministic: the same page yields the same
  body regardless of model, and a failed/absent LLM still preserves the JD.
- **Anti-fabrication rules** baked into the prompt:
  empty string for unknown fields, NEVER invent a company / role / number
  not present in the source text. Mirrors the
  ``fabrication_detector.py`` invariant for journal/memory/reflection writes.
- **Fail-soft everywhere.** Missing LLM, malformed JSON, network errors,
  unreachable URL, oversized response — all return either ``None`` or an
  empty ``ExtractedJob``. NEVER raises into the caller.
- **Capable tier by default.** Multi-field structured classification with
  cross-field coupling (company ↔ role ↔ location ↔ tech_stack) is the
  exact category the session 2026-04-27 night-3 lesson named as needing
  ≥ capable tier. ``fast`` tier collapses these into junk defaults.

Three architectural rules locked by tests:

1. ``fetch_url_text`` returns ``("", "")`` (not an exception) when the URL
   fails safety classification, exceeds size cap, or the server doesn't
   return ``text/*`` / ``application/pdf``. Caller branches on empty.
2. ``extract_job_via_llm`` returns an empty ``ExtractedJob`` when LLM
   output isn't valid JSON OR is missing the required ``company`` key.
   NEVER raises.
3. ``extract_job_from_path`` handles ``.pdf`` / ``.txt`` / ``.md`` / ``.html``
   uniformly — caller doesn't branch on file type.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agntspace.text.html import normalize_extracted_whitespace

if TYPE_CHECKING:
    from agntspace.agent.agent import Agent
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)


# ── Module-level constants ─────────────────────────────────────────────────

# Deterministic fallback when the YAML config is missing / malformed.
# Each knob mirrors the shipped ``defaults/skills/_meta/career-jd-extract/
# config/extract.yaml``. Marked ``# arch:deterministic`` because these
# are CAPABILITY-SURFACE constants — what the engine structurally can do —
# not strategy. Tuning happens in YAML; the engine survives YAML loss.
_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — engine fallback when YAML missing/broken
    "enabled": True,
    "llm_tier": "capable",
    "llm_max_tokens": 2000,
    "llm_timeout_seconds": 90,
    "fetch_timeout_seconds": 30,
    "max_html_bytes": 4 * 1024 * 1024,   # 4 MB HTML cap — JD pages above this are spam
    "max_text_chars": 80_000,             # truncate text fed to LLM
    "min_text_chars": 100,                # below this, refuse to call LLM
    "user_agent": (
        "Mozilla/5.0 (compatible; AgntSpace/1.0; +https://agntspace.com/bot)"
    ),
    "prompt_template": (
        "You are extracting structured fields from a job description. "
        "Return a SINGLE JSON object with the keys:\n"
        '  "company"      (string — the hiring organization\'s name)\n'
        '  "role"         (string — the job title / position)\n'
        '  "location"     (string — city / region / country / "Remote")\n'
        '  "salary_range" (string — as published; empty if not stated)\n'
        '  "deadline"     (string — application deadline in ISO date YYYY-MM-DD if shown; else empty)\n'
        '  "tech_stack"   (list of strings — only technologies LITERALLY named)\n'
        '  "recruiter"    (string — named recruiter / contact if shown; else empty)\n'
        '  "posted_at"    (string — posting date in YYYY-MM-DD if shown; else empty)\n'
        '  "is_job_posting" (boolean — false if the text is NOT one specific job posting: a board index / search page, a login or consent wall, a company page, an expired-job stub)\n\n'
        "STRICT RULES:\n"
        "- NEVER invent fields. If a value is not literally in the source text, return an EMPTY STRING (or empty list).\n"
        "- Do NOT extrapolate, summarize, or guess. Empty is correct when unknown.\n"
        "- Do NOT return the job description text itself — it is stored separately, verbatim.\n"
        "- Output ONLY the JSON object. No preamble, no markdown fences, no commentary.\n\n"
        "Source URL (informational, may be empty):\n{source_url}\n\n"
        "Source text:\n{raw_text}"
    ),
}

# Verbatim readable text below this many chars is not a job posting — a
# consent wall, a redirect stub, a "job no longer available" page. Shared
# floor for the URL scrape (``scrape_listing_page``); the LLM gate has its
# own ``min_text_chars``. Overridable via ``scrape_min_text_chars`` in YAML.
_DEFAULT_SCRAPE_MIN_CHARS = 100  # arch:deterministic — structural floor, tunable via YAML

# Which part of a fetched page IS the posting. Tried in this order, first
# container with ≥ scrape_min_text_chars of readable text wins; nothing
# matching → the whole page. Engine fallback for the YAML `content_selectors`
# list (the shipped one is the strategy; this keeps imports working with a
# broken YAML). Simple-selector grammar — see agntspace.text.html.
_FALLBACK_CONTENT_SELECTORS: tuple[str, ...] = (  # arch:deterministic — engine fallback for YAML content_selectors
    "[itemprop=description]",
    "article",
    "main",
    "[role=main]",
)

# Supported file extensions for ``extract_job_from_path``.
# Marked ``arch:deterministic`` because it's the capability surface of the
# extractor — adding a new extension means writing a new branch.
_SUPPORTED_EXTS: frozenset[str] = frozenset({  # arch:deterministic — file-type capability surface
    ".pdf", ".txt", ".md", ".html", ".htm",
})

# Regex for finding a URL in a .txt drop. Matches http(s):// at start of any
# line (after optional whitespace). Anchored to first URL only — multi-URL
# files unusual for JDs.
_URL_IN_TEXT_RE = re.compile(  # arch:deterministic — URL discovery in .txt drops
    r"(?:^|\s)(https?://[^\s<>'\"]+)", re.MULTILINE,
)


# ── Data class ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ExtractedJob:
    """Structured fields extracted from a JD source. All fields default empty.

    Empty fields are the CORRECT representation of "not stated" — never a
    placeholder. Caller is responsible for deciding whether enough fields
    are populated to proceed (typically ``company`` AND ``role`` non-empty
    is the minimum to create a listing).
    """
    company: str = ""
    role: str = ""
    location: str = ""
    salary_range: str = ""
    deadline: str = ""
    tech_stack: list[str] = field(default_factory=list)
    body: str = ""
    posted_at: str = ""
    recruiter: str = ""
    source_url: str = ""
    # The model's judgement of whether the source text IS one job posting.
    # Defaults True (absent = not contradicted); only an explicit ``false``
    # from the model turns it off. Callers use it to explain "the page you
    # gave me is a board index / login page" instead of a bare "no fields".
    is_job_posting: bool = True

    @property
    def has_minimum_fields(self) -> bool:
        """True iff company AND role are both non-empty — the minimum to
        create a listing. Other fields are optional.
        """
        return bool(self.company.strip() and self.role.strip())

    def to_listing_kwargs(self) -> dict[str, Any]:
        """Convert to the kwargs shape ``CareerService.create_listing`` expects.

        Returns a dict ready to splat: ``svc.create_listing(**job.to_listing_kwargs())``.
        Empty ``tech_stack`` lists are passed as ``[]`` (the service's
        ``normalize_tech_stack`` handles it).
        """
        return {
            "company": self.company,
            "role": self.role,
            "url": self.source_url,
            "raw_jd_text": self.body,
            "status": "saved",
            "source": "imported",
            "location": self.location,
            "salary_range": self.salary_range,
            "deadline": self.deadline,
            "tech_stack": list(self.tech_stack),
            "recruiter": self.recruiter,
            "posted_at": self.posted_at,
        }


# ── Config loader ──────────────────────────────────────────────────────────

def resolve_config(skill_loader: SkillLoader | None) -> dict[str, Any]:
    """Load the ``career-jd-extract`` YAML config with deterministic fallback.

    Returns the merged config (fallback ∪ YAML, YAML wins). Missing /
    malformed YAML → fallback verbatim. Never raises.
    """
    if skill_loader is None:
        return dict(_FALLBACK_CONFIG)
    try:
        cfg = skill_loader.load_skill_config_file(
            "career-jd-extract", "extract.yaml",
        )
    except Exception:
        log.debug("career-jd-extract: YAML load failed, using fallback", exc_info=True)
        return dict(_FALLBACK_CONFIG)
    if not isinstance(cfg, dict) or not cfg:
        return dict(_FALLBACK_CONFIG)
    merged = dict(_FALLBACK_CONFIG)
    for k, v in cfg.items():
        merged[k] = v
    return merged


# ── URL fetch ──────────────────────────────────────────────────────────────

async def fetch_url_text(
    url: str,
    *,
    cfg: dict[str, Any] | None = None,
    classify_url_fn: Any = None,
) -> tuple[str, str]:
    """Fetch ``url`` and return ``(text, content_type)``.

    - URL is classified for safety BEFORE any network call. Non-HTTP schemes,
      private/loopback IPs, hostname blocklist all return ``("", "")``.
    - Response must be ``text/*`` or ``application/pdf`` — anything else
      returns ``("", "")``.
    - Response > ``max_html_bytes`` returns ``("", "")``.
    - Network errors / timeouts return ``("", "")`` — never raises.

    For ``application/pdf`` responses, the second tuple element is
    ``"application/pdf"`` and the first element is the raw PDF bytes
    decoded as latin-1 (caller passes through to a PDF parser).
    For ``text/html``, returns the raw HTML body (caller strips noise).
    For ``text/plain``, returns the body as-is.

    The ``classify_url_fn`` parameter is the seam for tests — pass a stub
    to avoid loading the real ``url_safety`` module.
    """
    if not isinstance(url, str) or not url.strip():
        return ("", "")
    config = cfg if cfg is not None else _FALLBACK_CONFIG

    # ── 1. URL safety gate ───────────────────────────────────────────────
    try:
        if classify_url_fn is None:
            # RESOLVED variant (§9.20 DNS-rebinding): also blocks a hostname
            # that A-records to a private-side address. It does blocking DNS,
            # so it runs via to_thread — this is an async path.
            from agntspace.infra.url_safety import classify_url_resolved as classify_url
        else:
            classify_url = classify_url_fn  # type: ignore[assignment]
        import asyncio

        verdict = await asyncio.to_thread(
            classify_url,
            url,
            scheme_allowlist=("http", "https"),
            hostname_blocklist=(),
            hostname_allowlist=(),
            block_private_ips=True,
        )
        if not verdict.allowed:
            log.debug("career-jd-extract: URL refused by safety gate: %s (%s)", url, verdict.reason)
            return ("", "")
    except Exception:
        log.debug("career-jd-extract: URL safety classifier failed, refusing", exc_info=True)
        return ("", "")

    # ── 2. Fetch ──────────────────────────────────────────────────────────
    try:
        import httpx
    except ImportError:
        log.warning("career-jd-extract: httpx not installed, cannot fetch URL")
        return ("", "")

    timeout = float(config.get("fetch_timeout_seconds", 30))
    max_bytes = int(config.get("max_html_bytes", 4 * 1024 * 1024))
    user_agent = str(config.get("user_agent", "AgntSpace-JD-Extractor/1.0"))

    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": user_agent},
        ) as client:
            resp = await client.get(url)
    except Exception as exc:
        log.debug("career-jd-extract: fetch failed for %s: %s", url, exc)
        return ("", "")

    if resp.status_code >= 400:
        log.debug("career-jd-extract: HTTP %d for %s", resp.status_code, url)
        return ("", "")

    content_type = resp.headers.get("content-type", "").split(";")[0].strip().lower()
    if not content_type:
        return ("", "")

    is_pdf = content_type == "application/pdf"
    is_text = content_type.startswith("text/")
    if not (is_pdf or is_text):
        log.debug("career-jd-extract: unsupported content-type %r for %s", content_type, url)
        return ("", "")

    body = resp.content
    if len(body) > max_bytes:
        log.debug("career-jd-extract: oversized response %d bytes for %s", len(body), url)
        return ("", "")

    if is_pdf:
        # Return raw bytes; caller routes to PDF parser. latin-1 is byte-safe.
        try:
            return (body.decode("latin-1"), "application/pdf")
        except Exception:
            return ("", "")

    # text/* — decode via response's detected encoding, fallback to utf-8.
    try:
        text = resp.text
    except Exception:
        try:
            text = body.decode("utf-8", errors="replace")
        except Exception:
            return ("", "")
    return (text, content_type)


# ── PDF parsing ────────────────────────────────────────────────────────────

def extract_pdf_text(path_or_bytes: Path | bytes) -> str:
    """Extract plain text from a PDF (file path OR raw bytes).

    Returns empty string on any failure. Uses pdfplumber (already an
    AgntSpace dependency via the kb file-type registry). Never raises.
    """
    try:
        import pdfplumber
    except ImportError:
        log.warning("career-jd-extract: pdfplumber not installed, PDF extraction unavailable")
        return ""

    try:
        if isinstance(path_or_bytes, (bytes, bytearray)):
            import io
            pdf_ctx = pdfplumber.open(io.BytesIO(bytes(path_or_bytes)))
        else:
            pdf_ctx = pdfplumber.open(path_or_bytes)
        with pdf_ctx as pdf:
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
        log.debug("career-jd-extract: PDF parse failed", exc_info=True)
        return ""


# ── Text normalisation ─────────────────────────────────────────────────────

def normalize_to_plain_text(raw: str, content_type: str) -> str:
    """Convert raw text/HTML to clean plain text for the LLM.

    - HTML: stripped via ``agntspace.text.extract_readable_text`` (shared
      with web scraping). Drops script/style/nav/footer subtrees.
    - text/plain or .txt: returned as-is.
    - Empty input: empty string.
    """
    if not raw or not isinstance(raw, str):
        return ""
    if content_type in ("text/html", "text/htm", "application/xhtml+xml") or "html" in content_type:
        try:
            from agntspace.text import extract_readable_text
            return extract_readable_text(raw).strip()
        except Exception:
            log.debug("career-jd-extract: HTML strip failed, returning raw", exc_info=True)
            return raw.strip()
    return raw.strip()


# ── LLM extraction ─────────────────────────────────────────────────────────

def _parse_llm_json(output: str) -> dict[str, Any] | None:
    """Parse LLM output as a JSON object.

    Tolerates markdown fences (```json ... ```) and trailing/leading prose
    (extracts the first complete ``{...}`` object). Returns ``None`` on
    any failure.
    """
    if not output or not isinstance(output, str):
        return None
    # Strip code fences if present.
    cleaned = output.strip()
    if cleaned.startswith("```"):
        # Drop opening fence (```json or ```) and closing fence.
        lines = cleaned.splitlines()
        if len(lines) >= 2:
            # Drop first line; drop trailing ``` lines.
            inner = "\n".join(lines[1:])
            if inner.rstrip().endswith("```"):
                inner = inner.rstrip()[:-3].rstrip()
            cleaned = inner.strip()
    # Find first { and matching }.
    start = cleaned.find("{")
    if start < 0:
        return None
    # Walk forward tracking brace depth.
    depth = 0
    end = -1
    for i in range(start, len(cleaned)):
        c = cleaned[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        return None
    try:
        parsed = json.loads(cleaned[start:end])
    except Exception:
        return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def _coerce_extracted_job(
    parsed: dict[str, Any], source_url: str = "", *, body: str | None = None,
) -> ExtractedJob:
    """Build an ``ExtractedJob`` from a parsed JSON dict, with defensive coercion.

    Every field defaults empty. Non-string scalars are coerced to string;
    ``tech_stack`` is coerced to list of strings (drops non-strings).

    ``body`` — when given (the normal path: ``extract_job_via_llm`` passes
    the source text) it is used VERBATIM and any ``body`` key in ``parsed``
    is ignored: the JD text is never the model's to write (1:1 invariant).
    ``None`` keeps the legacy behaviour of reading ``parsed["body"]`` for
    callers that only have model output.
    """
    def _s(key: str) -> str:
        v = parsed.get(key, "")
        if isinstance(v, str):
            return v.strip()
        if v is None:
            return ""
        try:
            return str(v).strip()
        except Exception:
            return ""

    tech_raw = parsed.get("tech_stack", [])
    tech_list: list[str] = []
    if isinstance(tech_raw, list):
        for item in tech_raw:
            if isinstance(item, str) and item.strip():
                tech_list.append(item.strip())

    is_posting_raw = parsed.get("is_job_posting", True)
    if isinstance(is_posting_raw, str):
        is_posting = is_posting_raw.strip().lower() not in {"false", "no", "0"}
    else:
        is_posting = bool(is_posting_raw) if is_posting_raw is not None else True

    return ExtractedJob(
        company=_s("company"),
        role=_s("role"),
        location=_s("location"),
        salary_range=_s("salary_range"),
        deadline=_s("deadline"),
        tech_stack=tech_list,
        body=(body.strip() if body is not None else _s("body")),
        posted_at=_s("posted_at"),
        recruiter=_s("recruiter"),
        source_url=source_url,
        is_job_posting=is_posting,
    )


async def extract_job_via_llm(
    raw_text: str,
    *,
    agent: Agent | None,
    skill_loader: SkillLoader | None = None,
    source_url: str = "",
    cfg: dict[str, Any] | None = None,
) -> ExtractedJob:
    """LLM-extract structured fields from cleaned JD text.

    **``body`` is ALWAYS ``raw_text`` verbatim** — on success AND on every
    failure path below — so a caller that saves the result never loses the
    description because the model was slow, absent or wrong. The LLM
    contributes structured fields only.

    Returns an ``ExtractedJob`` with EMPTY structured fields when:
    - ``raw_text`` shorter than ``min_text_chars``
    - ``agent`` is None
    - LLM call raises / times out
    - LLM output is not valid JSON
    - ``cfg.enabled`` is False (kill switch)

    Truncates ``raw_text`` to ``max_text_chars`` before sending to LLM
    (with a marker so the model knows the content was truncated) — the
    truncation applies to the MODEL INPUT only, never to the stored body.
    """
    config = cfg if cfg is not None else resolve_config(skill_loader)
    verbatim = raw_text.strip() if isinstance(raw_text, str) else ""
    empty = ExtractedJob(source_url=source_url, body=verbatim)
    if not config.get("enabled", True):
        return empty
    if agent is None:
        return empty
    if not verbatim:
        return empty
    min_chars = int(config.get("min_text_chars", 100))
    if len(verbatim) < min_chars:
        return empty

    max_chars = int(config.get("max_text_chars", 80_000))
    text = verbatim
    if len(text) > max_chars:
        text = text[:max_chars] + "\n\n[... truncated ...]"

    template = str(config.get("prompt_template", _FALLBACK_CONFIG["prompt_template"]))
    try:
        prompt = template.format(source_url=source_url or "", raw_text=text)
    except (KeyError, ValueError):
        # Malformed template (bad placeholder) → use fallback.
        prompt = _FALLBACK_CONFIG["prompt_template"].format(
            source_url=source_url or "", raw_text=text,
        )

    tier = str(config.get("llm_tier", "capable"))
    # Honor the YAML timeout — without this, agent.process_task can hang
    # for 10+ minutes on a slow / cold local model (gemma3:27b loading
    # from disk takes minutes; an unreachable Ollama takes the full
    # provider retry chain). The interactive extension path needs hard
    # fail-fast: 90s is enough for a real LLM extraction, 10min is not.
    timeout_seconds = float(config.get("llm_timeout_seconds", 90))
    try:
        result = await asyncio.wait_for(
            agent.process_task(prompt, model_tier=tier),
            timeout=timeout_seconds,
        )
    except TimeoutError:
        log.warning(
            "career-jd-extract: LLM call timed out after %.1fs (tier=%s). "
            "Returning empty extraction. Check Ollama / cloud LLM health.",
            timeout_seconds,
            tier,
        )
        return empty
    except Exception:
        log.debug("career-jd-extract: LLM call failed", exc_info=True)
        return empty
    if not isinstance(result, str) or not result.strip():
        return empty

    parsed = _parse_llm_json(result)
    if parsed is None:
        log.debug("career-jd-extract: LLM output not parseable as JSON: %r", result[:200])
        return empty

    return _coerce_extracted_job(parsed, source_url=source_url, body=verbatim)


# ── Deterministic page scrape (no LLM) ─────────────────────────────────────

@dataclass(frozen=True)
class ScrapedListing:
    """What a listing URL yields BEFORE any model sees it.

    ``text`` is the readable page text verbatim (or the parsed PDF text) —
    the future JD body, 1:1. ``title`` is the document ``<title>`` when the
    backend could read one (drives the deterministic role derivation).
    ``backend`` names what produced the text (``agent-browser`` / ``httpx``
    / ``pdf``); ``error`` is set iff ``text`` is empty and names the reason
    in the scraper's own vocabulary (``bot_wall (httpx)``, ``httpx: HTTP
    403``, ``skipped unsafe URL (...)``, ``agent-browser missing``) so a
    caller can explain the failure honestly (Rule 26) instead of "failed".
    """

    text: str = ""
    title: str = ""
    backend: str = ""
    content_type: str = ""
    error: str = ""
    # Which part of the page became the JD body:
    #   ldjson              — schema.org JobPosting description (structured)
    #   selector:<selector> — the first YAML content selector that matched
    #   page                — the whole readable page (no container found)
    #   pdf                 — parsed PDF text
    extraction: str = ""
    # Deterministic structured fields when the page carried schema.org
    # JobPosting JSON-LD: company, role, location, posted_at, deadline,
    # salary_range, employment_type. Empty dict otherwise. These beat the
    # hostname / <title> heuristics — they are the board's own data.
    structured: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return bool(self.text)


async def scrape_listing_page(
    url: str,
    *,
    cfg: dict[str, Any] | None = None,
) -> ScrapedListing:
    """Fetch a job posting URL and return its readable text 1:1. No LLM.

    Backend: ``integrations.browser.scrape_page_full`` — the same
    agent-browser → httpx (UA rotation, bot-wall detection, TLS posture)
    scraper the wiki Scrape button and research_scrape use, so a job board
    that renders client-side or serves a bot wall to bare httpx gets the
    same treatment here. It runs synchronously, so it goes through
    ``asyncio.to_thread``. Its ``_should_skip_url`` gate applies the
    resolved URL-safety classification before any network call.

    PDF postings: the browser scraper refuses non-HTML content types; on
    that specific error the legacy ``fetch_url_text`` PDF path runs (its
    own safety gate + size cap) and the parsed text is returned with
    ``backend="pdf"``.

    Never raises. Empty ``text`` + ``error`` on every failure.
    """
    if not isinstance(url, str) or not url.strip():
        return ScrapedListing(error="empty_url")
    url = url.strip()
    config = cfg if cfg is not None else _FALLBACK_CONFIG
    try:
        min_len = int(config.get("scrape_min_text_chars", _DEFAULT_SCRAPE_MIN_CHARS))
    except (TypeError, ValueError):
        min_len = _DEFAULT_SCRAPE_MIN_CHARS

    try:
        from agntspace.integrations.browser import scrape_page_full
    except Exception as exc:  # noqa: BLE001 — optional integration
        log.warning("career-jd-extract: browser scraper unavailable: %s", exc)
        return ScrapedListing(error=f"scraper_unavailable: {exc}")

    try:
        outcome = await asyncio.to_thread(scrape_page_full, url, min_len=min_len)
    except Exception as exc:  # noqa: BLE001 — never raise into the caller
        log.warning("career-jd-extract: scrape crashed for %s: %s", url, exc)
        return ScrapedListing(error=f"scrape_crashed: {exc}")

    if outcome.text:
        # The floor is measured on READABLE text — whitespace collapsed —
        # not raw length. A client-rendered board (Matrareach / Workday
        # style) hands httpx a shell page: a title, a nav word or two and
        # hundreds of blank lines. Measured live (2026-08-16): 465 raw chars
        # of which ~60 were text, and it cleared a raw-length floor and got
        # SAVED as a listing with the board's index title as its role.
        # Refusing here routes it to the honest "no readable posting text"
        # answer (extension / paste) instead of a junk record.
        readable = " ".join(outcome.text.split())
        if len(readable) < min_len:
            return ScrapedListing(
                title=outcome.title or "",
                error=(
                    f"extracted {len(readable)} chars of readable text "
                    f"(below min {min_len}) via {outcome.backend}"
                ),
            )
        text, extraction, structured = select_posting_text(
            outcome.html, outcome.text, cfg=config, min_len=min_len,
        )
        return ScrapedListing(
            text=text,
            title=outcome.title or "",
            backend=outcome.backend,
            content_type="text/html",
            extraction=extraction,
            structured=structured,
        )

    err = outcome.error or "no_text"
    # PDF postings: the HTML scraper reports the content type it refused;
    # the legacy fetch path knows how to parse a PDF.
    if "non-HTML content-type" in err and "pdf" in err.lower():
        raw, content_type = await fetch_url_text(url, cfg=config)
        if raw and content_type == "application/pdf":
            text = extract_pdf_text(raw.encode("latin-1"))
            if text and len(" ".join(text.split())) >= min_len:
                return ScrapedListing(
                    text=normalize_extracted_whitespace(text), backend="pdf",
                    content_type=content_type, extraction="pdf",
                )
            return ScrapedListing(error="pdf_no_text", content_type=content_type)
    return ScrapedListing(error=err)


# ── Which part of the page is the posting ─────────────────────────────────

_LDJSON_RE = re.compile(  # arch:deterministic — locates <script type="application/ld+json"> blocks (structural)
    r"<script[^>]+type\s*=\s*[\"']application/ld\+json[\"'][^>]*>(.*?)</script>",
    re.IGNORECASE | re.DOTALL,
)


def _ymd(value: Any) -> str:
    """``2026-08-14T10:00:00Z`` → ``2026-08-14``; anything else → ``""``."""
    if not isinstance(value, str):
        return ""
    m = re.match(r"^\s*(\d{4}-\d{2}-\d{2})", value)
    return m.group(1) if m else ""


def _ld_text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for k in ("name", "@value", "text"):
            if isinstance(value.get(k), str):
                return value[k].strip()
    if isinstance(value, list) and value:
        return _ld_text(value[0])
    return ""


def _ld_location(value: Any) -> str:
    """schema.org Place → "City, Region, Country" (whatever is present)."""
    if isinstance(value, list):
        parts = [_ld_location(v) for v in value]
        return "; ".join(p for p in parts if p)
    if isinstance(value, dict):
        addr = value.get("address")
        if isinstance(addr, dict):
            bits = [
                _ld_text(addr.get(k))
                for k in ("addressLocality", "addressRegion", "addressCountry")
            ]
            joined = ", ".join(b for b in bits if b)
            if joined:
                return joined
        return _ld_text(value.get("name")) or _ld_text(addr)
    return _ld_text(value)


def _ld_salary(value: Any) -> str:
    """schema.org MonetaryAmount → "min–max CUR / unit" as published."""
    if not isinstance(value, dict):
        return ""
    cur = _ld_text(value.get("currency"))
    v = value.get("value")
    if isinstance(v, dict):
        lo, hi, single = v.get("minValue"), v.get("maxValue"), v.get("value")
        unit = _ld_text(v.get("unitText"))
        if lo is not None and hi is not None:
            amount = f"{lo}–{hi}"
        elif single is not None:
            amount = str(single)
        else:
            return ""
        return " ".join(x for x in (amount, cur, f"/ {unit.lower()}" if unit else "") if x).strip()
    if isinstance(v, (int, float, str)):
        return " ".join(x for x in (str(v), cur) if x)
    return ""


def extract_jobposting_ldjson(html: str) -> dict[str, str] | None:
    """The page's schema.org ``JobPosting`` (JSON-LD), as flat strings.

    Returns ``None`` when the page carries none. Keys: ``description``
    (readable text of the posting's HTML description — 1:1 with what the
    board published), ``role``, ``company``, ``location``, ``posted_at``,
    ``deadline``, ``salary_range``, ``employment_type``. Deterministic and
    LLM-free: this is the board's own structured copy of the posting, and
    most large boards and ATSs embed one. Never raises.
    """
    if not html:
        return None
    from agntspace.text.html import extract_readable_text

    for raw in _LDJSON_RE.findall(html):
        try:
            data = json.loads(raw.strip())
        except Exception:  # noqa: BLE001 — malformed block, try the next
            continue
        candidates: list[Any] = data if isinstance(data, list) else [data]
        # @graph wrapping is common
        expanded: list[Any] = []
        for c in candidates:
            if isinstance(c, dict) and isinstance(c.get("@graph"), list):
                expanded.extend(c["@graph"])
            else:
                expanded.append(c)
        for item in expanded:
            if not isinstance(item, dict):
                continue
            typ = item.get("@type")
            types = typ if isinstance(typ, list) else [typ]
            if "JobPosting" not in [str(t) for t in types]:
                continue
            desc_html = item.get("description")
            description = ""
            if isinstance(desc_html, str) and desc_html.strip():
                # Descriptions are HTML in the wild (<p>, <ul>) — sometimes
                # escaped once more. Unescape then extract readable text.
                import html as _html

                unescaped = _html.unescape(desc_html)
                description = extract_readable_text(unescaped) if "<" in unescaped else unescaped.strip()
            return {
                "description": description,
                "role": _ld_text(item.get("title")),
                "company": _ld_text(item.get("hiringOrganization")),
                "location": _ld_location(item.get("jobLocation")) or (
                    "Remote" if str(item.get("jobLocationType", "")).upper().endswith("TELECOMMUTE") else ""
                ),
                "posted_at": _ymd(item.get("datePosted")),
                "deadline": _ymd(item.get("validThrough")),
                "salary_range": _ld_salary(item.get("baseSalary")),
                "employment_type": _ld_text(item.get("employmentType")),
            }
    return None


def select_posting_text(
    html: str,
    fallback_text: str,
    *,
    cfg: dict[str, Any] | None = None,
    min_len: int = _DEFAULT_SCRAPE_MIN_CHARS,
) -> tuple[str, str, dict[str, str]]:
    """Pick the posting's OWN text out of a fetched page. No LLM.

    Order (all deterministic, all verbatim):
      1. schema.org JobPosting JSON-LD ``description`` (+ the structured
         fields it carries) when ``cfg.ldjson_jobposting`` is on and the
         page has one with ≥ ``min_len`` readable chars;
      2. the first ``cfg.content_selectors`` container with ≥ ``min_len``
         readable chars (priority order — the YAML lists specific
         job-description containers before ``article`` / ``main``);
      3. ``fallback_text`` (the whole readable page) — whitespace-normalized.

    Returns ``(text, extraction, structured)``. Measured on a LinkedIn
    guest job page (2026-08-16): whole page = 17,523 chars over 5,138 lines
    (cookie banner, sign-in prompts, "similar jobs"); the description
    container = 1,990 chars, 30 lines — the posting, exactly.
    """
    from agntspace.text.html import (
        extract_readable_text_within,
        normalize_extracted_whitespace,
    )

    config = cfg if cfg is not None else _FALLBACK_CONFIG
    floor = max(1, int(min_len))
    if html:
        if config.get("ldjson_jobposting", True):
            ld = extract_jobposting_ldjson(html)
            if ld and len(" ".join(ld["description"].split())) >= floor:
                structured = {k: v for k, v in ld.items() if k != "description" and v}
                return normalize_extracted_whitespace(ld["description"]), "ldjson", structured
        selectors = config.get("content_selectors")
        if not isinstance(selectors, list) or not selectors:
            selectors = list(_FALLBACK_CONTENT_SELECTORS)
        text, matched = extract_readable_text_within(
            html, [str(x) for x in selectors], min_chars=floor,
        )
        if text and matched:
            return text, f"selector:{matched}", {}
    return normalize_extracted_whitespace(fallback_text), "page", {}


# ── Deterministic listing identity (company / role / …) ────────────────────

# Hostname → friendly company name. Known boards where we already know the
# brand. For anything else strip www. + first label and Title-Case.
_HOSTNAME_TO_COMPANY: dict[str, str] = {  # arch:deterministic — known-host mapping
    "linkedin.com": "LinkedIn",
    "indeed.com": "Indeed",
    "glassdoor.com": "Glassdoor",
    "unikresurs.se": "Unik Resurs",
    "matrareach.com": "Matrareach",
    "stackoverflow.com": "Stack Overflow",
    "wellfound.com": "Wellfound",
    "angel.co": "AngelList",
    "ycombinator.com": "Y Combinator",
}


def derive_company_from_url(url: str) -> str:
    """Hostname → friendly company name.

    For known boards (LinkedIn, Indeed, Workday tenants etc.) return the
    canonical brand. For everything else strip ``www.``, take the first
    label, Title-Case it. Conservative — never invents.
    """
    if not url:
        return ""
    from urllib.parse import urlparse

    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return ""
    if not host:
        return ""
    host = host[4:] if host.startswith("www.") else host
    if host in _HOSTNAME_TO_COMPANY:
        return _HOSTNAME_TO_COMPANY[host]
    for known, friendly in _HOSTNAME_TO_COMPANY.items():
        if host.endswith("." + known) or host == known:
            return friendly
    parts = host.split(".")
    common_prefixes = {"cv", "jobs", "careers", "apply", "hire", "work", "job"}
    while len(parts) > 2 and parts[0] in common_prefixes:
        parts = parts[1:]
    label = parts[0] if parts else host
    words = label.replace("-", " ").replace("_", " ").split()
    return " ".join(w.capitalize() for w in words) if words else host


# Common prefixes that prepend the actual title — strip when seen at the
# start so "Ledigt jobb : Senior Engineer" → "Senior Engineer".
_TITLE_PREFIX_STRIP_RE = re.compile(  # arch:deterministic — title-cleanup heuristic
    r"^\s*(ledigt jobb|lediga jobb|job|jobb|stelling|stilling|offerta di lavoro|"
    r"oferta de empleo|offre d.emploi|stellenangebot|jobangebot|career|carriere|"
    r"vacancy|vacature|empleo|emploi|posición|posizione|stillingsbeskrivelse|"
    r"open position|new job|stelle|werk)\s*[:\-–—|]\s*",
    re.IGNORECASE,
)
# Common suffix segments that are board/site chrome, not role — strip from end.
# A plain hyphen splits ONLY with whitespace on both sides: "Co-Founder" is
# one word (measured on a LinkedIn title, 2026-08-16 — the old class split it
# into "Co" + "Founder …"); "Role - Company - Board" still splits.
_TITLE_SUFFIX_SEPS_RE = re.compile(r"\s*[|·•–—]\s*|\s+-\s+")


def derive_role_from_title(page_title: str) -> str:
    """Browser tab title → cleaned role string.

    Common shapes:
      "Ledigt jobb : Senior Engineer | Acme Corp" → "Senior Engineer"
      "Senior Engineer - Acme - LinkedIn" → "Senior Engineer"
      "Acme Corp careers — Senior Engineer" → "Senior Engineer" (split + longest)
      "Untitled" → "(role TBD)"
    Heuristic, not LLM. If the result is clearly garbage (too short, all
    punctuation), returns "(role TBD)" — user can fix in the detail page.
    """
    if not page_title or not page_title.strip():
        return "(role TBD)"
    t = page_title.strip()
    t = _TITLE_PREFIX_STRIP_RE.sub("", t, count=1)
    parts = [p.strip() for p in _TITLE_SUFFIX_SEPS_RE.split(t) if p.strip()]
    if not parts:
        return "(role TBD)"
    while len(parts) > 1:
        last = parts[-1]
        looks_brand = (
            len(last) <= 30 and " " not in last
        ) or last.lower() in {
            "linkedin", "indeed", "glassdoor", "workday", "lever",
            "greenhouse", "ashby", "wellfound", "angel.co", "angellist",
        }
        if looks_brand:
            parts = parts[:-1]
            continue
        break
    role = max(parts, key=len).strip()
    if not role or len(role) < 2:
        return "(role TBD)"
    if len(role) > 140:
        role = role[:140].rstrip()
    return role


def parse_title_with_patterns(
    title: str, patterns: list[str] | tuple[str, ...] | None,
) -> dict[str, str]:
    """Apply YAML ``title_patterns`` (regexes with named groups ``company`` /
    ``role`` / ``location``) to a page title; first match wins.

    Boards render a fixed title shape — LinkedIn: ``"{Company} hiring {Role}
    in {Location} | LinkedIn"`` — which is more reliable than the generic
    split-on-separators heuristic. WHICH shapes exist is strategy and lives
    in ``extract.yaml``; this only runs them. Returns the captured groups
    (stripped, empty groups dropped) or ``{}``. An invalid regex is skipped.
    """
    if not title or not patterns:
        return {}
    for raw in patterns:
        if not isinstance(raw, str) or not raw.strip():
            continue
        try:
            m = re.match(raw, title.strip(), re.IGNORECASE)
        except re.error:
            log.debug("career-jd-extract: invalid title pattern skipped: %r", raw)
            continue
        if not m:
            continue
        out = {k: (v or "").strip() for k, v in m.groupdict().items()}
        out = {k: v for k, v in out.items() if v and k in {"company", "role", "location"}}
        if out:
            return out
    return {}


def derive_listing_fields(
    page: ScrapedListing, url: str, *, cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The deterministic listing identity for a scraped page.

    Order per field: schema.org JobPosting data (the board's own copy of
    the posting) → a YAML ``title_patterns`` match on the page title (the
    board's fixed title shape) → the generic heuristics (hostname → company,
    split-on-separators → role). Returns ``company``, ``role``,
    ``location``, ``posted_at``, ``deadline``, ``salary_range`` (empty when
    unknown) plus ``sources`` naming where each came from, so the caller can
    say what it derived instead of "the page".
    """
    st = page.structured or {}
    config = cfg if cfg is not None else _FALLBACK_CONFIG
    from_title = parse_title_with_patterns(page.title, config.get("title_patterns"))

    if st.get("company"):
        company, company_src = st["company"], "ldjson"
    elif from_title.get("company"):
        company, company_src = from_title["company"], "title_pattern"
    else:
        company, company_src = (derive_company_from_url(url) or "Unknown"), "hostname"

    if st.get("role"):
        role, role_src = st["role"], "ldjson"
    elif from_title.get("role"):
        role, role_src = from_title["role"], "title_pattern"
    else:
        role, role_src = derive_role_from_title(page.title), ("title" if page.title else "none")

    location = st.get("location") or from_title.get("location", "")
    return {
        "company": company,
        "role": role,
        "location": location,
        "posted_at": st.get("posted_at", ""),
        "deadline": st.get("deadline", ""),
        "salary_range": st.get("salary_range", ""),
        "sources": {
            "company": company_src,
            "role": role_src,
            "body": page.extraction or "page",
        },
    }


# ── High-level orchestration ───────────────────────────────────────────────

async def extract_job_from_url(
    url: str,
    *,
    agent: Agent | None,
    skill_loader: SkillLoader | None = None,
) -> ExtractedJob:
    """Fetch ``url`` (robust scraper, see ``scrape_listing_page``) + extract
    structured fields. ``body`` is the page text verbatim.

    Empty ``ExtractedJob(source_url=url)`` returned when the page could not
    be read; an ``ExtractedJob`` with the verbatim body but empty structured
    fields when the LLM failed. Never raises.
    """
    cfg = resolve_config(skill_loader)
    page = await scrape_listing_page(url, cfg=cfg)
    if not page.ok:
        return ExtractedJob(source_url=url)

    return await extract_job_via_llm(
        page.text,
        agent=agent,
        skill_loader=skill_loader,
        source_url=url,
        cfg=cfg,
    )


async def extract_job_from_path(
    path: Path,
    *,
    agent: Agent | None,
    skill_loader: SkillLoader | None = None,
) -> ExtractedJob:
    """Extract structured fields from a local file (``.pdf``, ``.txt``,
    ``.md``, ``.html``).

    For ``.txt`` files: if the file contains exactly one HTTP(S) URL on a
    line by itself (and otherwise short), treats it as a URL-pointer file
    and fetches the URL instead. Otherwise treats the body as raw JD text.

    Returns an empty ``ExtractedJob`` on any failure. Never raises.
    """
    cfg = resolve_config(skill_loader)
    ext = path.suffix.lower()
    if ext not in _SUPPORTED_EXTS:
        return ExtractedJob()

    if ext == ".pdf":
        text = extract_pdf_text(path)
        if not text:
            return ExtractedJob()
        return await extract_job_via_llm(
            text, agent=agent, skill_loader=skill_loader, source_url="", cfg=cfg,
        )

    # .txt / .md / .html / .htm — read body.
    try:
        body = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ExtractedJob()
    if not body.strip():
        return ExtractedJob()

    # URL-pointer detection: short .txt body that's mostly a URL.
    if ext == ".txt" and len(body) < 2000:
        urls = _URL_IN_TEXT_RE.findall(body)
        # Treat as a URL pointer if the whole non-URL content is short.
        non_url = _URL_IN_TEXT_RE.sub("", body).strip()
        if urls and len(non_url) < 200:
            return await extract_job_from_url(
                urls[0], agent=agent, skill_loader=skill_loader,
            )

    # Treat as raw JD text. Strip HTML noise for .html / .htm.
    if ext in (".html", ".htm"):
        text = normalize_to_plain_text(body, "text/html")
    else:
        text = body
    if not text.strip():
        return ExtractedJob()
    return await extract_job_via_llm(
        text, agent=agent, skill_loader=skill_loader, source_url="", cfg=cfg,
    )


__all__ = [
    "ExtractedJob",
    "ScrapedListing",
    "extract_job_from_path",
    "extract_job_from_url",
    "extract_job_via_llm",
    "extract_pdf_text",
    "fetch_url_text",
    "normalize_to_plain_text",
    "derive_company_from_url",
    "derive_listing_fields",
    "derive_role_from_title",
    "extract_jobposting_ldjson",
    "parse_title_with_patterns",
    "resolve_config",
    "scrape_listing_page",
    "select_posting_text",
]
