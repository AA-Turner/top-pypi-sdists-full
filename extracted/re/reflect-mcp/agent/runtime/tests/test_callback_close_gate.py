# <!-- @scry.entry
# id: code.callback-close-gate-tests~87df59fb
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:callbacks-with-teeth"
#   - "callbacks-with-teeth"
#   - "topic:close-gate"
#   - "close-gate"
#   - "topic:conformance-tests"
#   - "conformance-tests"
#   - "scope:substrate"
#   - "substrate"
#   - "S3cwt"
#   - "INV-NO-SELF-CERT"
#   - "INV-PROBE-SATISFIED"
#   - "INV-CWT-LOOP-GUARD"
#   - "INV-ONE-ESCALATION-PER-DRIFT"
# summary: >
#   Conformance tests for the S3cwt callback-close-gate validator
#   ([agent/lib/callback_close_gate.py](/agent/lib/callback_close_gate.py)).
#   Covers all 12 CTs in
#   [spec.callback-close-gate~aef93f6d](/agent/specs/spec.callback-close-gate~aef93f6d.md):
#   CT-FR1..CT-FR8 + CT-INV-NO-SELF-CERT / CT-INV-PROBE-SATISFIED /
#   CT-INV-CWT-LOOP-GUARD / CT-INV-ONE-ESCALATION-PER-DRIFT.
#   Also: S3cwt CTs, close gate CT, strike counter CT, loop guard CT,
#   escalation message CT, evidence aggregation CT, composite probe
#   reject CT, legacy callback CT, re-open mechanic CT.
# rationale: >
#   The CTs in spec.callback-close-gate are normative — every FR and
#   INV binds at least one CT. Without runnable conformance tests bound
#   to the validator implementation, drift in the gate (e.g.
#   accidentally allowing a self-certified close, or off-by-one in the
#   strike counter) would not surface until a real deliverable closed
#   incorrectly in production.
# applies: validating the S3cwt validator against its spec, regression-testing the close-gate module, running conformance for callbacks-with-teeth lineage, auditing callback_close_gate.py behavior
# seeded_questions:
#   - "Are the S3cwt conformance tests passing?"
#   - "S3cwt CT close gate validator test"
#   - "Where do I add a regression test for callback_close_gate validation?"
#   - "test_callback_close_gate.py CWT"
# implements:
#   - spec.callback-close-gate~aef93f6d
# @scry.entry.end -->
"""Conformance tests for spec.callback-close-gate (S3cwt).

Each CT in the spec maps to a `test_ct_*` function below. Mapping:

  CT-FR1                          → test_ct_fr1_gate_refuses_self_certified_close
  CT-FR2                          → test_ct_fr2_evidence_aggregation_in_reply_to
  CT-FR3                          → test_ct_fr3_strike_counter_*
  CT-FR4                          → test_ct_fr4_loop_guard_drift_*
  CT-FR5                          → test_ct_fr5_reopen_clears_strikes
  CT-FR6                          → test_ct_fr6_escalation_message_shape
  CT-FR7                          → test_ct_fr7_legacy_callback_refused
  CT-FR8                          → test_ct_fr8_composite_probe_kind_refused
  CT-INV-NO-SELF-CERT             → test_ct_inv_no_self_cert_*
  CT-INV-PROBE-SATISFIED          → test_ct_inv_probe_satisfied_*
  CT-INV-CWT-LOOP-GUARD           → test_ct_inv_cwt_loop_guard_*
  CT-INV-ONE-ESCALATION-PER-DRIFT → test_ct_inv_one_escalation_per_drift
"""

from __future__ import annotations

from agent.lib.callback_close_gate import (
    DEFAULT_STRIKE_THRESHOLD,
    LIFECYCLE_ACTIVE,
    LIFECYCLE_BLOCKED,
    PROGRESS_MEASURE_ARTIFACT,
    PROGRESS_MEASURE_COMMITS,
    PROGRESS_MEASURE_LOG,
    PROGRESS_MEASURE_NONE,
    AggregatedEvidence,
    ProgressMeasurement,
    aggregate_evidence,
    build_drift_state,
    build_escalation_message,
    build_reopen_state,
    compute_strike_update,
    effective_threshold,
    evaluate_close_for_deliverable,
    evaluate_close_gate,
    output_progress_observed,
    probe_is_satisfied,
    should_drift,
    verdict_class,
)


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------


