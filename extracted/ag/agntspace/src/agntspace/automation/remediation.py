"""Failure remediation engine — the Rule 26 substrate.

Turns an observed failure signal (a reason code like ``agent_dispatch_timeout``,
or a raw traceback fragment) into two things every failure surface must show:

1. ``cause``    — one plain-language sentence: why this happened.
2. ``remedies`` — what can actually be done, each tagged ``auto`` / ``manual``
   / ``code``.

All strategy — the matching rules, the causes, the remedy text — lives in
``defaults/skills/_meta/failure-remediation/config/catalog.yaml`` (Rule 12).
This module is the deterministic engine: pure functions, no LLM, no network.

The ``auto`` action vocabulary is deliberately **closed**. A remedy naming an
action with no endpoint behind it renders a button that does nothing, which is
worse than showing no button at all — it promises a fix that never arrives. So
``_WIRED_ACTIONS`` is the single source of truth, unknown actions are dropped
at load time with a warning, and widening it requires shipping the endpoint and
the UI handler first.
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass, field
from typing import Any

log = logging.getLogger(__name__)

_SKILL = "failure-remediation"

# Auto-remedy actions that actually have an endpoint + a UI handler behind
# them. Adding one here without shipping both produces a dead button.
#
# Membership means "SOME surface can perform this", not "every surface can".
# `reconcile_tiers` is meaningful on the LLM card and meaningless on a pipeline
# row. Each surface's action mapper returns null for actions it cannot perform,
# so the button is simply not rendered there — the degradation stays "no
# button", never "button that does nothing", which is the property this
# vocabulary exists to protect.
# arch:deterministic — this is a capability inventory, not a policy choice.
_WIRED_ACTIONS: frozenset[str] = frozenset({"retry", "quarantine", "restore", "delete", "open", "cancel", "reconcile_tiers", "open_settings", "replace", "install_browser"})  # arch:deterministic — inventory of actions that HAVE a handler; a capability fact, not a tunable policy. "replace" added 2026-08-12 WITH its endpoint (POST /api/media/transcribe overwrite=true) + MediaPage handler, per the widen-only-after-shipping rule.

_VALID_KINDS: frozenset[str] = frozenset({"auto", "manual", "code"})  # arch:deterministic — schema enum for the catalog parser, structural

# The catch-all rule id. A catalog without it can leave a failure with no
# cause at all, which is the exact silent surface Rule 26 forbids.
_CATCH_ALL_ID = "unknown"

_DEFAULT_CAP_MB = 10
_DEFAULT_MAX_SHOWN = 3


@dataclass(frozen=True)
class Remedy:
    """One thing that can be done about a failure."""

    kind: str
    label: str
    detail: str = ""
    action: str = ""
    # Server i18n keys. Empty means the English label/detail is the text.
    label_key: str = ""
    detail_key: str = ""
    # A `manual` remedy may name WHERE the user does it: an in-app address
    # ("/llm", "/settings#settings-computer") or an https page, rendered as a
    # button beside the step. `href_label` is the button's text. Both empty
    # = a text-only step, as before.
    href: str = ""
    href_label: str = ""
    # A second link for when the first one names a value this row does not
    # have (a proposal fills `{slots}` from its payload). Only the proposal
    # cards resolve it; the row never carries both.
    href_otherwise: str = ""
    href_otherwise_label: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            k: v for k, v in asdict(self).items()
            if v and not k.endswith("_key")
        }


_PROMPT_SIGNAL_MAX = 200  # arch:deterministic — input size bound, matches /remediation/explain


def with_prompt_ref(remedy: dict[str, Any], ref: dict[str, str]) -> dict[str, Any]:
    """Stamp a ``code`` remedy with where it came from in the catalog.

    The UI hands this reference back to ``POST /api/coding-prompt``, which
    rebuilds the prompt from the server's own catalog entry. The page never
    sends the remedy text, so the prompt says exactly what the catalog says.
    Non-code remedies are returned untouched.
    """
    if remedy.get("kind") != "code":
        return remedy
    clean = {k: str(v)[:_PROMPT_SIGNAL_MAX] for k, v in ref.items() if v}
    return {**remedy, "prompt_ref": clean}


@dataclass(frozen=True)
class Remediation:
    """The full user-facing explanation of one failure."""

    rule_id: str
    cause: str
    remedies: tuple[Remedy, ...] = ()
    matched: bool = True
    # The signal the rule was rendered from. Not shown to anyone: it rides on
    # each `code` remedy's `prompt_ref` so the coding-agent prompt can render
    # the same rule again with the same placeholders (`unsupported_type:docx`
    # must come back as ".docx", not "{ext}").
    reason: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "cause": self.cause,
            "remedies": [
                with_prompt_ref(
                    r.as_dict(),
                    {"source": "remediation", "id": self.rule_id, "signal": self.reason},
                )
                for r in self.remedies
            ],
            "matched": self.matched,
        }

    @property
    def needs_code_fix(self) -> bool:
        """True when development work is the only real fix on offer.

        Drives the Rule 21 gap detector — a recurring code-kind failure is a
        capability gap and must reach the user as a proposal.
        """
        return any(r.kind == "code" for r in self.remedies)


# The degraded entry used when the catalog itself cannot be read. Not a
# fallback *strategy* (that would violate Rule 12) — it is an honest error
# state that names its own cause instead of rendering a blank card.
_CATALOG_UNAVAILABLE = Remediation(
    rule_id="catalog_unavailable",
    cause=(
        "The failure-remediation catalog could not be loaded, so no specific "
        "guidance is available. The raw error is shown below."
    ),
    remedies=(
        Remedy(kind="auto", action="retry", label="Retry — many failures are transient"),
        Remedy(
            kind="manual",
            label="Check the failure-remediation skill",
            detail=(
                "Its config/catalog.yaml is missing or unparseable. Restoring "
                "it brings back cause-and-remedy on every failure surface."
            ),
        ),
    ),
    matched=False,
)


@dataclass
class _Rule:
    rule_id: str
    cause: str
    remedies: tuple[Remedy, ...]
    reason_exact: str = ""
    reason_prefix: str = ""
    error_contains: tuple[str, ...] = ()
    # Optional server i18n key for `cause`. The English `cause` stays the
    # fallback so a catalog is readable with no locale files loaded.
    cause_key: str = ""
    # Placeholder names this rule's cause actually uses, precomputed so
    # formatting never has to guess.
    placeholders: frozenset[str] = field(default_factory=frozenset)

    def matches(self, reason: str, error_text: str) -> bool:
        if self.reason_exact and reason == self.reason_exact:
            return True
        if self.reason_prefix and reason.startswith(self.reason_prefix):
            return True
        if self.error_contains:
            haystack = f"{reason}\n{error_text}".lower()
            if any(needle in haystack for needle in self.error_contains):
                return True
        return False


class _SafeFormat(dict):
    """format_map backing that leaves unknown placeholders visible.

    A missing value renders as ``{name}`` rather than raising or silently
    collapsing to an empty string — a half-written sentence is a bug the
    reader can see and report, an invisible gap is not.
    """

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


# A stable error code the page puts in front of the server's sentence
# (ui/src/lib/requestFailure.ts: `${code}: ${message}`).
_LEADING_CODE = re.compile(r"^[a-z][a-z0-9_]*: ")  # arch:deterministic — the page's own signal format
_SERVER_SAID_MAX = 300


def server_sentence(error_text: str) -> str:
    """The server's own reason for refusing a request, ready to quote.

    Drops the error code the page put in front, joins the lines, and cuts
    a long answer. An empty answer says so rather than quoting nothing.
    """
    text = " ".join(str(error_text or "").split())
    text = _LEADING_CODE.sub("", text, count=1)
    if not text:
        return "no reason was given"
    if len(text) > _SERVER_SAID_MAX:
        text = text[: _SERVER_SAID_MAX - 1].rstrip() + "\u2026"
    return text


class RemediationCatalog:
    """Loads the catalog once and answers ``explain()`` from memory.

    Construct with a ``SkillLoader``-shaped object exposing
    ``load_skill_config_file(skill, filename)``. Passing ``None`` yields a
    catalog that always returns the degraded entry — useful in tests and
    honest at runtime.
    """

    def __init__(self, skills: Any | None) -> None:
        self._skills = skills
        self._rules: tuple[_Rule, ...] = ()
        self._limits: dict[str, Any] = {}
        self._loaded = False

    # ------------------------------------------------------------ loading

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        if self._skills is None:
            return
        try:
            raw = self._skills.load_skill_config_file(_SKILL, "catalog.yaml")
        except Exception:
            log.exception("remediation: failed to read catalog.yaml")
            return
        try:
            limits = self._skills.load_skill_config_file(_SKILL, "limits.yaml")
        except Exception:
            limits = None
        if isinstance(limits, dict):
            self._limits = limits

        rules = self._parse(raw)
        if rules is None:
            return
        self._rules = rules

    def _parse(self, raw: Any) -> tuple[_Rule, ...] | None:
        if not isinstance(raw, dict):
            log.error("remediation: catalog.yaml is not a mapping — ignoring")
            return None
        entries = raw.get("rules")
        if not isinstance(entries, list) or not entries:
            log.error("remediation: catalog.yaml has no `rules` list — ignoring")
            return None

        parsed: list[_Rule] = []
        for entry in entries:
            rule = self._parse_rule(entry)
            if rule is not None:
                parsed.append(rule)

        if not any(r.rule_id == _CATCH_ALL_ID for r in parsed):
            # Refusing here is deliberate: a catalog with no catch-all lets an
            # unrecognised failure render with no cause and no options, which
            # is precisely the silent surface this substrate exists to close.
            log.error(
                "remediation: catalog.yaml has no `%s` catch-all rule — "
                "ignoring the whole catalog rather than shipping silent "
                "failure cards",
                _CATCH_ALL_ID,
            )
            return None
        return tuple(parsed)

    def _parse_rule(self, entry: Any) -> _Rule | None:
        if not isinstance(entry, dict):
            return None
        rule_id = str(entry.get("id") or "").strip()
        cause = _collapse(entry.get("cause"))
        if not rule_id or not cause:
            log.warning("remediation: skipping rule with no id or cause: %r", rule_id)
            return None

        match = entry.get("match")
        match = match if isinstance(match, dict) else {}
        contains = match.get("error_contains")
        contains_tuple: tuple[str, ...] = ()
        if isinstance(contains, list):
            contains_tuple = tuple(
                str(c).lower() for c in contains if str(c).strip()
            )

        remedies = self._parse_remedies(entry.get("remedies"), rule_id)
        if not remedies:
            log.warning("remediation: rule %r has no usable remedies", rule_id)

        return _Rule(
            rule_id=rule_id,
            cause=cause,
            remedies=remedies,
            reason_exact=str(match.get("reason_exact") or ""),
            reason_prefix=str(match.get("reason_prefix") or ""),
            error_contains=contains_tuple,
            placeholders=frozenset(re.findall(r"\{(\w+)\}", cause)),
            cause_key=str(entry.get("cause_key") or "").strip(),
        )

    def _parse_remedies(self, raw: Any, rule_id: str) -> tuple[Remedy, ...]:
        if not isinstance(raw, list):
            return ()
        out: list[Remedy] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            kind = str(item.get("kind") or "").strip().lower()
            label = _collapse(item.get("label"))
            if kind not in _VALID_KINDS or not label:
                log.warning(
                    "remediation: rule %r has a remedy with bad kind/label "
                    "(kind=%r) — dropping it",
                    rule_id,
                    kind,
                )
                continue
            action = str(item.get("action") or "").strip()
            if kind == "auto":
                if action not in _WIRED_ACTIONS:
                    # Dropping beats rendering: an auto remedy whose action has
                    # no handler is a button that silently does nothing.
                    log.warning(
                        "remediation: rule %r declares auto action %r which is "
                        "not wired — dropping the remedy. Ship the endpoint and "
                        "add it to _WIRED_ACTIONS first.",
                        rule_id,
                        action,
                    )
                    continue
            else:
                action = ""
            out.append(
                Remedy(
                    kind=kind,
                    label=label,
                    detail=_collapse(item.get("detail")),
                    action=action,
                    label_key=str(item.get("label_key") or "").strip(),
                    detail_key=str(item.get("detail_key") or "").strip(),
                )
            )
        return tuple(out)

    # ------------------------------------------------------------ querying

    @property
    def available(self) -> bool:
        """True when a usable catalog is loaded."""
        self._ensure_loaded()
        return bool(self._rules)

    @property
    def max_remedies_shown(self) -> int:
        self._ensure_loaded()
        try:
            return max(1, int(self._limits.get("max_remedies_shown", _DEFAULT_MAX_SHOWN)))
        except (TypeError, ValueError):
            return _DEFAULT_MAX_SHOWN

    def detector_config(self) -> dict[str, Any]:
        self._ensure_loaded()
        cfg = self._limits.get("detector")
        return dict(cfg) if isinstance(cfg, dict) else {}

    def explain(self, reason: str, error_text: str = "") -> Remediation:
        """Resolve a failure signal to its cause + remedies. Never raises."""
        self._ensure_loaded()
        if not self._rules:
            return _CATALOG_UNAVAILABLE

        # Coerce rather than assume: `annotate_remediation` already passes
        # strings, but `explain` is public and a direct caller handing it a row
        # value that happens to be an int (a status code, a count) would
        # otherwise get an AttributeError out of an explanation engine — the
        # one place that must never itself become a failure to explain.
        reason = str(reason).strip() if reason is not None else ""
        error_text = str(error_text).strip() if error_text is not None else ""

        for rule in self._rules:
            if rule.rule_id == _CATCH_ALL_ID:
                continue
            if rule.matches(reason, error_text):
                return self._render(rule, reason, error_text, matched=True)

        catch_all = next(
            (r for r in self._rules if r.rule_id == _CATCH_ALL_ID), None
        )
        if catch_all is None:  # pragma: no cover — _parse guarantees one
            return _CATALOG_UNAVAILABLE
        return self._render(catch_all, reason, error_text, matched=False)

    def _render(
        self, rule: _Rule, reason: str, error_text: str = "", *, matched: bool
    ) -> Remediation:
        cause = localize_text(rule.cause_key, rule.cause)
        if rule.placeholders or "{" in cause:
            cause = cause.format_map(
                _SafeFormat(self._context(rule, reason, error_text))
            )
        remedies = tuple(
            Remedy(
                kind=r.kind,
                label=self._fill(
                    localize_text(r.label_key, r.label), rule, reason, error_text
                ),
                detail=self._fill(
                    localize_text(r.detail_key, r.detail), rule, reason, error_text
                ),
                action=r.action,
            )
            for r in rule.remedies
        )
        return Remediation(
            rule_id=rule.rule_id,
            cause=cause,
            remedies=remedies,
            matched=matched,
            reason=reason,
        )

    def render_rule(
        self, rule_id: str, reason: str = "", error_text: str = ""
    ) -> Remediation | None:
        """Render one rule by id, or None when the catalog has no such rule.

        The coding-agent prompt uses this to rebuild the explanation a page
        showed, from the reference that rode on its ``code`` remedy. Matching
        is deliberately skipped: the rule was already chosen when the row was
        annotated, and re-matching could pick a different one.
        """
        self._ensure_loaded()
        rule = next((r for r in self._rules if r.rule_id == rule_id), None)
        if rule is None:
            return None
        reason = str(reason or "").strip()
        error_text = str(error_text or "").strip()
        return self._render(
            rule, reason, error_text, matched=rule.rule_id != _CATCH_ALL_ID
        )

    def _fill(
        self, text: str, rule: _Rule, reason: str, error_text: str = ""
    ) -> str:
        if not text or "{" not in text:
            return text
        return text.format_map(
            _SafeFormat(self._context(rule, reason, error_text))
        )

    def _context(
        self, rule: _Rule, reason: str, error_text: str = ""
    ) -> dict[str, str]:
        """Extract the values a cause/label can interpolate.

        Derived from the reason code itself, so the numbers shown are the real
        ones rather than restated constants (Rule 20).
        """
        ctx: dict[str, str] = {
            "cap_mb": str(self._cap_mb()),
            "supported_exts": self._supported_exts(),
        }
        if rule.rule_id.startswith("ffmpeg_"):
            # VID1-01 — the install / update command for THIS operating
            # system, from the video-ingest YAML the resolver reads (one
            # source; never a command typed into the catalog per OS).
            try:
                from agntspace.infra.ffmpeg import install_command

                ctx["ffmpeg_install"] = install_command("install")
                ctx["ffmpeg_update"] = install_command("update")
            except Exception:  # noqa: BLE001 — an explanation engine never fails
                pass
        if rule.reason_prefix and reason.startswith(rule.reason_prefix):
            tail = reason[len(rule.reason_prefix):].strip()
            if rule.reason_prefix == "oversized:":
                try:
                    ctx["size_mb"] = f"{int(tail) / 1024 / 1024:.1f}"
                except (TypeError, ValueError):
                    ctx["size_mb"] = tail or "?"
            elif rule.reason_prefix == "unsupported_type:":
                ctx["ext"] = tail or "this"
            elif rule.reason_prefix == "not_connected:":
                # bots A2 — the integration name rides in the reason code.
                ctx["integration"] = (tail or "this").replace("_", " ")
            elif rule.reason_prefix == "request:http:4":
                # 2026-12-05 — a 4xx refusal: the server's own sentence IS
                # the cause ("A project named Boat already exists"), so it
                # is shown, not hidden in the technical detail.
                ctx["server_said"] = server_sentence(error_text)
        return ctx

    def _cap_mb(self) -> int:
        try:
            return int(self._limits.get("ingest_cap_mb", _DEFAULT_CAP_MB))
        except (TypeError, ValueError):
            return _DEFAULT_CAP_MB

    @staticmethod
    def _supported_exts() -> str:
        """The real accepted-extension list, read from the pipeline itself.

        Never a literal in the catalog. The hand-written copy that used to
        live there had drifted to a stale subset and was telling users that
        formats the watcher accepts — ``.gif`` among them — could not be
        read. A capability claim is a fact about the system, so it gets
        measured, not restated (Rule 16). Degrades to an empty string rather
        than a stale guess if the import ever fails.
        """
        try:
            from agntspace.automation.raw_watcher import supported_extensions

            return " ".join(supported_extensions())
        except Exception:  # pragma: no cover — import cycle / partial install
            log.debug("supported-extension list unavailable", exc_info=True)
            return ""


def _collapse(value: Any) -> str:
    """Normalise YAML folded scalars to a single clean line."""
    if value is None:
        return ""
    return " ".join(str(value).split())


def localize_text(key: str, fallback: str) -> str:
    """Active-locale text for ``key``, or ``fallback`` when it is missing.

    The key itself is never returned. A failure card that shows
    ``media.failure....`` is worse than the English sentence the catalog
    already carries. Locale files are loaded once; a missing key, an
    unloaded locale, or an i18n failure keeps the fallback.
    """
    key = (key or "").strip()
    if not key:
        return fallback
    try:
        from agntspace.infra import i18n

        i18n.init(i18n.get_locale())
        translated = i18n.t(key)
    except Exception:
        log.debug("remediation: i18n lookup failed for %s", key, exc_info=True)
        return fallback
    if not translated or translated == key:
        return fallback
    return translated


# Where a failure signal hides, in priority order. Different producers name the
# same thing differently — the watcher enqueues `retry_reason`, the ingest body
# writes `reason`, parked files carry `reason_code`, the work queue records
# `job_type`. Reading all of them is what stops the "we had the data and looked
# under the wrong key" class of empty explanation.
_DEFAULT_SIGNAL_KEYS: tuple[str, ...] = ("reason_code", "reason", "retry_reason", "skip_reason")  # arch:deterministic — payload key contract shared across producers
_DEFAULT_ERROR_KEYS: tuple[str, ...] = ("last_error", "error", "error_type", "traceback", "message", "reason")  # arch:deterministic — payload key contract shared across producers


def _first_str(row: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = row.get(key)
        if value:
            return str(value)
    return ""


def annotate_remediation(
    rows: list[dict[str, Any]],
    catalog: RemediationCatalog | None,
    *,
    signal_keys: tuple[str, ...] = _DEFAULT_SIGNAL_KEYS,
    error_keys: tuple[str, ...] = _DEFAULT_ERROR_KEYS,
) -> list[dict[str, Any]]:
    """Attach ``cause`` + ``remedies`` to every failure row (Rule 26).

    THE shared entry point — every failure surface annotates through this one
    function so the explanation a user reads on /pipeline, /work-queue and
    /logs for the same underlying error is the same explanation.

    Mutates and returns ``rows`` so callers can use it inline. A row already
    carrying a ``cause`` is left alone, so a producer that knows better than
    the catalog keeps its own explanation.

    ``catalog=None`` leaves rows untouched rather than inventing guidance. The
    absence is visible — the arch guard looks for surfaces with no cause — so
    it degrades loudly at review time rather than silently at runtime.
    """
    if catalog is None or not rows:
        return rows
    for row in rows:
        if not isinstance(row, dict) or row.get("cause"):
            continue
        signal = _first_str(row, signal_keys)
        error_text = _first_str(row, error_keys)
        if not signal and not error_text:
            continue
        try:
            result = catalog.explain(signal, error_text)
        except Exception:
            log.exception("remediation: lookup failed for a row")
            continue
        row["cause"] = result.cause
        row["remedies"] = result.as_dict()["remedies"]
        row["remediation_rule"] = result.rule_id
    return rows


__all__ = [
    "Remediation",
    "RemediationCatalog",
    "Remedy",
    "annotate_remediation",
    "with_prompt_ref",
]
