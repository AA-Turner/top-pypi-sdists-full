# <!-- @scry.entry
# id: code.verifier-dispatch-validator-tests~d8e84f75
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:callbacks-with-teeth"
#   - "callbacks-with-teeth"
#   - "topic:verifier-dispatch"
#   - "verifier-dispatch"
#   - "topic:conformance-tests"
#   - "conformance-tests"
#   - "scope:substrate"
#   - "substrate"
#   - "S2cwt"
#   - "INV-VERIFIER-NO-SELF-CERT"
#   - "INV-VERIFIER-REQUIRED"
#   - "INV-VERIFIER-ONE-OUTPUT"
#   - "INV-REGISTRY-UNIQUENESS"
# summary: >
#   Conformance tests for the S2cwt verifier-dispatch validator
#   ([agent/lib/verifier_dispatch.py](/agent/lib/verifier_dispatch.py)).
#   Covers all 10 CTs in [spec.verifier-dispatch~c26771f1](/agent/specs/spec.verifier-dispatch~c26771f1.md):
#   CT-FR1 (registry shape + bad-shape rejection),
#   CT-FR2 (verifier sibling shape with judge_verdict atom),
#   CT-FR3 (dispatcher-run shell/https probes; artifact-reference removed v0.1.1),
#   CT-FR4 (probe-kind routing — verifier-wake vs dispatcher),
#   CT-FR5 (FR1b inbox-fire-signal predicate),
#   CT-FR6 (deliverable-open precheck — opening-track membership,
#   verifier-track exclusion, llm-judge requires verifier,
#   evidence-observer registration check),
#   CT-INV-VERIFIER-NO-SELF-CERT (verifier in working_tracks rejected),
#   CT-INV-VERIFIER-REQUIRED (llm-judge family must have verifier),
#   CT-INV-VERIFIER-ONE-OUTPUT (exactly one verdict per sibling),
#   CT-INV-REGISTRY-UNIQUENESS (duplicate slugs + duplicate working
#   tracks rejected). Also: S2cwt CTs, verifier dispatch conformance,
#   registry shape CT, deliverable-open CT, bipartite partition CT,
#   inbox signal CT, dispatcher probe CT, verifier sibling shape CT.
# rationale: >
#   The S2cwt spec is normative; without conformance tests every
#   future change to verifier_dispatch.py can silently re-introduce
#   self-certification cycles, registry duplicates, or break the
#   FR2 sibling shape. The tests are the executable form of the
#   spec's CT section.
# applies: changing agent/lib/verifier_dispatch.py, reviewing S2cwt conformance, adding a new probe kind, modifying the verifier registry schema, integrating S3cwt with the verifier registration check, building the dispatch-precheck FR1b bolt-on
# seeded_questions:
#   - "Where are the S2cwt conformance tests?"
#   - "test_verifier_dispatch CT-FR1 CT-FR6 INV"
#   - "verifier registry test"
#   - "deliverable-open precheck test"
#   - "verifier sibling shape test judge_verdict atom"
# implements:
#   - spec.verifier-dispatch~c26771f1
# @scry.entry.end -->
"""Conformance tests for spec.verifier-dispatch~c26771f1 (S2cwt).

Each test docstring names the CT(s) and the FR(s)/INV(s) it binds.
Failures are diagnosed against the spec, not the module's
implementation accidents.
"""

from __future__ import annotations

import http.server
import socket
import socketserver
import tempfile
import threading
from pathlib import Path

import pytest
import yaml

from agent.lib.verifier_dispatch import (
    DEFAULT_LLM_JUDGE_INTERVAL_SECONDS,
    MECHANICAL_PROBE_KINDS,
    VERIFIER_WAKE_PROBE_KINDS,
    Family,
    VerifierRegistry,
    callback_message_in_reply_to,
    check_deliverable_open,
    has_un_verdict_yet_callback,
    is_mechanical_probe_kind,
    load_registry,
    parse_registry,
    requires_verifier_wake,
    run_https_probe,
    run_shell_probe,
    validate_evidence_atom_against_registry,
    validate_verifier_sibling_callback,
)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _make_registry(*families: dict) -> tuple[VerifierRegistry | None, list]:
    return parse_registry({"families": list(families)})