DELIVERABLE_A = "deliverable.foo~abc12345"
DELIVERABLE_B = "deliverable.bar~def67890"


def _atom_working_wake(
    *,
    kind: str = "command_output",
    command: str = "echo hi",
    stdout: str = "hi",
    exit_code: int = 0,
    observed_at: str = "2026-05-21T11:00:00Z",
) -> dict:
    return {
        "kind": kind,
        "observer": "working-wake",
        "observed_at": observed_at,
        "command": command,
        "stdout": stdout,
        "exit_code": exit_code,
    }


def _atom_verifier_pass(
    *,
    track: str = "dashboard-verifier",
    observed_at: str = "2026-05-21T11:01:00Z",
) -> dict:
    return {
        "kind": "judge_verdict",
        "observer": f"verifier-{track}",
        "observed_at": observed_at,
        "verdict": "pass",
        "rationale": "all assertions satisfied",
        "judge_model": "claude-haiku-3-5",
    }


def _atom_dispatcher_probe_pass(
    *,
    observed_at: str = "2026-05-21T11:02:00Z",
) -> dict:
    return {
        "kind": "command_output",
        "observer": "dispatcher-probe",
        "observed_at": observed_at,
        "command": "curl -sf https://example.com",
        "stdout": "ok",
        "exit_code": 0,
    }


def _atom_dispatcher_probe_fail(
    *,
    observed_at: str = "2026-05-21T11:02:00Z",
) -> dict:
    return {
        "kind": "command_output",
        "observer": "dispatcher-probe",
        "observed_at": observed_at,
        "command": "curl -sf https://example.com",
        "stdout": "",
        "exit_code": 1,
    }


def _atom_artifact(
    *,
    path: str,
    content_hash: str,
    observer: str = "dispatcher-probe",
    observed_at: str = "2026-05-21T11:03:00Z",
) -> dict:
    return {
        "kind": "artifact_reference",
        "observer": observer,
        "observed_at": observed_at,
        "path": path,
        "content_hash": content_hash,
    }


def _claim(
    *,
    id_: str = "claim-aaaa-bbbb",
    from_: str = "reflect-worker",
    to: str = "originator",
    at: str = "2026-05-21T11:00:00Z",
    deliverable_id: str = DELIVERABLE_A,
    probe_kind: str = "shell",
    evidence: list | None = None,
    in_reply_to: str | None = None,
) -> dict:
    cb: dict = {
        "id": id_,
        "from": from_,
        "to": to,
        "at": at,
        "kind": "callback",
        "proof": {
            "deliverable_id": deliverable_id,
            "probe_kind": probe_kind,
            "probe_run_at": at,
            "evidence": evidence if evidence is not None else [],
            "self_assessment": "passes",
        },
    }
    if in_reply_to is not None:
        cb["in_reply_to"] = in_reply_to
    return cb


# --------------------------------------------------------------------------
# CT-FR1 — Gate refuses self-certified close
# --------------------------------------------------------------------------


def test_ct_fr1_gate_refuses_self_certified_close():
    claim = _claim(evidence=[_atom_working_wake()])
    result = evaluate_close_gate(claim, aggregated_evidence=claim["proof"]["evidence"])
    assert result.refused
    assert result.code == "gate.refused-self-cert"
    assert result.details["atom_count"] == 1


def test_ct_fr1_gate_allows_when_verifier_pass_present():
    claim = _claim(
        evidence=[_atom_working_wake(), _atom_verifier_pass()]
    )
    result = evaluate_close_gate(claim, aggregated_evidence=claim["proof"]["evidence"])
    assert result.allowed
    assert result.code == "gate.allow"


# --------------------------------------------------------------------------
# CT-FR2 — Evidence aggregation across in_reply_to
# --------------------------------------------------------------------------


