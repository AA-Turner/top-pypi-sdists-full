# @scry.entry
# id: code.test-acceptance-schema~724d5190
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:tests"
#   - "tests"
#   - "topic:goal-pursuit"
#   - "goal-pursuit"
#   - "topic:acceptance-criteria"
#   - "acceptance-criteria"
#   - "topic:probe"
#   - "probe"
#   - "kind:code"
# summary: >
#   Conformance tests for spec.acceptance-criteria~3d347b94 (S1gp).
#   Covers CT1 (schema shape, INV-3 enum refusal, INV-1 ambient
#   refusal), CT2 (shell-probe met/unmet/timeout), and CT3 (https
#   non-2xx/network-failure plus http:// refusal at marker write).
#   Uses pytest. Shell probes run real subprocesses against /bin/sh;
#   https probes use a localhost http.server fixture for the 503
#   case and a deliberately unresolvable host for the DNS-failure
#   case. The http://insecure URL refusal is exercised at validator
#   call time, not at probe execution.
#   Also: test_acceptance_schema, S1gp tests, CT1 schema, CT2 shell,
#   CT3 https, probe execution tests, validate_acceptance_block,
#   run_probe, shell exit 0 7, sleep timeout SIGTERM, https 503
#   localhost, DNS NXDOMAIN, http:// refusal validate-time.
# rationale: >
#   Goal-pursuit lineage requires conformance evidence per the
#   directive teeth: do not report "done" without passing CTs. This
#   suite is the executable evidence for S1gp data layer.
# applies: validating the acceptance schema implementation, exercising shell probe behavior, exercising https probe behavior, refusing http:// at marker write time, refusing acceptance on ambient buckets, refusing non-enum probe.kind
# seeded_questions:
#   - "Where are the S1gp conformance tests?"
#   - "How does test_acceptance_schema cover CT1 CT2 CT3?"
#   - "Acceptance schema test pytest"
#   - "Shell probe timeout test SIGTERM"
#   - "HTTPS probe 503 test localhost"
# @scry.entry.end

"""Tests for agent.runtime.deliverable.k_acceptance.

Conformance binds:
  CT1 — FR1 schema + INV-3 enum + INV-1 ambient refusal
  CT2 — FR2 shell-probe execution (met / unmet / timeout)
  CT3 — FR2 https-probe execution (non-2xx / DNS failure /
        http:// refusal at validator)
"""

from __future__ import annotations

import http.server
import socket
import threading
import time
from contextlib import contextmanager
from typing import Iterator

import pytest

from agent.runtime.deliverable.k_acceptance import (
    ALLOWED_PROBE_KINDS,
    AcceptanceValidationError,
    EscalationWriteError,
    ProbeVerdict,
    build_escalation_body,
    escalation_filename,
    find_existing_escalation,
    parse_acceptance,
    run_probe,
    validate_acceptance_block,
    write_originator_escalation,
)


# ------------------------------------------------------------------
# Helpers / fixtures
# ------------------------------------------------------------------


def _scoped_extras(**acceptance_kwargs) -> dict:
    """Build an extras dict for a scoped deliverable, with the
    acceptance subdict overridden by kwargs."""
    acceptance = {
        "probe": {
            "kind": "https",
            "spec": "https://dashboard.reflecttech.ai/health",
            "timeout_seconds": 30,
        },
        "interval_seconds": 300,
        "unmet_probe_counter": 0,
        "unmet_probe_threshold": 5,
    }
    acceptance.update(acceptance_kwargs)
    return {
        "shape": "scoped",
        "track": "dashboard-worker",
        "lifecycle": "active",
        "opened_at": "2026-05-21T11:00:00Z",
        "acceptance": acceptance,
    }


