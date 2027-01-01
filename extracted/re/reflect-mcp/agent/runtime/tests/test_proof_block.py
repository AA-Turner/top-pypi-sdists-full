# <!-- @scry.entry
# id: code.proof-block-validator-tests~08753da7
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:callbacks-with-teeth"
#   - "callbacks-with-teeth"
#   - "topic:proof-block"
#   - "proof-block"
#   - "topic:conformance-tests"
#   - "conformance-tests"
#   - "scope:substrate"
#   - "substrate"
#   - "S1cwt"
#   - "INV-NO-SELF-CERT"
# summary: >
#   Conformance tests for the S1cwt proof-block validator
#   ([agent/lib/proof_block.py](/agent/lib/proof_block.py)). Covers
#   all 9 CTs in
#   [spec.callback-proof-contract~c2a22945](/agent/specs/spec.callback-proof-contract~c2a22945.md):
#   CT-FR1 (proof in frontmatter), CT-FR2 (required keys), CT-FR3
#   (evidence-atom schema + cross-kind exclusion), CT-FR4 (observer
#   enum), CT-FR5 (legacy callback migration), CT-INV-NO-SELF-CERT,
#   CT-INV-PROBE-KIND-ENUM, CT-INV-OBSERVER-ENUM, CT-INV-DELIVERABLE-
#   REF (shape portion; resolution at gate). Also: CWT conformance
#   tests, S1cwt CTs, proof block CT, evidence atom CT, observer enum
#   CT, probe_kind enum CT, deliverable_id shape CT, legacy callback
#   CT, no-self-cert predicate CT.
# rationale: >
#   The CTs in spec.callback-proof-contract are normative — every FR
#   and INV binds at least one CT. Without runnable conformance tests
#   bound to the validator implementation, drift in the validator
#   (e.g. accidentally relaxing the observer regex) would not surface
#   until a real callback failed at the gate.
# applies: validating the S1cwt validator against its spec, regression-testing the proof-block module, running conformance for callbacks-with-teeth lineage, auditing proof_block.py behavior
# seeded_questions:
#   - "Are the S1cwt conformance tests passing?"
#   - "S1cwt CT proof block validator test"
#   - "Where do I add a regression test for proof_block validation?"
#   - "test_proof_block.py CWT"
# implements:
#   - spec.callback-proof-contract~c2a22945
# @scry.entry.end -->
"""Conformance tests for spec.callback-proof-contract (S1cwt).

Each CT in the spec maps to a `test_ct_*` function below. Mapping:

  CT-FR1                 → test_ct_fr1_proof_in_frontmatter_*
  CT-FR2                 → test_ct_fr2_required_keys_*
  CT-FR3                 → test_ct_fr3_evidence_atom_*
  CT-FR4                 → test_ct_fr4_observer_enum_*
  CT-FR5                 → test_ct_fr5_legacy_callback_*
  CT-INV-NO-SELF-CERT    → test_ct_inv_no_self_cert_*
  CT-INV-PROBE-KIND-ENUM → test_ct_inv_probe_kind_enum_*
  CT-INV-OBSERVER-ENUM   → test_ct_inv_observer_enum_*
  CT-INV-DELIVERABLE-REF → test_ct_inv_deliverable_ref_*  (shape only;
                            scry resolution lives at the gate)
"""

from __future__ import annotations

import pytest

from agent.lib.proof_block import (
    OBSERVER_DISPATCHER_PROBE,
    OBSERVER_WORKING_WAKE,
    ObserverParse,
    evidence_satisfies_no_self_cert,
    is_legacy_callback,
    legacy_placeholder_proof_block,
    parse_observer,
    validate_callback_frontmatter,
    validate_evidence_atom,
    validate_proof_block,
)


# --------------------------------------------------------------------------
# Fixtures: conforming proof block + atom builders
# --------------------------------------------------------------------------


def _good_command_output_atom() -> dict:
    return {
        "kind": "command_output",
        "command": "pnpm test",
        "stdout": "all 42 passed",
        "exit_code": 0,
        "observer": OBSERVER_DISPATCHER_PROBE,
        "observed_at": "2026-05-21T09:30:00Z",
    }


def _good_live_url_atom() -> dict:
    return {
        "kind": "live_url_substring",
        "url": "https://dashboard.example/admin",
        "substring": 'data-testid="sort-cycle-active"',
        "matched": True,
        "observer": OBSERVER_DISPATCHER_PROBE,
        "observed_at": "2026-05-21T09:34:50Z",
    }