def test_ct_fr2_aggregation_includes_verifier_sibling():
    claim = _claim(
        id_="aaaa-bbbb",
        evidence=[_atom_working_wake()],
    )
    sibling = _claim(
        id_="cccc-1",
        from_="dashboard-verifier",
        in_reply_to="aaaa-bbbb",
        evidence=[_atom_verifier_pass()],
    )
    callbacks = [claim, sibling]
    result = aggregate_evidence(
        DELIVERABLE_A, callbacks, working_track_ids=["reflect-worker"]
    )
    assert result.claim_id == "aaaa-bbbb"
    assert "aaaa-bbbb" in result.chain_ids
    assert "cccc-1" in result.chain_ids
    # Aggregated set: one working-wake + one verifier-pass.
    observers = sorted(a["observer"] for a in result.atoms)
    assert observers == ["verifier-dashboard-verifier", "working-wake"]


def test_ct_fr2_aggregation_excludes_unrelated_chain_root():
    claim = _claim(
        id_="aaaa-bbbb",
        evidence=[_atom_working_wake()],
    )
    sibling_unrelated = _claim(
        id_="zzzz-1",
        in_reply_to="cccc-dddd",  # unrelated claim id
        evidence=[_atom_verifier_pass()],
    )
    callbacks = [claim, sibling_unrelated]
    result = aggregate_evidence(
        DELIVERABLE_A, callbacks, working_track_ids=["reflect-worker"]
    )
    # The unrelated sibling MUST NOT be aggregated.
    assert "zzzz-1" not in result.chain_ids
    # Its parent is dangling → recorded in excluded.
    assert any(
        e["callback_id"] == "zzzz-1" and "dangling" in e["reason"]
        for e in result.excluded
    )


def test_ct_fr2_recency_prior_claim_chain_excluded():
    """DR-FR2-RECENCY: aggregate the most-recent claim only."""
    old_claim = _claim(
        id_="old-aaaa",
        at="2026-05-21T10:00:00Z",
        evidence=[_atom_working_wake(observed_at="2026-05-21T10:00:00Z")],
    )
    old_verifier_pass = _claim(
        id_="old-pass",
        from_="dashboard-verifier",
        at="2026-05-21T10:05:00Z",
        in_reply_to="old-aaaa",
        evidence=[_atom_verifier_pass(observed_at="2026-05-21T10:05:00Z")],
    )
    new_claim = _claim(
        id_="new-aaaa",
        at="2026-05-21T11:00:00Z",
        evidence=[_atom_working_wake()],
    )
    callbacks = [old_claim, old_verifier_pass, new_claim]
    result = aggregate_evidence(
        DELIVERABLE_A, callbacks, working_track_ids=["reflect-worker"]
    )
    # Only the new claim is rooted.
    assert result.claim_id == "new-aaaa"
    # The old verifier-pass MUST NOT silently satisfy the current claim.
    observers = sorted(a["observer"] for a in result.atoms)
    assert observers == ["working-wake"]


def test_ct_fr2_cross_recipient_sibling_excluded():
    claim = _claim(
        id_="aaaa-bbbb",
        to="originator",
        evidence=[_atom_working_wake()],
    )
    cross_recipient = _claim(
        id_="cross-1",
        to="other-track",  # cross-recipient invariant violation
        in_reply_to="aaaa-bbbb",
        evidence=[_atom_verifier_pass()],
    )
    callbacks = [claim, cross_recipient]
    result = aggregate_evidence(
        DELIVERABLE_A, callbacks, working_track_ids=["reflect-worker"]
    )
    assert "cross-1" not in result.chain_ids
    assert any(
        e["callback_id"] == "cross-1" and e["reason"] == "chain.cross-recipient"
        for e in result.excluded
    )


def test_ct_fr2_deliverable_boundary_enforced():
    claim_a = _claim(
        id_="claim-a",
        evidence=[_atom_working_wake()],
        deliverable_id=DELIVERABLE_A,
    )
    sibling_b = _claim(
        id_="sib-b",
        in_reply_to="claim-a",
        evidence=[_atom_verifier_pass()],
        deliverable_id=DELIVERABLE_B,  # different deliverable
    )
    callbacks = [claim_a, sibling_b]
    result = aggregate_evidence(
        DELIVERABLE_A, callbacks, working_track_ids=["reflect-worker"]
    )
    assert "sib-b" not in result.chain_ids
    assert any(
        e["callback_id"] == "sib-b"
        and e["reason"] == "chain.deliverable-mismatch"
        for e in result.excluded
    )