def _dashboard_only() -> VerifierRegistry:
    reg, errs = _make_registry(
        {
            "family": "dashboard",
            "working_tracks": ["dashboard-worker"],
            "verifier_track": "dashboard-verifier",
            "notes": "fixture",
        }
    )
    assert reg is not None, errs
    return reg


# --------------------------------------------------------------------------
# CT-FR1 — registry shape + bad-shape rejection
# --------------------------------------------------------------------------


def test_ct_fr1_minimal_registry_loads():
    """CT-FR1 (FR1, DR1) — single-family registry loads and is queryable."""
    reg, errs = _make_registry(
        {
            "family": "dashboard",
            "working_tracks": ["dashboard-worker"],
            "verifier_track": "dashboard-verifier",
        }
    )
    assert errs == []
    assert reg is not None
    f = reg.find_by_family("dashboard")
    assert f is not None
    assert f.working_tracks == ("dashboard-worker",)
    assert f.verifier_track == "dashboard-verifier"
    assert reg.find_by_working_track("dashboard-worker") is f
    assert reg.find_by_verifier_track("dashboard-verifier") is f


def test_ct_fr1_top_level_must_be_mapping():
    """CT-FR1 (FR1) — list-shaped registry rejected (must be mapping
    with 'families' key)."""
    reg, errs = parse_registry(["not-a-mapping"])
    assert reg is None
    assert any(e.code == "registry.not-mapping" for e in errs)


def test_ct_fr1_top_level_must_have_families_key():
    """CT-FR1 (FR1) — mapping without 'families' key rejected."""
    reg, errs = parse_registry({"other": "key"})
    assert reg is None
    assert any(e.code == "registry.missing-families-key" for e in errs)


def test_ct_fr1_load_from_disk(tmp_path: Path):
    """CT-FR1 (FR1, DR1) — load_registry round-trips a YAML file."""
    p = tmp_path / "verifier-registry.yaml"
    p.write_text(
        yaml.safe_dump(
            {
                "families": [
                    {
                        "family": "crimes",
                        "working_tracks": ["crimes-content-worker"],
                        "verifier_track": "crimes-verifier",
                    }
                ]
            }
        )
    )
    reg, errs = load_registry(p)
    assert errs == []
    assert reg is not None
    assert reg.find_by_family("crimes") is not None


def test_ct_fr1_missing_file_reports_error():
    """CT-FR1 (FR1) — missing registry file emits structured error,
    not a Python exception."""
    reg, errs = load_registry("/tmp/does-not-exist-cwt-test.yaml")
    assert reg is None
    assert any(e.code == "registry.file-missing" for e in errs)


def test_ct_fr1_bad_yaml_reports_error(tmp_path: Path):
    """CT-FR1 (FR1) — malformed YAML emits structured parse error."""
    p = tmp_path / "verifier-registry.yaml"
    p.write_text("families: [\n  - {family: dashboard, working_tracks: [a, b\n")
    reg, errs = load_registry(p)
    assert reg is None
    assert any(e.code == "registry.bad-yaml" for e in errs)


def test_ct_fr1_family_slug_must_match_regex():
    """CT-FR1 (FR1) — family slug must match [a-z0-9-]+."""
    reg, errs = _make_registry(
        {
            "family": "Dashboard!",
            "working_tracks": ["dashboard-worker"],
            "verifier_track": "dashboard-verifier",
        }
    )
    assert reg is None
    assert any(e.code == "family.bad-slug" for e in errs)


# --------------------------------------------------------------------------
# CT-FR2 — verifier sibling output shape
# --------------------------------------------------------------------------