def _good_judge_verdict_atom() -> dict:
    return {
        "kind": "judge_verdict",
        "verdict": "pass",
        "rationale": "screenshot shows the rendered card",
        "judge_model": "claude-opus-4-7",
        "observer": "verifier-dashboard-verifier",
        "observed_at": "2026-05-21T09:30:00Z",
    }


def _good_artifact_atom() -> dict:
    return {
        "kind": "artifact_reference",
        "path": "agent/lib/proof_block.py",
        "content_hash": "abcd1234",
        "observer": "verifier-reflect-verifier",
        "observed_at": "2026-05-21T09:30:00Z",
    }


def _good_proof_block(**overrides) -> dict:
    base = {
        "deliverable_id": "deliverable.dashboard-rev5-sort-cycle~7a8b9c0d",
        "probe_kind": "https",
        "probe_run_at": "2026-05-21T09:34:50Z",
        "evidence": [_good_live_url_atom()],
        "self_assessment": "passes",
        "notes": "v0.4.95 deployed",
    }
    base.update(overrides)
    return base


# --------------------------------------------------------------------------
# CT-FR1 — Proof block in callback frontmatter
# --------------------------------------------------------------------------


def test_ct_fr1_proof_in_frontmatter_positive() -> None:
    frontmatter = {
        "schema_version": 1,
        "id": "5e4f3a2b-1c0d-4e9f-8a7b-6c5d4e3f2a1b",
        "from": "dashboard-worker",
        "to": "originator",
        "at": "2026-05-21T09:35:00Z",
        "kind": "callback",
        "subject": "shipped",
        "proof": _good_proof_block(),
    }
    is_legacy, errors = validate_callback_frontmatter(frontmatter)
    assert is_legacy is False
    assert errors == []


def test_ct_fr1_non_callback_kind_with_proof_rejected() -> None:
    """A frontmatter carrying a proof block but kind != callback is rejected.

    Per FR1: 'Callbacks carrying a `proof:` key with any other `kind`
    value MUST be rejected by the close-gate consumer.'
    """
    frontmatter = {
        "kind": "report",
        "proof": _good_proof_block(),
    }
    is_legacy, errors = validate_callback_frontmatter(frontmatter)
    assert is_legacy is False
    codes = {e.code for e in errors}
    assert "callback.bad-envelope-kind" in codes


# --------------------------------------------------------------------------
# CT-FR2 — Proof-block required keys
# --------------------------------------------------------------------------


def test_ct_fr2_missing_deliverable_id_rejected() -> None:
    proof = _good_proof_block()
    del proof["deliverable_id"]
    errors = validate_proof_block(proof)
    codes = {(e.path, e.code) for e in errors}
    assert ("proof.deliverable_id", "proof.missing-required-key") in codes


def test_ct_fr2_all_required_keys_present_passes() -> None:
    proof = _good_proof_block()
    errors = validate_proof_block(proof)
    assert errors == []


def test_ct_fr2_empty_evidence_is_schema_conforming() -> None:
    """FR2 rev-1: 'Empty evidence is now schema-conforming; the
    close-gate consequence is owned by INV-NO-SELF-CERT at the S3cwt
    gate.'
    """
    proof = _good_proof_block(evidence=[])
    errors = validate_proof_block(proof)
    assert errors == [], f"Unexpected errors: {errors}"


# --------------------------------------------------------------------------
# CT-FR3 — Evidence-atom schema
# --------------------------------------------------------------------------


def test_ct_fr3_good_command_output_passes() -> None:
    errors = validate_evidence_atom(_good_command_output_atom())
    assert errors == []


def test_ct_fr3_cross_kind_field_rejected() -> None:
    """command_output atom carrying a verdict field must be rejected
    (FR3 cross-kind exclusion).
    """
    atom = _good_command_output_atom()
    atom["verdict"] = "pass"
    errors = validate_evidence_atom(atom)
    codes = {e.code for e in errors}
    assert "evidence.cross-kind-field" in codes


def test_ct_fr3_good_judge_verdict_passes() -> None:
    errors = validate_evidence_atom(_good_judge_verdict_atom())
    assert errors == []


def test_ct_fr3_artifact_reference_short_hash_rejected() -> None:
    atom = _good_artifact_atom()
    atom["content_hash"] = "abc"  # < 8 chars
    errors = validate_evidence_atom(atom)
    codes = {e.code for e in errors}
    assert "evidence.content_hash-bad-format" in codes


