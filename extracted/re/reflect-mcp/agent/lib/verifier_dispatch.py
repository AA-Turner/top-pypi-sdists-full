# <!-- @scry.entry
# id: code.verifier-dispatch-validator~f9723287
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:callbacks-with-teeth"
#   - "callbacks-with-teeth"
#   - "topic:verifier-dispatch"
#   - "verifier-dispatch"
#   - "topic:verifier-registry"
#   - "verifier-registry"
#   - "topic:paired-verifier"
#   - "paired-verifier"
#   - "topic:cycle-prohibition"
#   - "cycle-prohibition"
#   - "scope:substrate"
#   - "substrate"
#   - "scope:runtime"
#   - "runtime"
#   - "S2cwt"
#   - "INV-VERIFIER-NO-SELF-CERT"
#   - "INV-VERIFIER-REQUIRED"
#   - "INV-VERIFIER-ONE-OUTPUT"
#   - "INV-REGISTRY-UNIQUENESS"
# summary: >
#   S2cwt verifier-dispatch validator — pure data layer for the
#   callbacks-with-teeth runner. Parses + validates the
#   `agent/runtime/verifier-registry.yaml` registry (FR1, DR1),
#   enforces INV-REGISTRY-UNIQUENESS and INV-VERIFIER-NO-SELF-CERT
#   at load time, exposes registry queries (find by family / by
#   working_track / by verifier_track), validates verifier-emitted
#   sibling callback frontmatter shape (FR2, DR2), checks an evidence
#   atom's `observer: verifier-<track>` against the registry
#   (CT-FR6 sub-case 4), enforces the deliverable-open precheck
#   (FR6 + INV-VERIFIER-REQUIRED: opening track must be in some
#   family's working_tracks, MUST NOT be any family's verifier_track,
#   llm-judge acceptance requires non-empty verifier_track), exposes
#   the FR5 inbox-fire-signal predicate for the dispatch-precheck
#   FR1b bolt-on, and exposes mechanical-probe execution helpers for
#   the dispatcher (shell / https per FR3; artifact-reference removed in v0.1.1).
#   Pure validator + helpers — does NOT fire verifier wakes (that's
#   the dispatcher's side of the FR4 / FR5 bolt-on), does NOT close
#   deliverables (S3cwt). Also: verifier registry validator, S2cwt
#   impl, paired-per-family Q4, working/verifier bipartite partition,
#   cycle prohibition structural, sibling callback shape, evidence
#   registration check, deliverable-open precheck, llm-judge cadence
#   3600, dispatcher mechanical probe runner, FR1 FR2 FR3 FR4 FR5
#   FR6 FR7 INV-VERIFIER-NO-SELF-CERT INV-VERIFIER-REQUIRED
#   INV-VERIFIER-ONE-OUTPUT INV-REGISTRY-UNIQUENESS,
#   agent/lib/verifier_dispatch.
# rationale: >
#   S2cwt freezes how verifier observations are produced; without a
#   single canonical module every consumer (S3cwt close-gate, the
#   dispatch-precheck bolt-on, deliverable-open validators) would
#   re-implement registry parsing, cycle-prohibition checks, and the
#   verifier-output sibling shape, breaking the structural bipartite
#   partition the moment one re-implementation drifts. Centralising
#   here lets S3cwt + dispatcher + auditors share one code path.
# applies: loading the verifier registry, validating a verifier sibling callback shape, checking an evidence observer's verifier-<track> against the registry, enforcing the deliverable-open precheck (working_tracks membership, verifier-track exclusion, llm-judge requires verifier), executing dispatcher-run mechanical probes (shell/https), checking the FR5 inbox signal for a verifier track, integrating with the dispatch-precheck FR1b bolt-on
# seeded_questions:
#   - "How do I load the verifier registry?"
#   - "verifier-registry.yaml load validate parse"
#   - "How is INV-VERIFIER-NO-SELF-CERT enforced?"
#   - "verifier cannot self certify structural partition"
#   - "How do I check a deliverable-open against the registry?"
#   - "deliverable open precheck working_tracks verifier_track llm-judge required"
#   - "How do I validate a verifier sibling callback shape?"
#   - "verifier sibling callback frontmatter in_reply_to judge_verdict"
#   - "What is the llm-judge cadence default?"
#   - "llm-judge interval_seconds 3600 default"
#   - "How does the dispatcher run mechanical probes?"
#   - "dispatcher run shell https probe evidence atom"
#   - "How is the FR5 dispatch-precheck FR1b bolt-on integrated?"
#   - "verifier inbox un-verdict-yet callback signal fire promotion"
#   - "Where is agent/lib/verifier_dispatch used?"
#   - "verifier_dispatch.py importing VerifierRegistry"
# implements:
#   - spec.verifier-dispatch~c26771f1
# depends_on:
#   - spec.callback-proof-contract~c2a22945
# @scry.entry.end -->
"""S2cwt verifier-dispatch: registry + sibling-callback + probe helpers.

Implements [spec.verifier-dispatch~c26771f1](/agent/specs/spec.verifier-dispatch~c26771f1.md)
end-to-end at the data layer plus mechanical-probe execution
helpers the dispatcher consumes. This module is pure for the
registry / validation / precheck portion (no I/O beyond reading
the registry file). The probe execution helpers DO perform I/O
(subprocess for shell, urllib for https) — they are isolated
from the validators so auditors and S3cwt can import the
pure-data portion without pulling in subprocess execution.

Out of scope for this module:
  - Firing verifier wakes (the dispatcher's job per FR4 / FR5).
  - Closing a deliverable on aggregated evidence (S3cwt).
  - Resolving deliverable IDs against the scry graph (S3cwt gate).
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import yaml

from agent.lib.proof_block import (
    EVIDENCE_KIND_VALUES,
    JUDGE_VERDICT_VALUES,
    OBSERVER_DISPATCHER_PROBE,
    PROBE_KIND_VALUES,
    ValidationError,
    parse_observer,
    validate_evidence_atom,
    validate_proof_block,
)
from agent.lib.roots import policy_file

# --------------------------------------------------------------------------
# Constants per S2cwt
# --------------------------------------------------------------------------

# FR1 — registry file location (DR1).
DEFAULT_REGISTRY_PATH: str = "agent/runtime/verifier-registry.yaml"

# FR7 — default llm-judge cadence (hourly).
DEFAULT_LLM_JUDGE_INTERVAL_SECONDS: int = 3600

# Family slug regex per FR1.
_FAMILY_SLUG_RE: re.Pattern[str] = re.compile(r"^[a-z0-9-]+$")

# Track-name regex (same shape as family slug — substrate convention).
_TRACK_NAME_RE: re.Pattern[str] = re.compile(r"^[a-z0-9-]+$")

# Mechanical probe kinds (FR3 / DR3). v0.1.1: artifact-reference removed from
# this set. Note: artifact_reference evidence atoms (FR3) remain valid as
# supplementary evidence KIND; only standalone probe_kind dispatch is removed.
MECHANICAL_PROBE_KINDS: frozenset[str] = frozenset(
    {"shell", "https"}
)

# Verifier-wake probe kinds (FR4).
VERIFIER_WAKE_PROBE_KINDS: frozenset[str] = frozenset({"llm-judge"})


def _err(path: str, code: str, message: str) -> ValidationError:
    return ValidationError(path=path, code=code, message=message)


def _is_str(v: Any) -> bool:
    return isinstance(v, str)


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_list(v: Any) -> bool:
    return isinstance(v, list)


def _is_mapping(v: Any) -> bool:
    return isinstance(v, dict)


# --------------------------------------------------------------------------
# Registry dataclasses
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Family:
    """One family entry from the verifier registry per FR1.

    `verifier_track` may be an empty string — a family with no
    verifier registered. Such a family CANNOT open llm-judge
    deliverables (INV-VERIFIER-REQUIRED).
    """

    family: str
    working_tracks: tuple[str, ...]
    verifier_track: str
    notes: str = ""


@dataclass(frozen=True)
class VerifierRegistry:
    """The substrate verifier registry per FR1 + DR1.

    Construct via `load_registry` — direct construction skips the
    invariant checks. `families` is keyed-order; query helpers index
    on family slug / working_track name / verifier_track name.
    """

    families: tuple[Family, ...] = field(default_factory=tuple)

    # -- Query helpers ----------------------------------------------------

    def find_by_family(self, family_slug: str) -> Family | None:
        for f in self.families:
            if f.family == family_slug:
                return f
        return None

    def find_by_working_track(self, track: str) -> Family | None:
        for f in self.families:
            if track in f.working_tracks:
                return f
        return None

    def find_by_verifier_track(self, track: str) -> Family | None:
        for f in self.families:
            if f.verifier_track and f.verifier_track == track:
                return f
        return None

    def is_working_track(self, track: str) -> bool:
        return self.find_by_working_track(track) is not None

    def is_verifier_track(self, track: str) -> bool:
        return self.find_by_verifier_track(track) is not None

    def all_working_tracks(self) -> frozenset[str]:
        return frozenset(t for f in self.families for t in f.working_tracks)

    def all_verifier_tracks(self) -> frozenset[str]:
        return frozenset(
            f.verifier_track for f in self.families if f.verifier_track
        )


# --------------------------------------------------------------------------
# Registry parsing + invariant enforcement
# --------------------------------------------------------------------------


def parse_registry(
    document: Any,
) -> tuple[VerifierRegistry | None, list[ValidationError]]:
    """Parse a loaded YAML document into a `VerifierRegistry`.

    Enforces FR1 shape, INV-REGISTRY-UNIQUENESS, and
    INV-VERIFIER-NO-SELF-CERT (the structural partition). Returns
    `(registry, errors)`. If errors is non-empty, registry is None
    and callers MUST treat the load as failed (FR1 + INV last
    sentence: "MUST be rejected and the prior in-memory registry
    kept").
    """
    errors: list[ValidationError] = []

    if not _is_mapping(document):
        errors.append(
            _err(
                "registry",
                "registry.not-mapping",
                "registry MUST be a YAML mapping with a top-level "
                "'families:' key",
            )
        )
        return None, errors

    if "families" not in document:
        errors.append(
            _err(
                "registry.families",
                "registry.missing-families-key",
                "registry MUST have a top-level 'families' key per FR1",
            )
        )
        return None, errors

    families_raw = document.get("families")
    if not _is_list(families_raw):
        errors.append(
            _err(
                "registry.families",
                "registry.families-not-list",
                "registry 'families' MUST be a list",
            )
        )
        return None, errors

    families: list[Family] = []
    seen_family_slugs: set[str] = set()
    working_track_owner: dict[str, str] = {}  # track → family slug

    for i, entry in enumerate(families_raw):
        entry_path = f"registry.families[{i}]"
        if not _is_mapping(entry):
            errors.append(
                _err(
                    entry_path,
                    "family.not-mapping",
                    "family entry MUST be a YAML mapping",
                )
            )
            continue

        # family slug.
        family_slug = entry.get("family")
        if "family" not in entry:
            errors.append(
                _err(
                    f"{entry_path}.family",
                    "family.missing-slug",
                    "family entry MUST have a 'family' key",
                )
            )
        elif not _is_str(family_slug) or not _FAMILY_SLUG_RE.match(
            family_slug
        ):
            errors.append(
                _err(
                    f"{entry_path}.family",
                    "family.bad-slug",
                    f"family slug must match [a-z0-9-]+; got {family_slug!r}",
                )
            )
        elif family_slug in seen_family_slugs:
            # INV-REGISTRY-UNIQUENESS: family slugs are unique.
            errors.append(
                _err(
                    f"{entry_path}.family",
                    "family.duplicate-slug",
                    f"family slug {family_slug!r} already declared "
                    "earlier in the registry (INV-REGISTRY-UNIQUENESS)",
                )
            )
        else:
            seen_family_slugs.add(family_slug)

        # working_tracks list.
        working_tracks_raw = entry.get("working_tracks")
        working_tracks: list[str] = []
        if "working_tracks" not in entry:
            errors.append(
                _err(
                    f"{entry_path}.working_tracks",
                    "family.missing-working-tracks",
                    "family entry MUST have a 'working_tracks' list",
                )
            )
        elif not _is_list(working_tracks_raw):
            errors.append(
                _err(
                    f"{entry_path}.working_tracks",
                    "family.working-tracks-not-list",
                    "working_tracks MUST be a YAML list of strings",
                )
            )
        elif not working_tracks_raw:
            errors.append(
                _err(
                    f"{entry_path}.working_tracks",
                    "family.working-tracks-empty",
                    "working_tracks MUST contain at least one track name",
                )
            )
        else:
            for j, t in enumerate(working_tracks_raw):
                t_path = f"{entry_path}.working_tracks[{j}]"
                if not _is_str(t) or not _TRACK_NAME_RE.match(t):
                    errors.append(
                        _err(
                            t_path,
                            "family.working-track-bad-name",
                            "working track name must match [a-z0-9-]+; "
                            f"got {t!r}",
                        )
                    )
                    continue
                # INV-REGISTRY-UNIQUENESS: a working track belongs to at most
                # one family.
                prior = working_track_owner.get(t)
                if (
                    prior is not None
                    and _is_str(family_slug)
                    and prior != family_slug
                ):
                    errors.append(
                        _err(
                            t_path,
                            "family.working-track-duplicate",
                            f"working track {t!r} already declared in family "
                            f"{prior!r}; a track MUST belong to at most one "
                            "family (INV-REGISTRY-UNIQUENESS)",
                        )
                    )
                else:
                    if _is_str(family_slug):
                        working_track_owner[t] = family_slug
                    working_tracks.append(t)

        # verifier_track string (may be empty per INV-VERIFIER-REQUIRED gate
        # decision — empty means "no verifier registered for this family,"
        # which is permitted at registry shape and rejected at llm-judge
        # deliverable-open time).
        verifier_track_raw = entry.get("verifier_track")
        verifier_track = ""
        if "verifier_track" not in entry:
            errors.append(
                _err(
                    f"{entry_path}.verifier_track",
                    "family.missing-verifier-track",
                    "family entry MUST have a 'verifier_track' key (may be "
                    "empty string for families without a registered verifier)",
                )
            )
        elif not _is_str(verifier_track_raw):
            errors.append(
                _err(
                    f"{entry_path}.verifier_track",
                    "family.verifier-track-not-string",
                    "verifier_track MUST be a string (may be empty)",
                )
            )
        elif verifier_track_raw and not _TRACK_NAME_RE.match(
            verifier_track_raw
        ):
            errors.append(
                _err(
                    f"{entry_path}.verifier_track",
                    "family.verifier-track-bad-name",
                    "verifier_track must match [a-z0-9-]+; "
                    f"got {verifier_track_raw!r}",
                )
            )
        else:
            verifier_track = verifier_track_raw

        # notes (optional).
        notes_raw = entry.get("notes", "")
        if "notes" in entry and not _is_str(notes_raw):
            errors.append(
                _err(
                    f"{entry_path}.notes",
                    "family.notes-not-string",
                    "notes MUST be a string when present",
                )
            )
            notes_raw = ""

        if _is_str(family_slug) and _FAMILY_SLUG_RE.match(family_slug):
            families.append(
                Family(
                    family=family_slug,
                    working_tracks=tuple(working_tracks),
                    verifier_track=verifier_track,
                    notes=notes_raw,
                )
            )

    # INV-VERIFIER-NO-SELF-CERT — verifier_track partition. A
    # verifier_track MUST NOT appear in ANY family's working_tracks.
    for f in families:
        if not f.verifier_track:
            continue
        for g in families:
            if f.verifier_track in g.working_tracks:
                errors.append(
                    _err(
                        f"registry.families[{families.index(f)}].verifier_track",
                        "registry.verifier-in-working-tracks",
                        f"verifier_track {f.verifier_track!r} of family "
                        f"{f.family!r} also appears in family {g.family!r}'s "
                        "working_tracks list — forbidden by "
                        "INV-VERIFIER-NO-SELF-CERT (the bipartite partition)",
                    )
                )

    if errors:
        return None, errors

    return VerifierRegistry(families=tuple(families)), errors


def load_registry(
    path: str | Path | None = None,
) -> tuple[VerifierRegistry | None, list[ValidationError]]:
    """Load + validate the registry from disk per FR1 + DR1.

    Returns `(registry, errors)`. A missing file is reported as a
    structured error (not a Python exception).
    """
    p = Path(path) if path is not None else policy_file("verifier-registry.yaml")
    if not p.exists():
        return None, [
            _err(
                "registry.path",
                "registry.file-missing",
                f"verifier registry file not found at {p}",
            )
        ]
    try:
        raw = p.read_text(encoding="utf-8")
    except OSError as exc:
        return None, [
            _err(
                "registry.path",
                "registry.read-failed",
                f"failed to read {p}: {exc}",
            )
        ]
    try:
        document = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        return None, [
            _err(
                "registry.yaml",
                "registry.bad-yaml",
                f"failed to parse YAML in {p}: {exc}",
            )
        ]
    return parse_registry(document)


# --------------------------------------------------------------------------
# Deliverable-open precheck (FR6, INV-VERIFIER-NO-SELF-CERT,
# INV-VERIFIER-REQUIRED)
# --------------------------------------------------------------------------


def check_deliverable_open(
    *,
    opening_track: str,
    probe_kind: str | None,
    registry: VerifierRegistry,
) -> list[ValidationError]:
    """Validate that `opening_track` may open a deliverable whose
    acceptance carries `probe_kind` (None = no acceptance probe).

    Implements FR6 (three sub-conditions):
      1. opening_track MUST be a member of some family's working_tracks.
      2. opening_track MUST NOT be the verifier_track of ANY family.
      3. If probe_kind == 'llm-judge', the family MUST have a non-empty
         verifier_track.

    Returns a list of errors (empty list = allowed to open).
    """
    errors: list[ValidationError] = []

    # FR6 sub-2 / INV-VERIFIER-NO-SELF-CERT: opening track is verifier of
    # any family.
    if registry.is_verifier_track(opening_track):
        errors.append(
            _err(
                "deliverable.open.opening_track",
                "deliverable-open.verifier-self-cert",
                f"track {opening_track!r} is the verifier_track of a "
                "registered family — opening an acceptance-bearing "
                "deliverable is forbidden by INV-VERIFIER-NO-SELF-CERT",
            )
        )
        # No point continuing — the cycle prohibition fires first.
        return errors

    # FR6 sub-1: opening track is a working track of some family.
    family = registry.find_by_working_track(opening_track)
    if family is None:
        errors.append(
            _err(
                "deliverable.open.opening_track",
                "deliverable-open.unregistered-working-track",
                f"track {opening_track!r} is not registered as a working "
                "track of any family in the verifier registry — "
                "deliverable.open requires registry membership (FR6)",
            )
        )
        return errors

    # FR6 sub-3 / INV-VERIFIER-REQUIRED: llm-judge acceptance requires a
    # non-empty verifier_track on the family.
    if probe_kind == "llm-judge":
        if not family.verifier_track:
            errors.append(
                _err(
                    "deliverable.open.acceptance.probe_kind",
                    "deliverable-open.verifier-required",
                    f"family {family.family!r} has no registered "
                    "verifier_track — opening a deliverable with "
                    "probe_kind: llm-judge acceptance is forbidden by "
                    "INV-VERIFIER-REQUIRED",
                )
            )

    return errors


# --------------------------------------------------------------------------
# Verifier sibling callback frontmatter validation (FR2, DR2)
# --------------------------------------------------------------------------


def validate_verifier_sibling_callback(
    frontmatter: Any,
    *,
    registry: VerifierRegistry | None = None,
) -> list[ValidationError]:
    """Validate a verifier-emitted sibling callback's frontmatter per FR2.

    Required fields: standard inbox envelope (schema_version, id,
    from, to, at, kind, subject), `in_reply_to` (UUID string),
    and a `proof:` block (S1cwt shape) whose `evidence` list
    contains exactly one atom with `kind: judge_verdict` and
    `observer: verifier-<from>` matching the frontmatter `from`
    field.

    If `registry` is provided, the `from` field MUST resolve to a
    registered verifier_track (otherwise emits a registration-check
    error — the S2cwt-layer registration check moved here per F1).
    """
    errors: list[ValidationError] = []

    if not _is_mapping(frontmatter):
        errors.append(
            _err(
                "verifier-sibling.frontmatter",
                "verifier-sibling.not-mapping",
                "verifier sibling callback frontmatter MUST be a YAML mapping",
            )
        )
        return errors

    # FR2 envelope.
    kind = frontmatter.get("kind")
    if kind != "callback":
        errors.append(
            _err(
                "verifier-sibling.kind",
                "verifier-sibling.bad-envelope-kind",
                "verifier sibling MUST carry kind: callback; "
                f"got {kind!r}",
            )
        )

    from_field = frontmatter.get("from")
    if not _is_str(from_field) or not _TRACK_NAME_RE.match(from_field or ""):
        errors.append(
            _err(
                "verifier-sibling.from",
                "verifier-sibling.from-bad-name",
                f"'from' MUST be a track name matching [a-z0-9-]+; "
                f"got {from_field!r}",
            )
        )

    if "in_reply_to" not in frontmatter:
        errors.append(
            _err(
                "verifier-sibling.in_reply_to",
                "verifier-sibling.missing-in-reply-to",
                "verifier sibling MUST carry 'in_reply_to' naming the "
                "working-wake callback id (FR2 / DR2 / spec.inbox-protocol §3.6)",
            )
        )
    else:
        ir = frontmatter.get("in_reply_to")
        if not _is_str(ir) or not ir.strip():
            errors.append(
                _err(
                    "verifier-sibling.in_reply_to",
                    "verifier-sibling.bad-in-reply-to",
                    "in_reply_to MUST be a non-empty string (UUID per "
                    "spec.inbox-protocol §3.6.1); "
                    f"got {ir!r}",
                )
            )

    # If registry is supplied, the from field must be a registered
    # verifier_track.
    if (
        registry is not None
        and _is_str(from_field)
        and not registry.is_verifier_track(from_field)
    ):
        errors.append(
            _err(
                "verifier-sibling.from",
                "verifier-sibling.unregistered-verifier",
                f"'from': {from_field!r} is not a registered verifier_track "
                "in any family — sibling output requires registration (FR1)",
            )
        )

    # Proof block conformance (S1cwt FR2 + FR3).
    proof = frontmatter.get("proof")
    proof_errors = validate_proof_block(proof)
    errors.extend(proof_errors)

    if _is_mapping(proof):
        # INV-VERIFIER-ONE-OUTPUT: exactly one evidence atom with
        # kind: judge_verdict.
        evidence = proof.get("evidence")
        if _is_list(evidence):
            judge_atoms = [
                a
                for a in evidence
                if _is_mapping(a) and a.get("kind") == "judge_verdict"
            ]
            if len(judge_atoms) == 0:
                errors.append(
                    _err(
                        "verifier-sibling.proof.evidence",
                        "verifier-sibling.no-verdict-atom",
                        "verifier sibling MUST carry exactly one evidence "
                        "atom with kind: judge_verdict (FR2 / "
                        "INV-VERIFIER-ONE-OUTPUT)",
                    )
                )
            elif len(judge_atoms) > 1:
                errors.append(
                    _err(
                        "verifier-sibling.proof.evidence",
                        "verifier-sibling.multiple-verdict-atoms",
                        f"verifier sibling carries {len(judge_atoms)} "
                        "judge_verdict atoms; exactly one required "
                        "(INV-VERIFIER-ONE-OUTPUT)",
                    )
                )
            else:
                verdict_atom = judge_atoms[0]
                obs = parse_observer(verdict_atom.get("observer"))
                if (
                    _is_str(from_field)
                    and obs is not None
                    and obs.kind == "verifier"
                    and obs.verifier_track != from_field
                ):
                    errors.append(
                        _err(
                            "verifier-sibling.proof.evidence[0].observer",
                            "verifier-sibling.observer-mismatches-from",
                            "verdict atom observer "
                            f"'verifier-{obs.verifier_track}' does not "
                            f"match the sibling's 'from' field "
                            f"{from_field!r} (FR2)",
                        )
                    )

    return errors


# --------------------------------------------------------------------------
# Evidence-atom registry check (CT-FR6 sub-case 4 — moved here from S1cwt)
# --------------------------------------------------------------------------


def validate_evidence_atom_against_registry(
    atom: Any,
    registry: VerifierRegistry,
    *,
    path: str = "evidence",
) -> list[ValidationError]:
    """Validate an evidence atom's `observer` against the registry.

    Per CT-FR6 sub-case 4: an atom carrying
    `observer: verifier-<track>` where `<track>` is NOT a registered
    verifier_track in `registry` MUST be rejected. This is the
    S2cwt-layer registration check that S1cwt FR4 defers here.

    Atoms carrying `observer: working-wake` or
    `observer: dispatcher-probe` pass this check trivially —
    registration applies only to verifier-<track> observers.
    """
    errors: list[ValidationError] = []
    if not _is_mapping(atom):
        return errors
    observer = atom.get("observer")
    parsed = parse_observer(observer)
    if parsed is None:
        # Shape error — handled by S1cwt validate_evidence_atom; not
        # this layer's concern.
        return errors
    if parsed.kind != "verifier":
        return errors
    assert parsed.verifier_track is not None
    if not registry.is_verifier_track(parsed.verifier_track):
        errors.append(
            _err(
                f"{path}.observer",
                "evidence.unregistered-verifier-track",
                f"observer 'verifier-{parsed.verifier_track}' names a "
                "track not registered as any family's verifier_track in "
                f"{DEFAULT_REGISTRY_PATH} (S2cwt FR1 registration check)",
            )
        )
    return errors


# --------------------------------------------------------------------------
# Dispatch-precheck FR1b bolt-on signal (FR5)
# --------------------------------------------------------------------------


def callback_message_in_reply_to(frontmatter: Any) -> str | None:
    """Extract the `in_reply_to` field from a callback's frontmatter.

    Returns None when absent or malformed.
    """
    if not _is_mapping(frontmatter):
        return None
    v = frontmatter.get("in_reply_to")
    if _is_str(v) and v.strip():
        return v
    return None


def callback_message_id(frontmatter: Any) -> str | None:
    """Extract the `id` field from a callback's frontmatter."""
    if not _is_mapping(frontmatter):
        return None
    v = frontmatter.get("id")
    if _is_str(v) and v.strip():
        return v
    return None


def callback_message_kind(frontmatter: Any) -> str | None:
    """Extract the `kind` field from a callback's frontmatter."""
    if not _is_mapping(frontmatter):
        return None
    v = frontmatter.get("kind")
    if _is_str(v):
        return v
    return None


def has_un_verdict_yet_callback(
    inbox_frontmatters: Iterable[Any],
) -> bool:
    """Return True iff the inbox contains at least one callback
    message whose `id` is NOT present as the `in_reply_to` of any
    other message in the same inbox.

    This is the FR5 bolt-on signal: a verifier track has a fire-signal
    whenever its inbox carries a callback that has not yet been
    answered with a sibling verdict.
    """
    callbacks: list[tuple[str, Any]] = []
    replies: set[str] = set()
    for fm in inbox_frontmatters:
        if callback_message_kind(fm) != "callback":
            continue
        cid = callback_message_id(fm)
        if cid is not None:
            callbacks.append((cid, fm))
        ir = callback_message_in_reply_to(fm)
        if ir is not None:
            replies.add(ir)
    for cid, fm in callbacks:
        if cid not in replies:
            # An incoming callback that has no reply yet. Skip the
            # ones that are *themselves* replies — those are verdicts.
            if callback_message_in_reply_to(fm) is None:
                return True
    return False


# --------------------------------------------------------------------------
# Dispatcher-run mechanical probes (FR3)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ProbeExecution:
    """Result of executing a mechanical probe per FR3.

    `evidence` is the produced atom (ready for inclusion in a
    sibling callback's proof.evidence list); `self_assessment` is
    `passes` | `fails` | `partial` reflecting the executor's read.
    """

    evidence: dict[str, Any]
    self_assessment: str
    notes: str = ""


def _utc_now_iso() -> str:
    # Avoid importing datetime at module load so probe execution is
    # the only thing that depends on it.
    from datetime import datetime, timezone

    return (
        datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ")
    )


def run_shell_probe(
    *,
    command: str,
    timeout_seconds: int = 60,
) -> ProbeExecution:
    """Execute a shell command and emit a `kind: command_output`
    evidence atom (FR3 shell).

    The dispatcher MUST subject the command to ordinary sandbox /
    permission gates; this function does NOT enforce those — it
    assumes the caller has resolved permission already.
    """
    observed_at = _utc_now_iso()
    stdout = ""
    exit_code = -1
    notes = ""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        stdout = result.stdout
        exit_code = result.returncode
        if result.stderr and not stdout:
            notes = f"stderr: {result.stderr[:512]}"
    except subprocess.TimeoutExpired as exc:
        notes = f"timed out after {timeout_seconds}s"
        exit_code = 124  # GNU coreutils convention
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
    except OSError as exc:
        notes = f"execution failed: {exc}"

    atom: dict[str, Any] = {
        "kind": "command_output",
        "command": command,
        "stdout": stdout,
        "exit_code": exit_code,
        "observer": OBSERVER_DISPATCHER_PROBE,
        "observed_at": observed_at,
    }
    if notes:
        atom["notes"] = notes
    self_assessment = "passes" if exit_code == 0 else "fails"
    return ProbeExecution(
        evidence=atom, self_assessment=self_assessment, notes=notes
    )


def run_https_probe(
    *,
    url: str,
    substring: str,
    timeout_seconds: int = 30,
) -> ProbeExecution:
    """GET `url`, check `substring` against the response body, emit a
    `kind: live_url_substring` evidence atom (FR3 https).
    """
    observed_at = _utc_now_iso()
    matched = False
    notes = ""
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "reflect-dispatcher-probe/0.1"},
        )
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        matched = substring in body
    except urllib.error.HTTPError as exc:
        notes = f"HTTPError {exc.code}: {exc.reason}"
    except urllib.error.URLError as exc:
        notes = f"URLError: {exc.reason}"
    except (TimeoutError, OSError) as exc:
        notes = f"transport error: {exc}"

    atom: dict[str, Any] = {
        "kind": "live_url_substring",
        "url": url,
        "substring": substring,
        "matched": matched,
        "observer": OBSERVER_DISPATCHER_PROBE,
        "observed_at": observed_at,
    }
    if notes:
        atom["notes"] = notes
    self_assessment = "passes" if matched else "fails"
    return ProbeExecution(
        evidence=atom, self_assessment=self_assessment, notes=notes
    )