# --------------------------------------------------------------------------
# CT-FR3 — Strike counter increment and reset
# --------------------------------------------------------------------------


def test_ct_fr3_first_run_fail_sets_counter_to_1():
    progress = ProgressMeasurement(measure=PROGRESS_MEASURE_NONE, observed=False)
    update = compute_strike_update(
        prior_strikes=0, verdict="fails", progress=progress, first_run=True
    )
    assert update.new_strikes == 1
    assert update.action == "reset-to-1"


def test_ct_fr3_second_fail_no_progress_increments_to_2():
    progress = ProgressMeasurement(measure=PROGRESS_MEASURE_COMMITS, observed=False)
    update = compute_strike_update(
        prior_strikes=1, verdict="fails", progress=progress, first_run=False
    )
    assert update.new_strikes == 2
    assert update.action == "increment"


def test_ct_fr3_fail_with_artifact_progress_resets_to_1():
    progress = ProgressMeasurement(
        measure=PROGRESS_MEASURE_ARTIFACT, observed=True
    )
    update = compute_strike_update(
        prior_strikes=2, verdict="fails", progress=progress, first_run=False
    )
    # FR3: output-progress observed → reset to 1 (not 0; strike still
    # fired because the verdict was unmet, but the chain restarted).
    assert update.new_strikes == 1
    assert update.action == "reset-to-1"


def test_ct_fr3_pass_resets_to_0():
    progress = ProgressMeasurement(measure=PROGRESS_MEASURE_NONE, observed=False)
    update = compute_strike_update(
        prior_strikes=2, verdict="pass", progress=progress, first_run=False
    )
    assert update.new_strikes == 0
    assert update.action == "reset-to-0"


def test_ct_fr3_unclear_does_not_move_counter():
    progress = ProgressMeasurement(measure=PROGRESS_MEASURE_NONE, observed=False)
    update = compute_strike_update(
        prior_strikes=2, verdict="unclear", progress=progress, first_run=False
    )
    assert update.new_strikes == 2
    assert update.action == "hold"


def test_dr3_artifact_diff_priority_over_commits():
    prior = [_atom_artifact(path="a.md", content_hash="00aa")]
    current = [_atom_artifact(path="a.md", content_hash="11bb")]
    m = output_progress_observed(
        prior, current,
        prior_commit_count=0, current_commit_count=0,
    )
    assert m.measure == PROGRESS_MEASURE_ARTIFACT
    assert m.observed is True


def test_dr3_commits_fallback_when_no_artifacts():
    m = output_progress_observed(
        [_atom_working_wake()],
        [_atom_working_wake()],
        prior_commit_count=4,
        current_commit_count=5,
    )
    assert m.measure == PROGRESS_MEASURE_COMMITS
    assert m.observed is True


def test_dr3_progress_log_fallback_when_no_artifacts_no_commits():
    m = output_progress_observed(
        [],
        [],
        prior_progress_log=["a", "b"],
        current_progress_log=["a", "b", "c"],
    )
    assert m.measure == PROGRESS_MEASURE_LOG
    assert m.observed is True


def test_dr3_none_when_no_signal():
    m = output_progress_observed([], [])
    assert m.measure == PROGRESS_MEASURE_NONE
    assert m.observed is False


# --------------------------------------------------------------------------
# CT-FR4 — Loop-guard drift at N strikes
# --------------------------------------------------------------------------


def test_ct_fr4_third_fail_no_progress_triggers_drift_at_n_3():
    progress = ProgressMeasurement(measure=PROGRESS_MEASURE_NONE, observed=False)
    update = compute_strike_update(
        prior_strikes=2, verdict="fails", progress=progress, first_run=False
    )
    assert update.new_strikes == 3
    assert should_drift(update.new_strikes, threshold=3)


def test_ct_fr4_threshold_override_5_does_not_drift_at_3():
    deliverable_extras = {"cwt_strike_threshold": 5}
    n = effective_threshold(deliverable_extras)
    assert n == 5
    assert not should_drift(3, threshold=n)