def _good_sibling_frontmatter() -> dict:
    return {
        "schema_version": 1,
        "id": "verdict-uuid-1",
        "from": "dashboard-verifier",
        "to": "originator",
        "at": "2026-05-21T11:00:00Z",
        "kind": "callback",
        "subject": "verdict: pass — dashboard rev-5 shipped",
        "in_reply_to": "aaaa-bbbb",
        "proof": {
            "deliverable_id": "deliverable.dash-rev5~7a8b9c0d",
            "probe_kind": "llm-judge",
            "probe_run_at": "2026-05-21T10:59:50Z",
            "evidence": [
                {
                    "kind": "judge_verdict",
                    "verdict": "pass",
                    "rationale": "screenshot matches acceptance text",
                    "judge_model": "claude-opus-4-7",
                    "observer": "verifier-dashboard-verifier",
                    "observed_at": "2026-05-21T10:59:55Z",
                }
            ],
            "self_assessment": "passes",
            "notes": "verifier OK",
        },
    }


def test_ct_fr2_minimal_sibling_passes():
    """CT-FR2 (FR2, DR2) — well-formed verifier sibling validates."""
    reg = _dashboard_only()
    errs = validate_verifier_sibling_callback(
        _good_sibling_frontmatter(), registry=reg
    )
    assert errs == [], errs


def test_ct_fr2_missing_in_reply_to():
    """CT-FR2 (FR2) — sibling without in_reply_to rejected."""
    fm = _good_sibling_frontmatter()
    fm.pop("in_reply_to")
    errs = validate_verifier_sibling_callback(fm)
    assert any(e.code == "verifier-sibling.missing-in-reply-to" for e in errs)


def test_ct_fr2_empty_in_reply_to():
    """CT-FR2 (FR2) — empty-string in_reply_to rejected."""
    fm = _good_sibling_frontmatter()
    fm["in_reply_to"] = ""
    errs = validate_verifier_sibling_callback(fm)
    assert any(e.code == "verifier-sibling.bad-in-reply-to" for e in errs)


def test_ct_fr2_bad_envelope_kind():
    """CT-FR2 (FR2) — kind: report on a sibling is rejected."""
    fm = _good_sibling_frontmatter()
    fm["kind"] = "report"
    errs = validate_verifier_sibling_callback(fm)
    assert any(e.code == "verifier-sibling.bad-envelope-kind" for e in errs)


def test_ct_fr2_observer_must_match_from_field():
    """CT-FR2 (FR2) — verdict atom observer must equal verifier-<from>."""
    fm = _good_sibling_frontmatter()
    fm["proof"]["evidence"][0]["observer"] = "verifier-some-other-verifier"
    errs = validate_verifier_sibling_callback(fm)
    assert any(
        e.code == "verifier-sibling.observer-mismatches-from" for e in errs
    )


def test_ct_fr2_unregistered_verifier_rejected_when_registry_supplied():
    """CT-FR2 (FR2, FR1) — unregistered from-track rejected against registry."""
    reg = _dashboard_only()
    fm = _good_sibling_frontmatter()
    fm["from"] = "rogue-verifier"
    fm["proof"]["evidence"][0]["observer"] = "verifier-rogue-verifier"
    errs = validate_verifier_sibling_callback(fm, registry=reg)
    assert any(e.code == "verifier-sibling.unregistered-verifier" for e in errs)


# --------------------------------------------------------------------------
# CT-FR3 — dispatcher-run mechanical probes
# --------------------------------------------------------------------------


def test_ct_fr3_shell_probe_exit_zero():
    """CT-FR3 (FR3 shell) — command exit 0 emits passes evidence."""
    pe = run_shell_probe(command="echo hello-cwt && true")
    assert pe.evidence["kind"] == "command_output"
    assert pe.evidence["observer"] == "dispatcher-probe"
    assert pe.evidence["exit_code"] == 0
    assert "hello-cwt" in pe.evidence["stdout"]
    assert pe.self_assessment == "passes"


def test_ct_fr3_shell_probe_nonzero_exit_fails():
    """CT-FR3 (FR3 shell) — non-zero exit yields fails self_assessment."""
    pe = run_shell_probe(command="exit 7")
    assert pe.evidence["exit_code"] == 7
    assert pe.self_assessment == "fails"