def test_ct_fr3_judge_verdict_empty_rationale_rejected() -> None:
    atom = _good_judge_verdict_atom()
    atom["rationale"] = "   "
    errors = validate_evidence_atom(atom)
    codes = {e.code for e in errors}
    assert "evidence.rationale-empty" in codes


# --------------------------------------------------------------------------
# CT-FR4 — observer enum (syntactic shape; registration is S2cwt)
# --------------------------------------------------------------------------


def test_ct_fr4_working_wake_conforms_at_data_layer() -> None:
    atom = _good_command_output_atom()
    atom["observer"] = OBSERVER_WORKING_WAKE
    errors = validate_evidence_atom(atom)
    # FR4 / CT-FR4 — working-wake is conforming at the data layer.
    # The gate-level rejection lives at INV-NO-SELF-CERT, not here.
    assert errors == []


def test_ct_fr4_human_eyeball_rejected() -> None:
    atom = _good_command_output_atom()
    atom["observer"] = "human-eyeball"
    errors = validate_evidence_atom(atom)
    codes = {e.code for e in errors}
    assert "evidence.observer-not-in-enum" in codes


def test_ct_fr4_verifier_track_well_formed_passes() -> None:
    atom = _good_command_output_atom()
    atom["observer"] = "verifier-dashboard-verifier"
    errors = validate_evidence_atom(atom)
    assert errors == []
    parsed = parse_observer(atom["observer"])
    assert parsed == ObserverParse(
        kind="verifier", verifier_track="dashboard-verifier"
    )


# --------------------------------------------------------------------------
# CT-FR5 — Legacy callback migration
# --------------------------------------------------------------------------


def test_ct_fr5_no_proof_key_is_legacy() -> None:
    frontmatter = {
        "schema_version": 1,
        "from": "dashboard-worker",
        "to": "originator",
        "at": "2026-05-20T08:00:00Z",
        "kind": "callback",
        "subject": "shipped",
    }
    is_legacy, errors = validate_callback_frontmatter(frontmatter)
    assert is_legacy is True
    assert errors == []
    assert is_legacy_callback(frontmatter) is True


def test_ct_fr5_legacy_placeholder_evidence_is_empty() -> None:
    placeholder = legacy_placeholder_proof_block(
        callback_at="2026-05-20T08:00:00Z"
    )
    assert placeholder["evidence"] == []
    assert placeholder["self_assessment"] == "passes"
    # The placeholder is shape-conforming so the validator does not
    # blow up when run against it.
    errors = validate_proof_block(placeholder)
    # The placeholder uses a sentinel deliverable_id which fails the
    # shape check — that is intentional; the gate handles it
    # specially. We assert only that no probe_kind / evidence / atom
    # errors fire, not that the whole block is clean.
    codes = {e.code for e in errors}
    assert "proof.probe_kind-not-in-enum" not in codes
    assert "proof.probe_kind-reserved" not in codes
    assert "proof.probe_run_at-bad-format" not in codes
    assert "proof.self_assessment-not-in-enum" not in codes
    assert "proof.evidence-not-list" not in codes


# --------------------------------------------------------------------------
# CT-INV-NO-SELF-CERT — self-certification refused
# --------------------------------------------------------------------------


def test_ct_inv_no_self_cert_all_working_wake_refused() -> None:
    """A callback whose three atoms all carry observer: working-wake
    fails the predicate, even with self_assessment: passes.
    """
    atoms = []
    for _ in range(3):
        atom = _good_command_output_atom()
        atom["observer"] = OBSERVER_WORKING_WAKE
        atoms.append(atom)
    assert evidence_satisfies_no_self_cert(atoms) is False


def test_ct_inv_no_self_cert_mixed_observers_satisfies() -> None:
    """Two working-wake atoms + one dispatcher-probe atom: INV-NO-SELF-
    CERT is satisfied — at least one atom is non-working-wake.
    """
    atoms = []
    for _ in range(2):
        atom = _good_command_output_atom()
        atom["observer"] = OBSERVER_WORKING_WAKE
        atoms.append(atom)
    atoms.append(_good_command_output_atom())  # dispatcher-probe
    assert evidence_satisfies_no_self_cert(atoms) is True


def test_ct_inv_no_self_cert_empty_evidence_refused() -> None:
    """Empty evidence list trivially fails the predicate."""
    assert evidence_satisfies_no_self_cert([]) is False


# --------------------------------------------------------------------------
# CT-INV-PROBE-KIND-ENUM — probe_kind enum closed; composite reserved
# --------------------------------------------------------------------------