def test_ct_fr4_drift_state_carries_canonical_fields():
    drift = build_drift_state(
        drift_at="2026-05-21T12:00:00Z",
        last_verdicts=[
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T10:00:00Z",
             "rationale_or_notes": "exit 1"},
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T11:00:00Z",
             "rationale_or_notes": "exit 1"},
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T12:00:00Z",
             "rationale_or_notes": "exit 1"},
        ],
        measure=PROGRESS_MEASURE_COMMITS,
    )
    assert drift.lifecycle == LIFECYCLE_BLOCKED
    assert drift.cwt_drift_at == "2026-05-21T12:00:00Z"
    assert len(drift.cwt_drift_evidence) == 3
    assert drift.cwt_drift_measure == PROGRESS_MEASURE_COMMITS


# --------------------------------------------------------------------------
# CT-FR5 — Re-open clears strikes
# --------------------------------------------------------------------------


def test_ct_fr5_reopen_clears_strikes():
    reopen = build_reopen_state(reopened_at="2026-05-21T13:00:00Z")
    assert reopen.cwt_strikes == 0
    assert reopen.lifecycle == LIFECYCLE_ACTIVE
    assert reopen.cwt_drift_at is None
    assert reopen.cwt_drift_evidence is None
    assert reopen.cwt_drift_measure is None
    assert reopen.cwt_reopened_at == "2026-05-21T13:00:00Z"


# --------------------------------------------------------------------------
# CT-FR6 — Escalation message shape
# --------------------------------------------------------------------------


def test_ct_fr6_escalation_message_shape():
    msg = build_escalation_message(
        deliverable_id="deliverable.dashboard-rev5-sort-cycle~7a8b9c0d",
        deliverable_path="/agent/specs/spec.dashboard.md",
        deliverable_subject="dashboard rev5 sort cycle hotkey",
        owning_family="dashboard-worker-family",
        owning_working_tracks=["dashboard-worker"],
        drift_at="2026-05-21T12:00:00Z",
        threshold=3,
        last_verdicts=[
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T10:00:00Z",
             "rationale_or_notes": "exit 1"},
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T11:00:00Z",
             "rationale_or_notes": "exit 1"},
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T12:00:00Z",
             "rationale_or_notes": "exit 1"},
        ],
        progress_measure=PROGRESS_MEASURE_COMMITS,
    )
    assert msg["filename"].startswith("2026-05-21T12-00-00Z-cwt-drift-")
    body = msg["body"]
    assert "from: substrate" in body
    assert "to: originator" in body
    assert "kind: report" in body
    assert "deliverable.dashboard-rev5-sort-cycle~7a8b9c0d" in body
    assert "dashboard-worker-family" in body
    assert "Drift instant" in body and "2026-05-21T12:00:00Z" in body
    assert "N=3" in body
    assert body.count("**fails**") == 3
    assert "Measure used: commit-count" in body
    assert "Re-open mechanic" in body


# --------------------------------------------------------------------------
# CT-FR7 — Legacy callback refused
# --------------------------------------------------------------------------


def test_ct_fr7_legacy_callback_refused():
    legacy = {
        "id": "legacy-1",
        "from": "old-track",
        "to": "originator",
        "at": "2026-05-21T11:00:00Z",
        "kind": "callback",
        # NO proof key
    }
    result = evaluate_close_gate(legacy)
    assert result.refused
    assert result.code == "gate.legacy-callback"
    assert result.details["legacy"] is True


# --------------------------------------------------------------------------
# CT-FR8 — Composite probe_kind refused in v0.1.0
# --------------------------------------------------------------------------


def test_ct_fr8_composite_probe_kind_refused():
    claim = _claim(probe_kind="composite", evidence=[_atom_verifier_pass()])
    result = evaluate_close_gate(
        claim, aggregated_evidence=claim["proof"]["evidence"]
    )
    assert result.refused
    assert result.code == "gate.composite-probe-kind-reserved"
    assert result.details["probe_kind"] == "composite"


