# <!-- @scry.entry
# id: code.proof-block-validator~deaaf31b
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:callbacks-with-teeth"
#   - "callbacks-with-teeth"
#   - "topic:proof-block"
#   - "proof-block"
#   - "topic:validator"
#   - "validator"
#   - "scope:substrate"
#   - "substrate"
#   - "scope:runtime"
#   - "runtime"
#   - "S1cwt"
#   - "INV-NO-SELF-CERT"
# summary: >
#   S1cwt callback-proof-contract validator — pure data layer that
#   parses + validates the YAML proof block carried in callback
#   message frontmatter and the evidence atoms it contains. Exposes
#   validate_proof_block, validate_evidence_atom, the closed enums
#   (probe_kind / observer / evidence_kind), legacy-callback detection
#   and placeholder helpers, and the no-self-cert predicate that
#   S3cwt's close-gate consumes. Pure data validation only — does NOT
#   run probes (S2cwt), does NOT gate close transitions (S3cwt), does
#   NOT resolve deliverable_id against scry (handled at the gate).
#   Also: proof block validator, S1cwt impl, evidence atom shape,
#   probe_kind enum closed, observer enum closed, evidence_kind enum,
#   INV-NO-SELF-CERT predicate, legacy callback placeholder, working
#   wake only refused, verifier-<track> regex, dispatcher-probe
#   observer, composite reserved v2, FR1 FR2 FR3 FR4 FR5 INV-NO-SELF-
#   CERT INV-PROBE-KIND-ENUM INV-OBSERVER-ENUM, agent/lib/proof_block.
# rationale: >
#   S1cwt freezes the proof-block YAML schema; without a single
#   canonical validator module every consumer (S3cwt close-gate,
#   future verifier dispatch, ad-hoc tooling) would re-implement the
#   schema parse and INV-NO-SELF-CERT predicate, breaking the
#   total-ban invariant the moment one re-implementation drifts.
#   Centralising the validator here lets S3cwt + S2cwt + auditors all
#   call the same code path.
# applies: validating a callback proof block, validating an evidence atom, checking INV-NO-SELF-CERT on a proof block, detecting a legacy callback (no proof key), building a legacy placeholder proof block, implementing the close-gate (S3cwt), authoring a verifier wake that emits evidence atoms, reviewing a callback for schema conformance
# seeded_questions:
#   - "How do I validate a callback proof block?"
#   - "proof block schema validator function call"
#   - "What does INV-NO-SELF-CERT refuse?"
#   - "self-certification ban working-wake only refused"
#   - "What are the valid probe_kind values?"
#   - "probe_kind enum shell https llm-judge composite"
#   - "What are the valid observer values?"
#   - "observer enum working-wake verifier-track dispatcher-probe"
#   - "How is a legacy callback (no proof block) handled?"
#   - "legacy callback placeholder proof block migration"
#   - "What kind-specific fields does each evidence kind need?"
#   - "evidence atom kind command_output live_url_substring artifact_reference judge_verdict"
#   - "How is the agent/lib/proof_block module used?"
#   - "proof_block.py importing validate_proof_block"
# implements:
#   - spec.callback-proof-contract~c2a22945
# @scry.entry.end -->
"""S1cwt callback-proof-contract: proof block + evidence atom validator.

Implements [spec.callback-proof-contract~c2a22945](/agent/specs/spec.callback-proof-contract~c2a22945.md)
end-to-end at the data layer. This module is pure: no I/O, no scry
calls, no probe execution. Consumers (S3cwt close-gate, S2cwt verifier
dispatch, auditors) call into it for schema validation and the
INV-NO-SELF-CERT predicate.

Out of scope for this module:
  - Running shell/https/artifact probes — owned by S2cwt.
  - Closing a deliverable on a passing proof — owned by S3cwt.
  - Resolving `deliverable_id` against the scry graph
    (`INV-DELIVERABLE-REF` is a gate-layer concern; this module
    validates the *shape* of `deliverable_id` only).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

# --------------------------------------------------------------------------
# Closed enums per S1cwt
# --------------------------------------------------------------------------

# probe_kind — per FR2, INV-PROBE-KIND-ENUM (v0.1.1), DR3.
# `composite` is reserved for v2; v0.1.1 implementations MUST reject it.
# `artifact-reference` was removed from this enum in v0.1.1 (INV-PROBE-KIND-ENUM
# amendment). Note: `artifact_reference` as an evidence atom KIND (FR3) is
# unaffected — atoms of that kind remain valid. Only the standalone probe_kind
# value is invalid.
PROBE_KIND_VALUES: tuple[str, ...] = (
    "shell",
    "https",
    "llm-judge",
    "composite",
)
PROBE_KIND_RESERVED: frozenset[str] = frozenset({"composite"})

# observer — per FR4, INV-OBSERVER-ENUM. `working-wake`,
# `verifier-<track>` (track ∈ [a-z0-9-]+), or `dispatcher-probe`.
OBSERVER_WORKING_WAKE: str = "working-wake"
OBSERVER_DISPATCHER_PROBE: str = "dispatcher-probe"
_VERIFIER_OBSERVER_RE: re.Pattern[str] = re.compile(r"^verifier-([a-z0-9-]+)$")

# evidence kind — per FR3.
EVIDENCE_KIND_VALUES: tuple[str, ...] = (
    "command_output",
    "live_url_substring",
    "artifact_reference",
    "judge_verdict",
)

# self_assessment — per FR2.
SELF_ASSESSMENT_VALUES: tuple[str, ...] = ("passes", "fails", "partial")

# judge_verdict.verdict — per FR3.
JUDGE_VERDICT_VALUES: tuple[str, ...] = ("pass", "fail", "unclear")

# Scoped deliverable ID — per spec.deliverable FR2 (cited via
# INV-DELIVERABLE-REF). Shape check only here; resolution is at the gate.
_DELIVERABLE_ID_RE: re.Pattern[str] = re.compile(
    r"^deliverable\.[a-z0-9-]+(?:\.[a-z0-9-]+)*~[0-9a-f]{8}$"
)
_AMBIENT_DELIVERABLE_ID_RE: re.Pattern[str] = re.compile(
    r"^deliverable\.ambient\.[a-z0-9-]+\.\d{4}-W\d{2}~[0-9a-f]{8}$"
)

# ISO 8601 UTC instant. Accepts both ":" and "-" between time digits
# (substrate filename style: `2026-05-21T09-34-50Z` is common).
_ISO_8601_UTC_RE: re.Pattern[str] = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}[:\-]\d{2}[:\-]\d{2}(?:\.\d+)?Z$"
)

# SHA-256 prefix — hex, at least 8 chars per FR3.
_SHA256_PREFIX_RE: re.Pattern[str] = re.compile(r"^[0-9a-f]{8,64}$")

# Required proof-block keys per FR2.
_REQUIRED_PROOF_KEYS: tuple[str, ...] = (
    "deliverable_id",
    "probe_kind",
    "probe_run_at",
    "evidence",
    "self_assessment",
)

# Required evidence-atom common keys per FR3.
_REQUIRED_EVIDENCE_COMMON_KEYS: tuple[str, ...] = (
    "kind",
    "observer",
    "observed_at",
)

# Kind-specific required field sets per FR3.
_KIND_SPECIFIC_FIELDS: dict[str, tuple[str, ...]] = {
    "command_output": ("command", "stdout", "exit_code"),
    "live_url_substring": ("url", "substring", "matched"),
    "artifact_reference": ("path", "content_hash"),
    "judge_verdict": ("verdict", "rationale", "judge_model"),
}

# Mutually exclusive — a `command_output` atom carrying a `verdict`
# field is malformed per FR3 ("MUST NOT carry both a kind-specific
# field set for one kind and a different `kind` value").
_ALL_KIND_SPECIFIC_FIELDS: frozenset[str] = frozenset(
    field
    for fields in _KIND_SPECIFIC_FIELDS.values()
    for field in fields
)


# --------------------------------------------------------------------------
# Validation primitives
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ValidationError:
    """Structured validation error for callbacks-with-teeth.

    `path` is a dotted breadcrumb into the proof block (e.g.
    `"proof.evidence[2].observer"`); `code` is a stable error key the
    close-gate can switch on; `message` is the human-readable detail.
    """

    path: str
    code: str
    message: str


def _err(path: str, code: str, message: str) -> ValidationError:
    return ValidationError(path=path, code=code, message=message)


def _is_str(v: Any) -> bool:
    return isinstance(v, str)


def _is_int(v: Any) -> bool:
    # Reject bool — bool is a subclass of int in Python; we want exit_code
    # to be a true integer.
    return isinstance(v, int) and not isinstance(v, bool)


def _is_bool(v: Any) -> bool:
    return isinstance(v, bool)


def _is_list(v: Any) -> bool:
    return isinstance(v, list)


def _is_mapping(v: Any) -> bool:
    return isinstance(v, dict)


# --------------------------------------------------------------------------
# Observer parsing
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ObserverParse:
    """Result of parsing an `observer` field.

    `kind` is one of `"working-wake"`, `"verifier"`, `"dispatcher-probe"`.
    `verifier_track` is populated iff `kind == "verifier"`.
    """

    kind: str
    verifier_track: str | None


def parse_observer(observer: Any) -> ObserverParse | None:
    """Parse and validate an `observer` enum value per FR4 + INV-OBSERVER-ENUM.

    Returns None when the value is not a conforming string in the
    closed enum.
    """
    if not _is_str(observer):
        return None
    if observer == OBSERVER_WORKING_WAKE:
        return ObserverParse(kind="working-wake", verifier_track=None)
    if observer == OBSERVER_DISPATCHER_PROBE:
        return ObserverParse(kind="dispatcher-probe", verifier_track=None)
    m = _VERIFIER_OBSERVER_RE.match(observer)
    if m is not None:
        return ObserverParse(kind="verifier", verifier_track=m.group(1))
    return None


# --------------------------------------------------------------------------
# Evidence atom validation
# --------------------------------------------------------------------------


def validate_evidence_atom(
    atom: Any,
    *,
    path: str = "evidence",
) -> list[ValidationError]:
    """Validate one evidence atom per FR3 / FR4 / INV-OBSERVER-ENUM.

    Returns a (possibly empty) list of structured errors. The caller
    decides what to do with them — S3cwt rejects close, S2cwt rejects
    persistence, auditors log.
    """
    errors: list[ValidationError] = []

    if not _is_mapping(atom):
        errors.append(
            _err(
                path,
                "evidence.not-mapping",
                "evidence atom MUST be a YAML mapping",
            )
        )
        return errors

    # Common required keys.
    for key in _REQUIRED_EVIDENCE_COMMON_KEYS:
        if key not in atom:
            errors.append(
                _err(
                    f"{path}.{key}",
                    "evidence.missing-required-key",
                    f"evidence atom missing required key '{key}'",
                )
            )

    # kind enum.
    kind = atom.get("kind")
    if "kind" in atom and (not _is_str(kind) or kind not in EVIDENCE_KIND_VALUES):
        errors.append(
            _err(
                f"{path}.kind",
                "evidence.kind-not-in-enum",
                f"evidence kind must be one of {EVIDENCE_KIND_VALUES}; "
                f"got {kind!r}",
            )
        )

    # observer enum (FR4 / INV-OBSERVER-ENUM).
    observer = atom.get("observer")
    if "observer" in atom:
        parsed = parse_observer(observer)
        if parsed is None:
            errors.append(
                _err(
                    f"{path}.observer",
                    "evidence.observer-not-in-enum",
                    f"observer must be 'working-wake', "
                    f"'verifier-<track>' (track [a-z0-9-]+), "
                    f"or 'dispatcher-probe'; got {observer!r}",
                )
            )

    # observed_at ISO 8601.
    observed_at = atom.get("observed_at")
    if "observed_at" in atom and (
        not _is_str(observed_at) or not _ISO_8601_UTC_RE.match(observed_at)
    ):
        errors.append(
            _err(
                f"{path}.observed_at",
                "evidence.observed_at-bad-format",
                f"observed_at must be ISO 8601 UTC; got {observed_at!r}",
            )
        )

    # Kind-specific field presence.
    if _is_str(kind) and kind in _KIND_SPECIFIC_FIELDS:
        for field in _KIND_SPECIFIC_FIELDS[kind]:
            if field not in atom:
                errors.append(
                    _err(
                        f"{path}.{field}",
                        "evidence.missing-kind-specific-field",
                        f"evidence atom of kind {kind!r} missing "
                        f"required field {field!r}",
                    )
                )

        # Per-kind type checks.
        if kind == "command_output":
            command = atom.get("command")
            stdout = atom.get("stdout")
            exit_code = atom.get("exit_code")
            if "command" in atom and not _is_str(command):
                errors.append(
                    _err(
                        f"{path}.command",
                        "evidence.command-not-string",
                        "command must be a string",
                    )
                )
            if "stdout" in atom and not _is_str(stdout):
                errors.append(
                    _err(
                        f"{path}.stdout",
                        "evidence.stdout-not-string",
                        "stdout must be a string (may be empty)",
                    )
                )
            if "exit_code" in atom and not _is_int(exit_code):
                errors.append(
                    _err(
                        f"{path}.exit_code",
                        "evidence.exit_code-not-integer",
                        "exit_code must be an integer",
                    )
                )
        elif kind == "live_url_substring":
            url = atom.get("url")
            substring = atom.get("substring")
            matched = atom.get("matched")
            if "url" in atom and not _is_str(url):
                errors.append(
                    _err(
                        f"{path}.url",
                        "evidence.url-not-string",
                        "url must be a string",
                    )
                )
            if "substring" in atom and not _is_str(substring):
                errors.append(
                    _err(
                        f"{path}.substring",
                        "evidence.substring-not-string",
                        "substring must be a string",
                    )
                )
            if "matched" in atom and not _is_bool(matched):
                errors.append(
                    _err(
                        f"{path}.matched",
                        "evidence.matched-not-bool",
                        "matched must be a boolean",
                    )
                )
        elif kind == "artifact_reference":
            apath = atom.get("path")
            content_hash = atom.get("content_hash")
            if "path" in atom and not _is_str(apath):
                errors.append(
                    _err(
                        f"{path}.path",
                        "evidence.path-not-string",
                        "path must be a string (project-relative)",
                    )
                )
            if "content_hash" in atom and (
                not _is_str(content_hash)
                or not _SHA256_PREFIX_RE.match(content_hash)
            ):
                errors.append(
                    _err(
                        f"{path}.content_hash",
                        "evidence.content_hash-bad-format",
                        "content_hash must be a hex SHA-256 prefix ≥ 8 chars; "
                        f"got {content_hash!r}",
                    )
                )
        elif kind == "judge_verdict":
            verdict = atom.get("verdict")
            rationale = atom.get("rationale")
            judge_model = atom.get("judge_model")
            if "verdict" in atom and (
                not _is_str(verdict) or verdict not in JUDGE_VERDICT_VALUES
            ):
                errors.append(
                    _err(
                        f"{path}.verdict",
                        "evidence.verdict-not-in-enum",
                        f"judge verdict must be in {JUDGE_VERDICT_VALUES}; "
                        f"got {verdict!r}",
                    )
                )
            if "rationale" in atom and (
                not _is_str(rationale) or not rationale.strip()
            ):
                errors.append(
                    _err(
                        f"{path}.rationale",
                        "evidence.rationale-empty",
                        "judge rationale must be a non-empty string",
                    )
                )
            if "judge_model" in atom and not _is_str(judge_model):
                errors.append(
                    _err(
                        f"{path}.judge_model",
                        "evidence.judge_model-not-string",
                        "judge_model must be a string",
                    )
                )

    # FR3 cross-kind exclusion: an atom MUST NOT carry kind-specific
    # fields for a different kind than its declared `kind`. This is
    # the rule that rejects `kind: command_output` carrying a
    # `verdict:` key, etc.
    if _is_str(kind) and kind in _KIND_SPECIFIC_FIELDS:
        own_fields = set(_KIND_SPECIFIC_FIELDS[kind])
        for field_name in atom.keys():
            if (
                field_name in _ALL_KIND_SPECIFIC_FIELDS
                and field_name not in own_fields
            ):
                errors.append(
                    _err(
                        f"{path}.{field_name}",
                        "evidence.cross-kind-field",
                        f"evidence atom of kind {kind!r} MUST NOT carry "
                        f"field {field_name!r} (belongs to a different kind)",
                    )
                )

    return errors


# --------------------------------------------------------------------------
# Proof block validation
# --------------------------------------------------------------------------


def validate_proof_block(proof: Any) -> list[ValidationError]:
    """Validate a proof block against S1cwt FR1–FR4 + INV-PROBE-KIND-ENUM.

    Returns a (possibly empty) list of structured errors. Does NOT
    enforce INV-NO-SELF-CERT — that is the close-gate's predicate;
    callers compose it separately via `evidence_satisfies_no_self_cert`.
    Does NOT enforce INV-DELIVERABLE-REF resolution (scope: shape only;
    resolution is at the gate against scry).
    """
    errors: list[ValidationError] = []

    if not _is_mapping(proof):
        errors.append(
            _err(
                "proof",
                "proof.not-mapping",
                "proof block MUST be a YAML mapping",
            )
        )
        return errors

    # FR2 required keys.
    for key in _REQUIRED_PROOF_KEYS:
        if key not in proof:
            errors.append(
                _err(
                    f"proof.{key}",
                    "proof.missing-required-key",
                    f"proof block missing required key {key!r}",
                )
            )

    # deliverable_id shape check (INV-DELIVERABLE-REF, partial: gate
    # also resolves against scry).
    deliverable_id = proof.get("deliverable_id")
    if "deliverable_id" in proof:
        if not _is_str(deliverable_id):
            errors.append(
                _err(
                    "proof.deliverable_id",
                    "proof.deliverable_id-not-string",
                    "deliverable_id must be a string",
                )
            )
        elif _AMBIENT_DELIVERABLE_ID_RE.match(deliverable_id):
            # Ambient buckets MUST NOT be referenced (parallels
            # INV-3 of spec.deliverable). FR2 + INV-DELIVERABLE-REF.
            errors.append(
                _err(
                    "proof.deliverable_id",
                    "proof.deliverable_id-ambient",
                    "deliverable_id MUST NOT reference an ambient bucket; "
                    "callbacks-with-teeth gates only scoped deliverables",
                )
            )
        elif not _DELIVERABLE_ID_RE.match(deliverable_id):
            errors.append(
                _err(
                    "proof.deliverable_id",
                    "proof.deliverable_id-bad-format",
                    "deliverable_id must match the scoped deliverable "
                    "regex 'deliverable.<slug>~<hex8>'; "
                    f"got {deliverable_id!r}",
                )
            )

    # probe_kind enum (INV-PROBE-KIND-ENUM + DR3 reserved).
    probe_kind = proof.get("probe_kind")
    if "probe_kind" in proof:
        if not _is_str(probe_kind) or probe_kind not in PROBE_KIND_VALUES:
            errors.append(
                _err(
                    "proof.probe_kind",
                    "proof.probe_kind-not-in-enum",
                    f"probe_kind must be one of {PROBE_KIND_VALUES}; "
                    f"got {probe_kind!r}",
                )
            )
        elif probe_kind in PROBE_KIND_RESERVED:
            errors.append(
                _err(
                    "proof.probe_kind",
                    "proof.probe_kind-reserved",
                    f"probe_kind {probe_kind!r} is reserved for a future "
                    "spec revision (DR3); v0.1.0 implementations MUST reject",
                )
            )

    # probe_run_at ISO 8601.
    probe_run_at = proof.get("probe_run_at")
    if "probe_run_at" in proof and (
        not _is_str(probe_run_at)
        or not _ISO_8601_UTC_RE.match(probe_run_at)
    ):
        errors.append(
            _err(
                "proof.probe_run_at",
                "proof.probe_run_at-bad-format",
                f"probe_run_at must be ISO 8601 UTC; got {probe_run_at!r}",
            )
        )

    # self_assessment enum.
    self_assessment = proof.get("self_assessment")
    if "self_assessment" in proof and (
        not _is_str(self_assessment)
        or self_assessment not in SELF_ASSESSMENT_VALUES
    ):
        errors.append(
            _err(
                "proof.self_assessment",
                "proof.self_assessment-not-in-enum",
                f"self_assessment must be in {SELF_ASSESSMENT_VALUES}; "
                f"got {self_assessment!r}",
            )
        )

    # evidence list + per-atom validation (FR3).
    evidence = proof.get("evidence")
    if "evidence" in proof:
        if not _is_list(evidence):
            errors.append(
                _err(
                    "proof.evidence",
                    "proof.evidence-not-list",
                    "evidence must be a YAML list (may be empty)",
                )
            )
        else:
            for i, atom in enumerate(evidence):
                errors.extend(
                    validate_evidence_atom(atom, path=f"proof.evidence[{i}]")
                )

    # notes — optional, must be string if present.
    notes = proof.get("notes")
    if "notes" in proof and not _is_str(notes):
        errors.append(
            _err(
                "proof.notes",
                "proof.notes-not-string",
                "notes must be a string when present",
            )
        )

    return errors


# --------------------------------------------------------------------------
# INV-NO-SELF-CERT predicate (close-gate semantics)
# --------------------------------------------------------------------------


def evidence_satisfies_no_self_cert(evidence: Iterable[Any]) -> bool:
    """Return True iff at least one evidence atom carries an observer
    other than `working-wake`.

    This implements INV-NO-SELF-CERT as a pure predicate over the
    evidence list. The close-gate (S3cwt) MUST consume this predicate
    to refuse self-certifying callbacks. Empty evidence → False
    (trivially zero non-working-wake atoms).
    """
    for atom in evidence:
        if not _is_mapping(atom):
            continue
        parsed = parse_observer(atom.get("observer"))
        if parsed is None:
            continue
        if parsed.kind != "working-wake":
            return True
    return False


# --------------------------------------------------------------------------
# Legacy callback (FR5 / DR4) — no proof block
# --------------------------------------------------------------------------


def is_legacy_callback(frontmatter: Any) -> bool:
    """True iff the callback frontmatter carries no `proof` key.

    Per FR5, such callbacks predate this spec and MUST be treated as
    a legacy placeholder (empty evidence, self_assessment=passes).
    Under INV-NO-SELF-CERT this trivially refuses close.
    """
    if not _is_mapping(frontmatter):
        return True
    return "proof" not in frontmatter


def legacy_placeholder_proof_block(
    callback_at: str,
    *,
    deliverable_id: str | None = None,
) -> dict[str, Any]:
    """Build the canonical legacy placeholder proof block per FR5.

    The placeholder is what the close-gate substitutes when a legacy
    callback (no `proof:` key) is encountered. Its empty `evidence`
    list trivially fails INV-NO-SELF-CERT, so the deliverable remains
    open until a non-working-wake observation lands.
    """
    return {
        "deliverable_id": deliverable_id
        if deliverable_id is not None
        else "<missing-legacy-callback-no-deliverable-ref>",
        "probe_kind": "shell",  # placeholder; never used — gate refuses on INV-NO-SELF-CERT before probe_kind is consulted
        "probe_run_at": callback_at,
        "evidence": [],
        "self_assessment": "passes",
        "notes": (
            "[legacy callback predating spec.callback-proof-contract; "
            "no proof block]"
        ),
    }


# --------------------------------------------------------------------------
# Convenience: validate full callback frontmatter
# --------------------------------------------------------------------------


def validate_callback_frontmatter(
    frontmatter: Any,
) -> tuple[bool, list[ValidationError]]:
    """Validate a full callback frontmatter (S1cwt FR1).

    Returns `(is_legacy, errors)`. A legacy callback (no `proof` key)
    is returned with `is_legacy=True` and an empty error list — the
    close-gate handles the legacy path via the placeholder. A
    non-legacy callback MUST carry `kind: callback` and a conforming
    `proof:` block; FR1 + FR2 + FR3 + FR4 are enforced here.
    """
    if not _is_mapping(frontmatter):
        return False, [
            _err(
                "frontmatter",
                "frontmatter.not-mapping",
                "callback frontmatter MUST be a YAML mapping",
            )
        ]

    if is_legacy_callback(frontmatter):
        return True, []

    errors: list[ValidationError] = []

    # FR1: kind MUST be 'callback' when a proof block is present.
    kind = frontmatter.get("kind")
    if kind != "callback":
        errors.append(
            _err(
                "frontmatter.kind",
                "callback.bad-envelope-kind",
                "callback frontmatter with a proof block MUST carry "
                f"kind: callback; got {kind!r}",
            )
        )

    errors.extend(validate_proof_block(frontmatter.get("proof")))
    return False, errors