def is_mechanical_probe_kind(probe_kind: str) -> bool:
    """True iff `probe_kind` is dispatcher-run (FR3 / DR3)."""
    return probe_kind in MECHANICAL_PROBE_KINDS


def requires_verifier_wake(probe_kind: str) -> bool:
    """True iff `probe_kind` requires a registered verifier sibling
    (FR4 / DR3). `composite` is reserved per S1cwt DR3 and v0.1.0
    rejects it; this function returns False for composite — the
    rejection happens at S1cwt validation, not here.
    """
    return probe_kind in VERIFIER_WAKE_PROBE_KINDS


__all__ = [
    "DEFAULT_REGISTRY_PATH",
    "DEFAULT_LLM_JUDGE_INTERVAL_SECONDS",
    "MECHANICAL_PROBE_KINDS",
    "VERIFIER_WAKE_PROBE_KINDS",
    "Family",
    "VerifierRegistry",
    "ProbeExecution",
    "parse_registry",
    "load_registry",
    "check_deliverable_open",
    "validate_verifier_sibling_callback",
    "validate_evidence_atom_against_registry",
    "callback_message_in_reply_to",
    "callback_message_id",
    "callback_message_kind",
    "has_un_verdict_yet_callback",
    "run_shell_probe",
    "run_https_probe",
    "is_mechanical_probe_kind",
    "requires_verifier_wake",
    # Re-exported S1cwt symbols for convenience
    "EVIDENCE_KIND_VALUES",
    "JUDGE_VERDICT_VALUES",
    "PROBE_KIND_VALUES",
    "ValidationError",
    "validate_evidence_atom",
]