def test_ct_fr8_supported_probe_kinds_pass_through():
    # Each supported kind (v0.1.1 enum), with a verifier-pass atom (so INVs pass).
    # artifact-reference removed from valid standalone probe_kind in v0.1.1.
    for kind in ("shell", "https", "llm-judge"):
        claim = _claim(probe_kind=kind, evidence=[_atom_verifier_pass()])
        result = evaluate_close_gate(
            claim, aggregated_evidence=claim["proof"]["evidence"]
        )
        assert result.allowed, f"probe_kind {kind!r} should be allowed"


# --------------------------------------------------------------------------
# CT-INV-NO-SELF-CERT — Gate enforcement
# --------------------------------------------------------------------------


def test_ct_inv_no_self_cert_empty_evidence_refused():
    claim = _claim(evidence=[])
    result = evaluate_close_gate(claim, aggregated_evidence=[])
    assert result.refused
    assert result.code == "gate.refused-self-cert"
    assert result.details["atom_count"] == 0


def test_ct_inv_no_self_cert_only_working_wake_refused():
    claim = _claim(evidence=[_atom_working_wake(), _atom_working_wake()])
    result = evaluate_close_gate(
        claim, aggregated_evidence=claim["proof"]["evidence"]
    )
    assert result.refused
    assert result.code == "gate.refused-self-cert"


# --------------------------------------------------------------------------
# CT-INV-PROBE-SATISFIED — Probe verdict must be satisfied
# --------------------------------------------------------------------------


def test_ct_inv_probe_satisfied_dispatcher_fail_refused():
    # Non-working-wake evidence exists (INV-NO-SELF-CERT satisfied) but
    # the dispatcher-probe atom carries exit_code: 1 (fail).
    claim = _claim(evidence=[_atom_dispatcher_probe_fail()])
    result = evaluate_close_gate(
        claim, aggregated_evidence=claim["proof"]["evidence"]
    )
    assert result.refused
    assert result.code == "gate.probe-not-satisfied"


def test_ct_inv_probe_satisfied_dispatcher_pass_allowed():
    claim = _claim(evidence=[_atom_dispatcher_probe_pass()])
    result = evaluate_close_gate(
        claim, aggregated_evidence=claim["proof"]["evidence"]
    )
    assert result.allowed


def test_probe_is_satisfied_predicate_directly():
    assert probe_is_satisfied([_atom_verifier_pass()])
    assert not probe_is_satisfied([_atom_dispatcher_probe_fail()])
    assert not probe_is_satisfied([])
    # working-wake atoms alone never satisfy.
    assert not probe_is_satisfied([_atom_working_wake()])


# --------------------------------------------------------------------------
# CT-INV-CWT-LOOP-GUARD — Loop-guard structurally bound
# --------------------------------------------------------------------------


def test_ct_inv_cwt_loop_guard_threshold_default_3():
    assert DEFAULT_STRIKE_THRESHOLD == 3
    assert should_drift(3, threshold=3)
    assert not should_drift(2, threshold=3)


def test_ct_inv_cwt_loop_guard_override_via_extras():
    assert effective_threshold({"cwt_strike_threshold": 5}) == 5
    assert effective_threshold({}) == 3
    # Non-integer override falls back to default.
    assert effective_threshold({"cwt_strike_threshold": "five"}) == 3
    # Negative override falls back to default.
    assert effective_threshold({"cwt_strike_threshold": -1}) == 3


# --------------------------------------------------------------------------
# CT-INV-ONE-ESCALATION-PER-DRIFT — Exactly one escalation
# --------------------------------------------------------------------------