def test_ct_fr3_shell_probe_timeout_fails():
    """CT-FR3 (FR3 shell) — command exceeding timeout reports fails."""
    pe = run_shell_probe(command="sleep 5", timeout_seconds=1)
    assert pe.self_assessment == "fails"
    assert pe.evidence["exit_code"] != 0


def _make_https_server(payload: bytes) -> tuple[str, threading.Thread, socketserver.TCPServer]:
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args, **kwargs):  # silence
            pass

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    srv = socketserver.TCPServer(("127.0.0.1", port), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return f"http://127.0.0.1:{port}/health", t, srv


def test_ct_fr3_https_probe_substring_matched():
    """CT-FR3 (FR3 https) — substring present in body yields matched=true."""
    url, _t, srv = _make_https_server(b"status ok deployed v0.5.1")
    try:
        pe = run_https_probe(url=url, substring="ok")
        assert pe.evidence["kind"] == "live_url_substring"
        assert pe.evidence["matched"] is True
        assert pe.evidence["observer"] == "dispatcher-probe"
        assert pe.self_assessment == "passes"
    finally:
        srv.shutdown()
        srv.server_close()


def test_ct_fr3_https_probe_substring_missing():
    """CT-FR3 (FR3 https) — substring absent yields matched=false / fails."""
    url, _t, srv = _make_https_server(b"different body")
    try:
        pe = run_https_probe(url=url, substring="missing-string")
        assert pe.evidence["matched"] is False
        assert pe.self_assessment == "fails"
    finally:
        srv.shutdown()
        srv.server_close()


def test_ct_fr3_https_probe_transport_error_fails():
    """CT-FR3 (FR3 https) — unreachable URL emits fails with notes."""
    pe = run_https_probe(url="http://127.0.0.1:1/never", substring="x")
    assert pe.self_assessment == "fails"
    assert "notes" in pe.evidence


# --------------------------------------------------------------------------
# CT-FR4 — verifier-run vs dispatcher-run routing
# --------------------------------------------------------------------------


def test_ct_fr4_mechanical_probe_kinds():
    """CT-FR4 (FR4, DR3 v0.1.1) — shell/https routed to dispatcher,
    llm-judge to verifier wake, composite to neither. artifact-reference
    removed from mechanical set per v0.1.1."""
    for k in ("shell", "https"):
        assert is_mechanical_probe_kind(k)
        assert not requires_verifier_wake(k)
    # artifact-reference no longer mechanical (v0.1.1)
    assert not is_mechanical_probe_kind("artifact-reference")
    assert requires_verifier_wake("llm-judge")
    assert not is_mechanical_probe_kind("llm-judge")
    # composite is reserved; routing predicates return False (S1cwt
    # validation rejects composite at parse time).
    assert not is_mechanical_probe_kind("composite")
    assert not requires_verifier_wake("composite")


def test_ct_fr4_default_cadence_is_hourly():
    """CT-FR4 (FR7) — llm-judge default cadence is 3600s."""
    assert DEFAULT_LLM_JUDGE_INTERVAL_SECONDS == 3600


# --------------------------------------------------------------------------
# CT-FR5 — dispatch-precheck FR1b bolt-on signal
# --------------------------------------------------------------------------


def test_ct_fr5_inbox_with_un_verdict_yet_callback_signals_fire():
    """CT-FR5 (FR5) — a callback with no sibling reply produces fire-signal."""
    inbox = [
        {
            "kind": "callback",
            "id": "incoming-1",
            "in_reply_to": None,
        }
    ]
    assert has_un_verdict_yet_callback(inbox) is True


def test_ct_fr5_inbox_with_replied_callback_does_not_signal():
    """CT-FR5 (FR5) — a callback whose id is referenced by a sibling
    reply does NOT produce a fire-signal."""
    inbox = [
        {
            "kind": "callback",
            "id": "incoming-1",
        },
        {
            "kind": "callback",
            "id": "verdict-1",
            "in_reply_to": "incoming-1",
        },
    ]
    assert has_un_verdict_yet_callback(inbox) is False


def test_ct_fr5_inbox_only_verdicts_does_not_signal():
    """CT-FR5 (FR5) — an inbox containing only sibling-reply callbacks
    (each with in_reply_to populated) does not produce a fire-signal."""
    inbox = [
        {
            "kind": "callback",
            "id": "verdict-1",
            "in_reply_to": "incoming-1",
        }
    ]
    assert has_un_verdict_yet_callback(inbox) is False


def test_ct_fr5_non_callback_messages_ignored():
    """CT-FR5 (FR5) — non-callback messages do not contribute to the
    signal."""
    inbox = [
        {"kind": "report", "id": "report-1"},
        {"kind": "broadcast", "id": "broadcast-1"},
    ]
    assert has_un_verdict_yet_callback(inbox) is False


def test_ct_fr5_in_reply_to_extracted():
    """CT-FR5 (FR5) — helper extracts in_reply_to when present."""
    assert callback_message_in_reply_to({"in_reply_to": "abc"}) == "abc"
    assert callback_message_in_reply_to({"in_reply_to": ""}) is None
    assert callback_message_in_reply_to({}) is None
    assert callback_message_in_reply_to(None) is None


# --------------------------------------------------------------------------
# CT-FR6 — deliverable-open precheck (4 sub-cases)
# --------------------------------------------------------------------------


def test_ct_fr6_verifier_self_open_rejected():
    """CT-FR6.1 (FR6, INV-VERIFIER-NO-SELF-CERT) — the verifier_track
    opening an acceptance-bearing deliverable is rejected."""
    reg = _dashboard_only()
    errs = check_deliverable_open(
        opening_track="dashboard-verifier",
        probe_kind="llm-judge",
        registry=reg,
    )
    assert any(
        e.code == "deliverable-open.verifier-self-cert" for e in errs
    )


def test_ct_fr6_working_track_with_llm_judge_succeeds():
    """CT-FR6.2 (FR6) — working track of a family with a registered
    verifier opens llm-judge deliverable successfully."""
    reg = _dashboard_only()
    errs = check_deliverable_open(
        opening_track="dashboard-worker",
        probe_kind="llm-judge",
        registry=reg,
    )
    assert errs == [], errs


def test_ct_fr6_unregistered_observer_rejected():
    """CT-FR6.3 (FR6, FR1) — evidence atom with verifier-<unregistered>
    observer rejected at S2cwt ingestion."""
    reg = _dashboard_only()
    bad_atom = {
        "kind": "judge_verdict",
        "verdict": "pass",
        "rationale": "rogue claim",
        "judge_model": "claude-opus-4-7",
        "observer": "verifier-no-such-track",
        "observed_at": "2026-05-21T11:00:00Z",
    }
    errs = validate_evidence_atom_against_registry(bad_atom, reg)
    assert any(
        e.code == "evidence.unregistered-verifier-track" for e in errs
    )


def test_ct_fr6_registered_observer_passes():
    """CT-FR6.4 (FR6, FR1) — evidence atom with a registered
    verifier-<track> observer passes the S2cwt registration check."""
    reg = _dashboard_only()
    good_atom = {
        "kind": "judge_verdict",
        "verdict": "pass",
        "rationale": "OK",
        "judge_model": "claude-opus-4-7",
        "observer": "verifier-dashboard-verifier",
        "observed_at": "2026-05-21T11:00:00Z",
    }
    assert validate_evidence_atom_against_registry(good_atom, reg) == []


def test_ct_fr6_working_track_unregistered_rejected():
    """CT-FR6 (FR6 sub-1) — a track NOT in any family's working_tracks
    cannot open an acceptance-bearing deliverable."""
    reg = _dashboard_only()
    errs = check_deliverable_open(
        opening_track="stray-track",
        probe_kind=None,
        registry=reg,
    )
    assert any(
        e.code == "deliverable-open.unregistered-working-track"
        for e in errs
    )


# --------------------------------------------------------------------------
# CT-INV-VERIFIER-NO-SELF-CERT — bipartite partition
# --------------------------------------------------------------------------


def test_ct_inv_no_self_cert_verifier_in_own_working_tracks():
    """CT-INV-VERIFIER-NO-SELF-CERT — verifier_track appearing in
    its own family's working_tracks rejected at load."""
    reg, errs = _make_registry(
        {
            "family": "crimes",
            "working_tracks": ["crimes-content-worker", "crimes-verifier"],
            "verifier_track": "crimes-verifier",
        }
    )
    assert reg is None
    assert any(
        e.code == "registry.verifier-in-working-tracks" for e in errs
    )


def test_ct_inv_no_self_cert_verifier_in_other_family_working_tracks():
    """CT-INV-VERIFIER-NO-SELF-CERT — verifier_track appearing as
    another family's working_track is rejected (bipartite partition
    holds globally, not just within-family)."""
    reg, errs = _make_registry(
        {
            "family": "dashboard",
            "working_tracks": ["dashboard-worker"],
            "verifier_track": "shared-verifier",
        },
        {
            "family": "crimes",
            "working_tracks": ["crimes-content-worker", "shared-verifier"],
            "verifier_track": "crimes-verifier",
        },
    )
    assert reg is None
    assert any(
        e.code == "registry.verifier-in-working-tracks" for e in errs
    )


# --------------------------------------------------------------------------
# CT-INV-VERIFIER-REQUIRED — llm-judge family must have verifier
# --------------------------------------------------------------------------


def test_ct_inv_verifier_required_empty_verifier_track_rejects_llm_judge():
    """CT-INV-VERIFIER-REQUIRED — family with empty verifier_track
    cannot open llm-judge deliverable."""
    reg, errs = _make_registry(
        {
            "family": "bark",
            "working_tracks": ["bark-content-worker"],
            "verifier_track": "",
        }
    )
    assert reg is not None and errs == []
    open_errs = check_deliverable_open(
        opening_track="bark-content-worker",
        probe_kind="llm-judge",
        registry=reg,
    )
    assert any(
        e.code == "deliverable-open.verifier-required" for e in open_errs
    )


def test_ct_inv_verifier_required_non_llm_judge_open_succeeds():
    """CT-INV-VERIFIER-REQUIRED — non-llm-judge probe_kind on an
    empty-verifier family is permitted."""
    reg, errs = _make_registry(
        {
            "family": "bark",
            "working_tracks": ["bark-content-worker"],
            "verifier_track": "",
        }
    )
    assert reg is not None and errs == []
    assert (
        check_deliverable_open(
            opening_track="bark-content-worker",
            probe_kind="https",
            registry=reg,
        )
        == []
    )


# --------------------------------------------------------------------------
# CT-INV-VERIFIER-ONE-OUTPUT — exactly one verdict atom
# --------------------------------------------------------------------------


def test_ct_inv_one_output_zero_verdict_atoms_rejected():
    """CT-INV-VERIFIER-ONE-OUTPUT — sibling with no judge_verdict
    atom is rejected (e.g. verifier emitted only supplementary
    command_output evidence)."""
    fm = _good_sibling_frontmatter()
    fm["proof"]["evidence"] = [
        {
            "kind": "command_output",
            "command": "echo ok",
            "stdout": "ok",
            "exit_code": 0,
            "observer": "verifier-dashboard-verifier",
            "observed_at": "2026-05-21T10:59:55Z",
        }
    ]
    errs = validate_verifier_sibling_callback(fm)
    assert any(e.code == "verifier-sibling.no-verdict-atom" for e in errs)


def test_ct_inv_one_output_two_verdict_atoms_rejected():
    """CT-INV-VERIFIER-ONE-OUTPUT — sibling with two verdict atoms
    rejected (multiple verdicts per dispatch event forbidden)."""
    fm = _good_sibling_frontmatter()
    fm["proof"]["evidence"].append(
        {
            "kind": "judge_verdict",
            "verdict": "pass",
            "rationale": "second verdict",
            "judge_model": "claude-opus-4-7",
            "observer": "verifier-dashboard-verifier",
            "observed_at": "2026-05-21T10:59:55Z",
        }
    )
    errs = validate_verifier_sibling_callback(fm)
    assert any(
        e.code == "verifier-sibling.multiple-verdict-atoms" for e in errs
    )


def test_ct_inv_one_output_supplementary_atoms_allowed():
    """CT-INV-VERIFIER-ONE-OUTPUT (DR3) — supplementary evidence
    atoms alongside the required verdict are permitted."""
    fm = _good_sibling_frontmatter()
    fm["proof"]["evidence"].append(
        {
            "kind": "command_output",
            "command": "curl https://dash/check",
            "stdout": "ok",
            "exit_code": 0,
            "observer": "verifier-dashboard-verifier",
            "observed_at": "2026-05-21T10:59:55Z",
        }
    )
    errs = validate_verifier_sibling_callback(fm)
    # Only the verdict-count rule matters here; sibling has exactly
    # one judge_verdict atom + one supplementary command_output atom.
    assert not any(
        e.code
        in {
            "verifier-sibling.no-verdict-atom",
            "verifier-sibling.multiple-verdict-atoms",
        }
        for e in errs
    )


# --------------------------------------------------------------------------
# CT-INV-REGISTRY-UNIQUENESS — slugs unique, working_tracks disjoint
# --------------------------------------------------------------------------


def test_ct_inv_uniqueness_duplicate_family_slugs():
    """CT-INV-REGISTRY-UNIQUENESS — two entries with same family slug
    rejected at load."""
    reg, errs = _make_registry(
        {
            "family": "dashboard",
            "working_tracks": ["dashboard-worker"],
            "verifier_track": "dashboard-verifier",
        },
        {
            "family": "dashboard",
            "working_tracks": ["dashboard-worker-002"],
            "verifier_track": "dashboard-verifier-2",
        },
    )
    assert reg is None
    assert any(e.code == "family.duplicate-slug" for e in errs)


def test_ct_inv_uniqueness_working_track_in_two_families():
    """CT-INV-REGISTRY-UNIQUENESS — a track appearing in two families'
    working_tracks rejected at load."""
    reg, errs = _make_registry(
        {
            "family": "dashboard",
            "working_tracks": ["shared-worker"],
            "verifier_track": "dashboard-verifier",
        },
        {
            "family": "crimes",
            "working_tracks": ["shared-worker"],
            "verifier_track": "crimes-verifier",
        },
    )
    assert reg is None
    assert any(e.code == "family.working-track-duplicate" for e in errs)


def test_ct_inv_uniqueness_constants_are_sets():
    """Sanity — module-level sets are frozen/immutable for safety."""
    assert isinstance(MECHANICAL_PROBE_KINDS, frozenset)
    assert isinstance(VERIFIER_WAKE_PROBE_KINDS, frozenset)


# --------------------------------------------------------------------------
# Additional smoke: end-to-end shape using a tmp registry
# --------------------------------------------------------------------------


def test_load_from_disk_then_query(tmp_path: Path):
    """Smoke (FR1 + queries) — round-trip through disk plus queries."""
    p = tmp_path / "verifier-registry.yaml"
    p.write_text(
        yaml.safe_dump(
            {
                "families": [
                    {
                        "family": "dashboard",
                        "working_tracks": [
                            "dashboard-worker",
                            "dashboard-worker-002",
                        ],
                        "verifier_track": "dashboard-verifier",
                    },
                    {
                        "family": "crimes",
                        "working_tracks": ["crimes-content-worker"],
                        "verifier_track": "crimes-verifier",
                    },
                ]
            }
        )
    )
    reg, errs = load_registry(p)
    assert errs == []
    assert reg is not None
    assert reg.is_working_track("dashboard-worker-002")
    assert reg.is_verifier_track("crimes-verifier")
    assert not reg.is_verifier_track("dashboard-worker")
    assert "dashboard-verifier" in reg.all_verifier_tracks()
    assert "dashboard-worker" in reg.all_working_tracks()


def test_family_dataclass_is_frozen():
    """Sanity — Family is immutable (defensive: registry consumers
    cache references)."""
    f = Family(family="x", working_tracks=("a",), verifier_track="x-v")
    with pytest.raises(Exception):
        f.family = "y"  # type: ignore[misc]