@contextmanager
def _local_http_server(status_code: int, body: bytes) -> Iterator[str]:
    """Spin up a localhost http server returning a fixed status +
    body. Yields the base URL. Note: this serves http://, not
    https:// — only used for tests that bypass the validator
    (which would refuse http://) by calling the executor directly
    on an https URL that resolves to localhost OR by patching the
    URL prefix. For the tests below we instead use a deliberately
    unresolvable https host to exercise the URLError path. The
    plain-http server here is a fallback for future tests that
    want a richer fixture surface."""

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (stdlib name)
            self.send_response(status_code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args, **_kwargs):
            return  # silence

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    server = http.server.HTTPServer(("127.0.0.1", port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


# ------------------------------------------------------------------
# CT1 — schema shape conformance + INV-1/INV-3 refusal
# ------------------------------------------------------------------


def test_ct1_acceptance_block_round_trip_https_https() -> None:
    """The FR1 worked example shape MUST validate."""
    extras = _scoped_extras()
    # Must not raise.
    validate_acceptance_block(extras)

    # parse_acceptance returns the dict.
    block = parse_acceptance(extras)
    assert block is not None
    assert block["probe"]["kind"] == "https"
    assert block["unmet_probe_counter"] == 0
    assert block["unmet_probe_threshold"] == 5


def test_ct1_default_threshold_value_is_five() -> None:
    """Per FR1 the default threshold value is 5 (the worked example
    uses it)."""
    from agent.runtime.deliverable.k_acceptance import THRESHOLD_DEFAULT
    assert THRESHOLD_DEFAULT == 5


def test_ct1_inv3_probe_kind_magic_rejected() -> None:
    """INV-3: probe.kind not in {shell,https} MUST be rejected."""
    extras = _scoped_extras()
    extras["acceptance"]["probe"]["kind"] = "magic"
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "INV-3" in str(exc.value)
    assert "magic" in str(exc.value)


def test_ct1_inv1_ambient_with_acceptance_rejected() -> None:
    """INV-1: ambient bucket with acceptance MUST be rejected."""
    extras = _scoped_extras()
    extras["shape"] = "ambient"
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "INV-1" in str(exc.value)


def test_ct1_dr1_acceptance_absent_is_permitted() -> None:
    """DR1: extras.acceptance MAY be absent on any shape."""
    extras = {
        "shape": "ambient",
        "track": "spec-writer",
        "lifecycle": "active",
        "opened_at": "2026-05-21T11:00:00Z",
    }
    # Must not raise — DR1.
    validate_acceptance_block(extras)
    assert parse_acceptance(extras) is None


def test_ct1_timeout_out_of_range_rejected() -> None:
    """FR1: timeout_seconds MUST be in [1, 600]."""
    for bad in (0, -1, 601, 99999):
        extras = _scoped_extras()
        extras["acceptance"]["probe"]["timeout_seconds"] = bad
        with pytest.raises(AcceptanceValidationError) as exc:
            validate_acceptance_block(extras)
        assert "timeout_seconds" in str(exc.value)


def test_ct1_missing_required_keys_rejected() -> None:
    """FR1: required keys MUST be present when block present."""
    extras = _scoped_extras()
    del extras["acceptance"]["interval_seconds"]
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "interval_seconds" in str(exc.value)

    extras = _scoped_extras()
    del extras["acceptance"]["probe"]["timeout_seconds"]
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "timeout_seconds" in str(exc.value)


def test_ct1_counter_negative_rejected() -> None:
    """FR1: unmet_probe_counter MUST be >= 0."""
    extras = _scoped_extras(unmet_probe_counter=-1)
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "unmet_probe_counter" in str(exc.value)


def test_ct1_threshold_zero_rejected() -> None:
    """FR1: unmet_probe_threshold MUST be >= 1."""
    extras = _scoped_extras(unmet_probe_threshold=0)
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "unmet_probe_threshold" in str(exc.value)


def test_ct1_shell_multiline_spec_rejected() -> None:
    """FR1: shell probe spec MUST be a single line (no newlines)."""
    extras = _scoped_extras()
    extras["acceptance"]["probe"] = {
        "kind": "shell",
        "spec": "echo hi\necho bye",
        "timeout_seconds": 5,
    }
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "single-line" in str(exc.value)


def test_ct1_last_verdict_unmet_requires_evidence() -> None:
    """FR1: last_verdict=='unmet' requires last_unmet_evidence."""
    extras = _scoped_extras()
    extras["acceptance"]["last_verdict"] = "unmet"
    extras["acceptance"]["last_probed_at"] = "2026-05-21T11:00:00Z"
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "last_unmet_evidence" in str(exc.value)


def test_ct1_allowed_probe_kinds_is_closed_enum() -> None:
    """INV-3 (sanity): the enum is exactly {shell,https} in v0.1.0."""
    assert ALLOWED_PROBE_KINDS == ("shell", "https")


# ------------------------------------------------------------------
# CT2 — shell-probe execution
# ------------------------------------------------------------------


def test_ct2_shell_probe_exit_zero_is_met() -> None:
    """FR2: shell probe with `exit 0` returns met."""
    verdict = run_probe({
        "kind": "shell",
        "spec": "exit 0",
        "timeout_seconds": 5,
    })
    assert verdict.verdict == "met"
    assert verdict.evidence == ""
    # started_at is ISO 8601 UTC.
    assert verdict.started_at.endswith("Z")


def test_ct2_shell_probe_exit_seven_is_unmet_with_evidence() -> None:
    """FR2: shell probe with `exit 7` returns unmet, evidence carries
    the exit code."""
    verdict = run_probe({
        "kind": "shell",
        "spec": "echo hello >&2; exit 7",
        "timeout_seconds": 5,
    })
    assert verdict.verdict == "unmet"
    # Evidence carries the exit code per FR2.
    assert "7" in verdict.evidence


def test_ct2_shell_probe_timeout_is_unmet() -> None:
    """FR2/INV-6: shell probe that exceeds timeout is killed and
    verdict is unmet."""
    start = time.monotonic()
    verdict = run_probe({
        "kind": "shell",
        "spec": "sleep 10",
        "timeout_seconds": 1,
    })
    elapsed = time.monotonic() - start
    assert verdict.verdict == "unmet"
    assert "timeout" in verdict.evidence.lower()
    # Must have actually killed within the grace window — bounded.
    # The 5s grace + 2s recovery + 1s probe = 8s upper bound; allow
    # generous slack for slow CI.
    assert elapsed < 12.0, f"probe took {elapsed:.2f}s — runaway"


# ------------------------------------------------------------------
# CT3 — https-probe execution
# ------------------------------------------------------------------


def test_ct3_https_probe_dns_failure_is_unmet() -> None:
    """FR2: https probe against an unresolvable host returns unmet
    with a network-failure fingerprint."""
    verdict = run_probe({
        "kind": "https",
        "spec": "https://example.invalid/health",
        "timeout_seconds": 5,
    })
    assert verdict.verdict == "unmet"
    # URLError class signature appears in evidence per FR2.
    assert verdict.evidence
    # The fingerprint references the failure class; we accept
    # URLError or a DNS-class hint.
    ev = verdict.evidence.lower()
    assert (
        "urlerror" in ev
        or "name or service not known" in ev
        or "nodename nor servname" in ev
        or "nxdomain" in ev
        or "no address associated" in ev
    ), f"evidence missing network-failure fingerprint: {verdict.evidence!r}"


def test_ct3_http_plain_url_refused_at_validator() -> None:
    """FR2: http:// (plain) MUST be refused at marker write time —
    not at probe execution. Tests the validator path."""
    extras = _scoped_extras()
    extras["acceptance"]["probe"] = {
        "kind": "https",
        "spec": "http://insecure.example/health",
        "timeout_seconds": 5,
    }
    with pytest.raises(AcceptanceValidationError) as exc:
        validate_acceptance_block(extras)
    assert "https://" in str(exc.value)


def test_ct3_https_probe_unmet_carries_status_and_first_line() -> None:
    """FR2: a non-2xx response carries '<status>: <first-line>' as
    evidence. Uses a localhost http.server returning 503 (we exercise
    the run_probe path by overriding the URL scheme through a
    helper — the validator is not invoked here)."""
    body = b"upstream unreachable\nmore details on next line"
    with _local_http_server(status_code=503, body=body) as base_url:
        # run_probe is scheme-agnostic at execution time; the
        # https-only refusal is at the validator. Bypass the
        # validator deliberately for this execution test.
        verdict = run_probe({
            "kind": "https",
            "spec": base_url + "/health",
            "timeout_seconds": 5,
        })
    assert verdict.verdict == "unmet"
    assert verdict.evidence.startswith("503:") or "503" in verdict.evidence
    assert "upstream unreachable" in verdict.evidence


def test_ct3_https_probe_2xx_is_met() -> None:
    """FR2: a 2xx response → met."""
    with _local_http_server(status_code=200, body=b"ok") as base_url:
        verdict = run_probe({
            "kind": "https",
            "spec": base_url + "/health",
            "timeout_seconds": 5,
        })
    assert verdict.verdict == "met"
    assert verdict.evidence == ""


def test_run_probe_unknown_kind_raises() -> None:
    """Defensive guard: unknown kind raises (caller is expected to
    have validated first)."""
    with pytest.raises(ValueError) as exc:
        run_probe({
            "kind": "magic",
            "spec": "anything",
            "timeout_seconds": 1,
        })
    assert "magic" in str(exc.value)


# ------------------------------------------------------------------
# CT7 — Escalation idempotency (FR6 / FR6.1 / FR6.2 / FR6.3 / INV-5)
# ------------------------------------------------------------------


import pathlib  # noqa: E402  (import at use site to keep CT7 self-contained)


def _make_originator_inbox(tmp_path: pathlib.Path) -> pathlib.Path:
    """Build the FR6.2 directory layout: inbox/ + inbox/.consumed/."""
    inbox = tmp_path / "originator-inbox"
    inbox.mkdir()
    (inbox / ".consumed").mkdir()
    return inbox


_SAMPLE_DRIFT = {
    "deliverable_id": "deliverable.bulk-poll-5xx~abc12345",
    "drift_at": "2026-05-21T10-24-06Z",
    "owning_track": "main",
    "probe": {
        "kind": "https",
        "spec": "https://dashboard.reflecttech.ai/health",
        "timeout_seconds": 30,
    },
    "unmet_probe_counter": 5,
    "unmet_probe_threshold": 5,
    "last_unmet_evidence": "503: upstream unreachable",
}


def test_ct7_filename_convention() -> None:
    """FR6.1: filename is `{drift_at}-gp-drift-{deliverable_id}.md`."""
    fname = escalation_filename(
        _SAMPLE_DRIFT["drift_at"],
        _SAMPLE_DRIFT["deliverable_id"],
    )
    assert fname == (
        "2026-05-21T10-24-06Z-gp-drift-"
        "deliverable.bulk-poll-5xx~abc12345.md"
    )


def test_ct7_writes_when_no_match(tmp_path: pathlib.Path) -> None:
    """FR6: a fresh drift event writes a new escalation file."""
    inbox = _make_originator_inbox(tmp_path)
    written = write_originator_escalation(
        originator_inbox_dir=inbox,
        **_SAMPLE_DRIFT,
    )
    assert written is not None
    assert written.exists()
    fname = escalation_filename(
        _SAMPLE_DRIFT["drift_at"],
        _SAMPLE_DRIFT["deliverable_id"],
    )
    assert written.name == fname

    body = written.read_text(encoding="utf-8")
    # Frontmatter present + correct shape (FR6).
    assert body.startswith("---\n")
    assert f"from: {_SAMPLE_DRIFT['owning_track']}\n" in body
    assert "to: originator\n" in body
    assert "kind: request\n" in body
    assert f"at: {_SAMPLE_DRIFT['drift_at']}\n" in body
    # Body carries the verbatim probe spec + evidence + counter.
    assert _SAMPLE_DRIFT["probe"]["spec"] in body
    assert _SAMPLE_DRIFT["last_unmet_evidence"] in body
    assert "5 / 5" in body
    # Recommended-action options (a)/(b)/(c) verbatim per FR6.
    assert "(a) re-open" in body
    assert "(b) supersede" in body
    assert "(c) close it manually" in body


def test_ct7_case_a_active_inbox_idempotent(
    tmp_path: pathlib.Path,
) -> None:
    """CT7 Case A: a pre-existing escalation file in the active
    inbox is detected and NOT overwritten on retry."""
    inbox = _make_originator_inbox(tmp_path)
    # First write — produces the file.
    first = write_originator_escalation(
        originator_inbox_dir=inbox,
        **_SAMPLE_DRIFT,
    )
    assert first is not None
    first_mtime = first.stat().st_mtime
    first_body = first.read_text(encoding="utf-8")

    # Tiny sleep so mtime would visibly change on overwrite.
    time.sleep(0.05)

    # Retry: same drift event.
    second = write_originator_escalation(
        originator_inbox_dir=inbox,
        **_SAMPLE_DRIFT,
    )
    assert second is not None
    # Same path returned (idempotent).
    assert second == first
    # File unchanged: byte-identical body, mtime unchanged.
    assert second.read_text(encoding="utf-8") == first_body
    assert second.stat().st_mtime == first_mtime
    # Only one file present in the inbox (no stray temp file).
    inbox_files = [
        p for p in inbox.iterdir() if p.is_file()
    ]
    assert len(inbox_files) == 1


def test_ct7_case_b_consumed_archive_idempotent(
    tmp_path: pathlib.Path,
) -> None:
    """CT7 Case B: a previously emitted escalation that the
    originator has CONSUMED (moved to .consumed/) still suppresses
    re-emission. Active inbox stays empty."""
    inbox = _make_originator_inbox(tmp_path)
    # Simulate prior emission + originator consumption.
    fname = escalation_filename(
        _SAMPLE_DRIFT["drift_at"],
        _SAMPLE_DRIFT["deliverable_id"],
    )
    consumed_path = inbox / ".consumed" / fname
    consumed_path.write_text(
        "frontmatter + body from prior emission\n",
        encoding="utf-8",
    )

    # Retry: substrate restarts and re-enters the drift commit path.
    result = write_originator_escalation(
        originator_inbox_dir=inbox,
        **_SAMPLE_DRIFT,
    )
    assert result == consumed_path
    # Active inbox MUST stay empty (consumption is durable).
    active_files = [
        p for p in inbox.iterdir() if p.is_file()
    ]
    assert active_files == []
    # The consumed file is untouched.
    assert (
        consumed_path.read_text(encoding="utf-8")
        == "frontmatter + body from prior emission\n"
    )


def test_ct7_case_c_re_drift_gets_fresh_escalation(
    tmp_path: pathlib.Path,
) -> None:
    """CT7 Case C: a second, distinct drift event (different
    drift_at timestamp) gets its own escalation. Both files end
    up on disk."""
    inbox = _make_originator_inbox(tmp_path)
    # First drift at T1.
    first = write_originator_escalation(
        originator_inbox_dir=inbox,
        **_SAMPLE_DRIFT,
    )
    assert first is not None
    assert first.exists()

    # Second drift at T2 — same deliverable_id, different drift_at.
    drift2 = {**_SAMPLE_DRIFT, "drift_at": "2026-05-21T12-00-00Z"}
    second = write_originator_escalation(
        originator_inbox_dir=inbox,
        **drift2,
    )
    assert second is not None
    assert second != first
    assert second.exists()

    # Both filenames present + distinct.
    assert first.name != second.name

    # Files in the active inbox (assumes originator has not consumed).
    active_filenames = sorted(
        p.name for p in inbox.iterdir() if p.is_file()
    )
    assert len(active_filenames) == 2
    assert first.name in active_filenames
    assert second.name in active_filenames


def test_ct7_find_existing_active_takes_precedence_over_consumed(
    tmp_path: pathlib.Path,
) -> None:
    """When the same filename exists in both active inbox and
    .consumed/ (pathological state, e.g. mid-move), the active
    file wins the FR6.2 lookup. Ensures the substrate never
    silently emits a duplicate just because .consumed/ is empty."""
    inbox = _make_originator_inbox(tmp_path)
    fname = escalation_filename(
        _SAMPLE_DRIFT["drift_at"],
        _SAMPLE_DRIFT["deliverable_id"],
    )
    active_path = inbox / fname
    consumed_path = inbox / ".consumed" / fname
    active_path.write_text("active version", encoding="utf-8")
    consumed_path.write_text("consumed version", encoding="utf-8")

    found = find_existing_escalation(
        originator_inbox_dir=inbox,
        drift_at=_SAMPLE_DRIFT["drift_at"],
        deliverable_id=_SAMPLE_DRIFT["deliverable_id"],
    )
    assert found == active_path


def test_ct7_build_escalation_body_shape() -> None:
    """Sanity check on build_escalation_body in isolation — used
    by callers that want to render without writing (e.g. a dry-run
    surface for a future CLI)."""
    body = build_escalation_body(
        deliverable_id=_SAMPLE_DRIFT["deliverable_id"],
        drift_at=_SAMPLE_DRIFT["drift_at"],
        owning_track=_SAMPLE_DRIFT["owning_track"],
        probe=_SAMPLE_DRIFT["probe"],
        unmet_probe_counter=5,
        unmet_probe_threshold=5,
        last_unmet_evidence=_SAMPLE_DRIFT["last_unmet_evidence"],
    )
    # Frontmatter shape.
    head, _, rest = body.partition("---\n")
    assert head == ""  # body opens with "---\n"
    fm, _, _ = rest.partition("---\n")
    assert "from: main\n" in fm
    assert "to: originator\n" in fm
    assert "kind: request\n" in fm
    assert (
        f"subject: \"Goal-pursuit drift: "
        f"{_SAMPLE_DRIFT['deliverable_id']} blocked\"\n"
    ) in fm


def test_ct7_missing_inbox_dir_raises(tmp_path: pathlib.Path) -> None:
    """FR6 implementation contract: the originator inbox dir MUST
    exist. Callers do not create it (substrate invariant)."""
    nonexistent = tmp_path / "no-such-inbox"
    with pytest.raises(EscalationWriteError):
        write_originator_escalation(
            originator_inbox_dir=nonexistent,
            **_SAMPLE_DRIFT,
        )


# ------------------------------------------------------------------
# CT4 — Counter lifecycle conformance (FR3, INV-2)
# ------------------------------------------------------------------


from agent.runtime.deliverable.k_acceptance import (  # noqa: E402
    COUNTER_CASE_MET,
    COUNTER_CASE_UNMET_AT_THRESHOLD,
    COUNTER_CASE_UNMET_UNDER_THRESHOLD,
    COUNTER_CASE_UNMET_WITH_PROGRESS,
    CounterOutcome,
    compute_counter_outcome,
    derive_progress_since_last_probe,
    has_non_bookkeeping_file_write,
)


def test_ct4_case_a_met_resets_counter_and_triggers_close() -> None:
    """CT4 first paragraph: counter=2, threshold=5, verdict=met →
    case=met, counter→0, triggers_close=True, triggers_drift=False."""
    outcome = compute_counter_outcome(
        verdict="met",
        has_progress=False,
        current_counter=2,
        threshold=5,
        is_first_probe=False,
    )
    assert outcome.case == COUNTER_CASE_MET
    assert outcome.new_counter == 0
    assert outcome.triggers_close is True
    assert outcome.triggers_drift is False


def test_ct4_case_b_unmet_with_progress_resets_counter() -> None:
    """CT4 second paragraph: counter=2, threshold=5, verdict=unmet,
    has_progress=True → case=unmet-with-progress, counter→0."""
    outcome = compute_counter_outcome(
        verdict="unmet",
        has_progress=True,
        current_counter=2,
        threshold=5,
        is_first_probe=False,
    )
    assert outcome.case == COUNTER_CASE_UNMET_WITH_PROGRESS
    assert outcome.new_counter == 0
    assert outcome.triggers_close is False
    assert outcome.triggers_drift is False


def test_ct4_case_c_unmet_no_progress_under_threshold_increments() -> None:
    """CT4 third paragraph: counter=2, threshold=5, verdict=unmet,
    has_progress=False → counter increments to 3, stays active."""
    outcome = compute_counter_outcome(
        verdict="unmet",
        has_progress=False,
        current_counter=2,
        threshold=5,
        is_first_probe=False,
    )
    assert outcome.case == COUNTER_CASE_UNMET_UNDER_THRESHOLD
    assert outcome.new_counter == 3
    assert outcome.triggers_close is False
    assert outcome.triggers_drift is False


def test_ct4_case_d_at_threshold_triggers_drift() -> None:
    """FR3 case (4): counter=4, threshold=5, verdict=unmet,
    has_progress=False → counter increments to 5,
    triggers_drift=True. Drift transition itself is FR5; this test
    asserts the case is *resolved* correctly."""
    outcome = compute_counter_outcome(
        verdict="unmet",
        has_progress=False,
        current_counter=4,
        threshold=5,
        is_first_probe=False,
    )
    assert outcome.case == COUNTER_CASE_UNMET_AT_THRESHOLD
    assert outcome.new_counter == 5
    assert outcome.triggers_close is False
    assert outcome.triggers_drift is True


def test_ct4_first_probe_suppresses_progress_for_counter_accrual() -> None:
    """FR3 final paragraph: on the first probe (last_probed_at
    absent), an `unmet` verdict MUST be treated as no-progress for
    counter-accrual purposes regardless of any output-progress since
    `opened_at`. Counter accrues from 0 → 1 (case c) not resets via
    case (b)."""
    outcome = compute_counter_outcome(
        verdict="unmet",
        has_progress=True,  # would be case (b) normally
        current_counter=0,
        threshold=5,
        is_first_probe=True,
    )
    assert outcome.case == COUNTER_CASE_UNMET_UNDER_THRESHOLD
    assert outcome.new_counter == 1
    assert outcome.is_first_probe is True


def test_ct4_threshold_overshoot_still_triggers_drift() -> None:
    """If current_counter is already at or above threshold (e.g.
    threshold lowered after the marker was opened), the next unmet+
    no-progress probe MUST still resolve to drift, not to under-
    threshold. Defensive against operator-driven threshold edits."""
    outcome = compute_counter_outcome(
        verdict="unmet",
        has_progress=False,
        current_counter=5,
        threshold=5,
        is_first_probe=False,
    )
    assert outcome.case == COUNTER_CASE_UNMET_AT_THRESHOLD
    assert outcome.new_counter == 6
    assert outcome.triggers_drift is True


def test_ct4_threshold_of_one_drifts_on_first_no_progress_unmet() -> None:
    """threshold=1 means a single unmet+no-progress run is enough to
    drift. Verifies the >= comparison is correct."""
    outcome = compute_counter_outcome(
        verdict="unmet",
        has_progress=False,
        current_counter=0,
        threshold=1,
        is_first_probe=False,
    )
    assert outcome.case == COUNTER_CASE_UNMET_AT_THRESHOLD
    assert outcome.new_counter == 1
    assert outcome.triggers_drift is True


def test_ct4_invalid_verdict_raises() -> None:
    """FR3: verdict outside the enum MUST raise."""
    with pytest.raises(ValueError, match="verdict"):
        compute_counter_outcome(
            verdict="maybe",
            has_progress=False,
            current_counter=0,
            threshold=5,
            is_first_probe=False,
        )


def test_ct4_negative_counter_raises() -> None:
    """FR1 lower bound: counter < 0 MUST raise."""
    with pytest.raises(ValueError, match="current_counter"):
        compute_counter_outcome(
            verdict="unmet",
            has_progress=False,
            current_counter=-1,
            threshold=5,
            is_first_probe=False,
        )


def test_ct4_threshold_below_one_raises() -> None:
    """FR1 lower bound: threshold < 1 MUST raise."""
    with pytest.raises(ValueError, match="threshold"):
        compute_counter_outcome(
            verdict="unmet",
            has_progress=False,
            current_counter=0,
            threshold=0,
            is_first_probe=False,
        )


# ------------------------------------------------------------------
# CT6 — Output-progress derivation conformance (FR4, DR3)
# ------------------------------------------------------------------


def test_ct6_commit_qualifies_as_progress() -> None:
    """CT6 first case: a wake produced a commit attributable to the
    deliverable → progress=yes. A second wake's heartbeat-only
    contribution does NOT downgrade this (any qualifying contribution
    is enough)."""
    assert (
        derive_progress_since_last_probe(
            commits_attributable=1,
            artifact_file_writes=[
                "/agent/runtime/wakes/abc/heartbeat.log",
            ],
        )
        is True
    )


def test_ct6_only_bookkeeping_writes_is_no_progress() -> None:
    """CT6 second case: every contribution lands on the bookkeeping
    exclusion list → progress=no."""
    assert (
        derive_progress_since_last_probe(
            artifact_file_writes=[
                # Per-track canonical path (track-local-reports migration)
                "/home/x/.acp/projects/r/agent/runtime/tracks/main/reports/wake-x.md",
                "/home/x/.acp/projects/r/agent/runtime/wakes/abc/events.jsonl",
                "/home/x/.acp/projects/r/agent/drivers/@local/scry/runtime/heartbeat.log",
            ],
        )
        is False
    )


def test_ct6_absent_contributions_is_no_progress() -> None:
    """CT6 third case: zero attributed wakes between probes →
    progress=no. (An absent contribution is not output-progress.)"""
    assert derive_progress_since_last_probe() is False
    assert (
        derive_progress_since_last_probe(
            artifact_file_writes=[],
            inbox_messages_consumed=[],
            followup_mutations=[],
            commits_attributable=0,
        )
        is False
    )


def test_ct6_inbox_consume_is_progress() -> None:
    """FR4 contribution category 2: inbox consume is non-bookkeeping
    per FR4 even though the path lives under agent/runtime/."""
    assert (
        derive_progress_since_last_probe(
            inbox_messages_consumed=[
                "/agent/runtime/tracks/main/inbox/.consumed/2026-05-21T11-31-12Z-foo.md",
            ],
        )
        is True
    )


def test_ct6_followup_mutation_is_progress() -> None:
    """FR4 contribution category 3: followup file mutation is
    non-bookkeeping per FR4."""
    assert (
        derive_progress_since_last_probe(
            followup_mutations=[
                "/agent/runtime/tracks/main/followup/2026-05-21T11-31-12Z-foo.md",
            ],
        )
        is True
    )


def test_ct6_non_bookkeeping_file_write_is_progress() -> None:
    """FR4 contribution category 4: a file write outside the
    exclusion list → progress=yes."""
    assert (
        derive_progress_since_last_probe(
            artifact_file_writes=[
                "/home/x/.acp/projects/r/agent/projects/foo/src/main.py",
            ],
        )
        is True
    )


def test_ct6_dr3_consumes_lib_dormant_surface() -> None:
    """DR3: the bookkeeping fragments tuple consumed by k_acceptance
    MUST be the same tuple consumed by wake.py's dormant detector.
    Mechanical assertion: both readers import from agent.lib.dormant."""
    from agent.lib.dormant import BOOKKEEPING_FRAGMENTS as canonical
    from agent.runtime.wake import _BOOKKEEPING_FRAGMENTS as wake_view

    assert wake_view is canonical, (
        "wake.py MUST import BOOKKEEPING_FRAGMENTS from "
        "agent.lib.dormant — found a parallel copy"
    )

    # Spot-check k_acceptance's late-bound consumer agrees with the
    # canonical list on a representative path.
    assert has_non_bookkeeping_file_write(
        ["/home/x/.acp/projects/r/agent/projects/foo/src/main.py"]
    ) is True
    assert has_non_bookkeeping_file_write(
        ["/home/x/.acp/projects/r/agent/runtime/wakes/abc/events.jsonl"]
    ) is False


# @scry.bind impl-tests~724d5190 spec.acceptance-criteria~3d347b94#CT1,CT2,CT3,CT4,CT6,CT7,FR3,FR4,FR6,FR6.1,FR6.2,FR6.3,INV-2,INV-5,DR3