def test_ct_inv_one_escalation_per_drift_message_idempotency():
    # INV-ONE-ESCALATION-PER-DRIFT is enforced via deterministic
    # filename (drift_at + slug), NOT via body equality.
    # Inbox-protocol v1 §3.1 requires a fresh UUID v4 per write, so
    # two calls with the same inputs produce different `id` fields in
    # the frontmatter — body equality is explicitly NOT guaranteed.
    # The single-escalation-per-drift invariant is satisfied by the
    # filesystem: writing a file with the same deterministic filename
    # is idempotent (second write overwrites or is short-circuited by
    # "already exists" logic in the caller). Only the filename is
    # asserted here.
    msg1 = build_escalation_message(
        deliverable_id="deliverable.foo~abc12345",
        deliverable_path="/agent/specs/spec.foo.md",
        deliverable_subject="foo",
        owning_family="foo-family",
        owning_working_tracks=["foo-worker"],
        drift_at="2026-05-21T12:00:00Z",
        threshold=3,
        last_verdicts=[
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T10:00:00Z",
             "rationale_or_notes": "exit 1"}
        ] * 3,
        progress_measure=PROGRESS_MEASURE_NONE,
    )
    msg2 = build_escalation_message(
        deliverable_id="deliverable.foo~abc12345",
        deliverable_path="/agent/specs/spec.foo.md",
        deliverable_subject="foo",
        owning_family="foo-family",
        owning_working_tracks=["foo-worker"],
        drift_at="2026-05-21T12:00:00Z",
        threshold=3,
        last_verdicts=[
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T10:00:00Z",
             "rationale_or_notes": "exit 1"}
        ] * 3,
        progress_measure=PROGRESS_MEASURE_NONE,
    )
    # Filename MUST be deterministic (same drift → same file → one
    # escalation). Body MUST NOT be compared — id field is a fresh
    # UUID v4 per inbox-protocol v1 §3.1.
    assert msg1["filename"] == msg2["filename"]


def test_ct_inv_one_escalation_per_drift_distinct_drifts_distinct_filenames():
    # After re-open + re-drift, a new drift_at produces a distinct
    # filename so the second escalation is its own file.
    msg1 = build_escalation_message(
        deliverable_id="deliverable.foo~abc12345",
        deliverable_path="/agent/specs/spec.foo.md",
        deliverable_subject="foo",
        owning_family="foo-family",
        owning_working_tracks=["foo-worker"],
        drift_at="2026-05-21T12:00:00Z",
        threshold=3,
        last_verdicts=[
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T10:00:00Z",
             "rationale_or_notes": "exit 1"}
        ] * 3,
        progress_measure=PROGRESS_MEASURE_NONE,
    )
    msg2 = build_escalation_message(
        deliverable_id="deliverable.foo~abc12345",
        deliverable_path="/agent/specs/spec.foo.md",
        deliverable_subject="foo",
        owning_family="foo-family",
        owning_working_tracks=["foo-worker"],
        drift_at="2026-05-21T18:00:00Z",  # fresh drift
        threshold=3,
        last_verdicts=[
            {"verdict": "fails", "observer": "dispatcher-probe",
             "observed_at": "2026-05-21T15:00:00Z",
             "rationale_or_notes": "exit 1"}
        ] * 3,
        progress_measure=PROGRESS_MEASURE_NONE,
    )
    assert msg1["filename"] != msg2["filename"]


# --------------------------------------------------------------------------
# Convenience flow: evaluate_close_for_deliverable
# --------------------------------------------------------------------------


def test_evaluate_close_for_deliverable_no_claim_callback():
    result = evaluate_close_for_deliverable(DELIVERABLE_A, callbacks=[])
    assert result.result.refused
    assert result.result.code == "gate.no-claim-callback"
    assert result.aggregated.claim_id is None


def test_evaluate_close_for_deliverable_full_chain_pass():
    claim = _claim(
        id_="aaaa-1",
        from_="reflect-worker",
        evidence=[_atom_working_wake()],
    )
    verifier = _claim(
        id_="bbbb-1",
        from_="dashboard-verifier",
        in_reply_to="aaaa-1",
        evidence=[_atom_verifier_pass()],
    )
    result = evaluate_close_for_deliverable(
        DELIVERABLE_A,
        callbacks=[claim, verifier],
        working_track_ids=["reflect-worker"],
    )
    assert result.result.allowed
    assert "aaaa-1" in result.aggregated.chain_ids
    assert "bbbb-1" in result.aggregated.chain_ids


# --------------------------------------------------------------------------
# Verdict class helper
# --------------------------------------------------------------------------


def test_verdict_class_canonical_values():
    assert verdict_class("pass") == "pass"
    assert verdict_class("met") == "pass"
    assert verdict_class("fails") == "fail"
    assert verdict_class("unmet") == "fail"
    assert verdict_class("unclear") == "unclear"
    assert verdict_class("garbage") is None
    assert verdict_class(None) is None
    assert verdict_class(42) is None