def test_ct_inv_probe_kind_enum_composite_reserved() -> None:
    proof = _good_proof_block(probe_kind="composite")
    errors = validate_proof_block(proof)
    codes = {e.code for e in errors}
    assert "proof.probe_kind-reserved" in codes


def test_ct_inv_probe_kind_enum_unknown_rejected() -> None:
    proof = _good_proof_block(probe_kind="smoke-test")
    errors = validate_proof_block(proof)
    codes = {e.code for e in errors}
    assert "proof.probe_kind-not-in-enum" in codes


@pytest.mark.parametrize(
    "kind",
    ["shell", "https", "llm-judge"],
)
def test_ct_inv_probe_kind_enum_v0_1_1_values_pass(kind: str) -> None:
    """CT-INV-PROBE-KIND-ENUM v0.1.1: shell / https / llm-judge pass."""
    proof = _good_proof_block(probe_kind=kind)
    errors = validate_proof_block(proof)
    codes = {e.code for e in errors}
    assert "proof.probe_kind-not-in-enum" not in codes
    assert "proof.probe_kind-reserved" not in codes


def test_ct_inv_probe_kind_enum_artifact_reference_fails_v0_1_1() -> None:
    """CT-INV-PROBE-KIND-ENUM v0.1.1: artifact-reference is no longer a
    valid standalone probe_kind; it fails with the same error code as
    unknown values (not the composite-reservation path)."""
    proof = _good_proof_block(probe_kind="artifact-reference")
    errors = validate_proof_block(proof)
    codes = {e.code for e in errors}
    assert "proof.probe_kind-not-in-enum" in codes
    assert "proof.probe_kind-reserved" not in codes


# --------------------------------------------------------------------------
# CT-INV-OBSERVER-ENUM — observer enum closed
# --------------------------------------------------------------------------


def test_ct_inv_observer_enum_empty_string_rejected() -> None:
    atom = _good_command_output_atom()
    atom["observer"] = ""
    errors = validate_evidence_atom(atom)
    codes = {e.code for e in errors}
    assert "evidence.observer-not-in-enum" in codes


def test_ct_inv_observer_enum_uppercase_rejected() -> None:
    atom = _good_command_output_atom()
    atom["observer"] = "VERIFIER-X"
    errors = validate_evidence_atom(atom)
    codes = {e.code for e in errors}
    assert "evidence.observer-not-in-enum" in codes


# --------------------------------------------------------------------------
# CT-INV-DELIVERABLE-REF — shape portion (full resolution lives at the gate)
# --------------------------------------------------------------------------


def test_ct_inv_deliverable_ref_ambient_rejected() -> None:
    """Ambient buckets MUST NOT be referenced (parallels INV-3 of
    spec.deliverable).
    """
    proof = _good_proof_block(
        deliverable_id="deliverable.ambient.reflect-worker.2026-W21~deadbeef"
    )
    errors = validate_proof_block(proof)
    codes = {e.code for e in errors}
    assert "proof.deliverable_id-ambient" in codes


def test_ct_inv_deliverable_ref_bad_shape_rejected() -> None:
    proof = _good_proof_block(deliverable_id="not-a-deliverable-id")
    errors = validate_proof_block(proof)
    codes = {e.code for e in errors}
    assert "proof.deliverable_id-bad-format" in codes


def test_ct_inv_deliverable_ref_good_shape_passes() -> None:
    proof = _good_proof_block(
        deliverable_id="deliverable.fix-the-thing~01234567"
    )
    errors = validate_proof_block(proof)
    codes = {e.code for e in errors}
    assert "proof.deliverable_id-bad-format" not in codes
    assert "proof.deliverable_id-ambient" not in codes


# --------------------------------------------------------------------------
# Smoke: full conforming callback round-trip
# --------------------------------------------------------------------------


def test_full_conforming_callback_roundtrip() -> None:
    frontmatter = {
        "schema_version": 1,
        "id": "5e4f3a2b-1c0d-4e9f-8a7b-6c5d4e3f2a1b",
        "from": "dashboard-worker",
        "to": "originator",
        "at": "2026-05-21T09:35:00Z",
        "kind": "callback",
        "subject": "shipped",
        "proof": _good_proof_block(
            evidence=[
                _good_live_url_atom(),
                _good_judge_verdict_atom(),
                _good_artifact_atom(),
            ],
        ),
    }
    is_legacy, errors = validate_callback_frontmatter(frontmatter)
    assert is_legacy is False
    assert errors == []
    assert (
        evidence_satisfies_no_self_cert(frontmatter["proof"]["evidence"])
        is True
    )
