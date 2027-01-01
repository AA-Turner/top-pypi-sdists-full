"""What a status record's rescans prove: execution, adverse evidence and dates.

The independent review's round 4 findings 1 to 3, with the controls it asks for. Records
the publisher now refuses to write (a rescan dated after its record, a naive time) are
signed here directly, so the consumer is tested on its own.
"""

import base64
import json
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from fakes import FakeSandbox
from lazaret_ml.cli import _rescans
from lazaret_ml.runs import Check, Reason, Status
from lazaret_ml.trust import status
from lazaret_ml.trust.consumer import ConsumerPolicy
from lazaret_ml.trust.rescan import Rescan as RescanResult
from lazaret_ml.trust.status import Rescan
from lazaret_ml.trust.verify import CHECKS, Verification
from test_promote import key
from test_rescan import rescan as run_rescan
from test_status import (
    GATE_PRIVATE,
    GATE_PUBLIC,
    NOW,
    OTHER_PRIVATE,
    folder_hashes,
    promoted,
    publish,
    rescan,
    status_check,
    status_dir,
    verify,
)

__all__ = ["key", "promoted"]  # fixtures, used by name

TRUSTING = ConsumerPolicy(status_keys=[GATE_PUBLIC])
# The clock skew allowance (status.SKEW), read so this file also runs on older code.
SKEW: timedelta = getattr(status, "SKEW", timedelta(minutes=5))


def required(*scanners: str, **limits: Any) -> ConsumerPolicy:
    return ConsumerPolicy(status_keys=[GATE_PUBLIC], require_rescan=list(scanners), **limits)


def outcome(
    tmp_path: Path, key: Path, folder: Path, policy: ConsumerPolicy, now: datetime = NOW
) -> tuple[Status, Status, str]:
    """The status check in strict and in report-only mode, and the strict detail."""
    strict = status_check(verify(tmp_path, key, folder, policy, False, now))
    lenient = status_check(verify(tmp_path, key, folder, policy, True, now))
    return strict[0], lenient[0], strict[1]


def sign_raw(raw: bytes, private: str = GATE_PRIVATE) -> bytes:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key_ = Ed25519PrivateKey.from_private_bytes(
        base64.b64decode(private.removeprefix("ed25519-private:"))
    )
    return base64.b64encode(key_.sign(raw))


def write_signed(
    folder: Path, sequence: int, body: dict[str, Any], private: str = GATE_PRIVATE
) -> None:
    """A record signed with the gate key, written as given: not through the publisher."""
    try:  # the signed form of a valid record, as any publisher would write it
        raw = status.StatusRecord.model_validate(body).canonical()
    except ValueError:  # an invalid one (a naive time, say), as given
        raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    target = status_dir(folder)
    target.mkdir(parents=True, exist_ok=True)
    name = status.record_name(sequence)
    (target / name).write_bytes(raw)
    (target / f"{name}.sig").write_bytes(sign_raw(raw, private))


def body(folder: Path, sequence: int, issued: str, rescans: list[dict[str, Any]]) -> dict[str, Any]:
    commit, manifest_sha, files = folder_hashes(folder)
    return {
        "schema": 1,
        "repo": "org/model",
        "commit": commit,
        "manifest_sha256": manifest_sha,
        "sequence": sequence,
        "issued_at": issued,
        "revoked": False,
        "reason": "",
        "files": files,
        "rescans": rescans,
    }


def entry(result: str, at: str, scanner: str = "modelaudit", **extra: Any) -> dict[str, Any]:
    made: dict[str, Any] = {
        "scanner": scanner,
        "version": "1",
        "at": at,
        "result": result,
        "detail": "",
        "run_id": "",
    }
    made.update({"kind": "scanner", "scanned": ["model.safetensors"], **extra})
    return made


# 1. A scanner that had nothing to scan is no rescan.


def test_an_inapplicable_scanner_cannot_meet_a_rescan_requirement(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    scan = run_rescan(tmp_path, key, promoted, FakeSandbox())
    assert scan.verification.verified and "modelscan" not in scan.scanners
    entries = _rescans(scan)
    names = {e.scanner for e in entries if e.kind == "scanner"}
    assert "modelscan" not in names and "modelaudit" in names
    assert all(e.kind == "check" for e in entries if e.scanner not in names)
    now = datetime.now(UTC)
    publish(tmp_path, promoted, at=now, rescans=entries)
    missing = outcome(tmp_path, key, promoted, required("modelscan"), now)
    assert missing[:2] == (Status.FAILED, Status.WARNING)
    assert "Lazaret has modelscan read none of these files" in missing[2]
    # The scanner that did run, on the verified file, meets the requirement.
    assert verify(tmp_path, key, promoted, required("modelaudit"), now=now).verified


def test_one_of_lazarets_own_checks_is_never_a_scanner(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    named = Rescan(scanner="modelscan", at=NOW, result="clean", kind="check", scanned=[])
    publish(tmp_path, promoted, rescans=[named])
    assert outcome(tmp_path, key, promoted, required("modelscan"))[:2] == (
        Status.FAILED,
        Status.WARNING,
    )


@pytest.mark.parametrize(
    ("made", "words"),
    [
        (rescan("modelaudit", "clean", legacy=True), "predates records of what each scanner"),
        (
            Rescan(scanner="modelaudit", at=NOW, result="clean", kind="scanner", scanned=[]),
            "had no files to scan",
        ),
        (rescan("modelaudit", "error"), "did not complete"),
    ],
    ids=["legacy-ambiguous", "no-applicable-files", "interrupted"],
)
def test_clean_evidence_must_show_completed_work(
    tmp_path: Path, key: Path, promoted: Path, made: Rescan, words: str
) -> None:
    publish(tmp_path, promoted, rescans=[made])
    strict, lenient, detail = outcome(tmp_path, key, promoted, required("modelaudit"))
    assert (strict, lenient) == (Status.FAILED, Status.WARNING)
    assert words in detail


def test_a_required_scanner_on_other_files_is_missing(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    _, _, files = folder_hashes(promoted)
    publish(
        tmp_path,
        promoted,
        files={**files, "model.safetensors": "f" * 64},
        rescans=[rescan("modelaudit", "clean")],
    )
    strict, lenient, detail = outcome(tmp_path, key, promoted, required("modelaudit"))
    assert (strict, lenient) == (Status.FAILED, Status.WARNING)
    assert "no trusted rescan by modelaudit of these files" in detail


def test_records_signed_before_execution_evidence_still_verify(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    """A legacy record has no kind or scanned fields; it is still canonical and its
    signature still checks. Its clean rescans just do not count as evidence."""
    legacy = {
        k: v for k, v in entry("clean", NOW.isoformat()).items() if k not in ("kind", "scanned")
    }
    write_signed(promoted, 1, body(promoted, 1, NOW.isoformat(), [legacy]))
    raw = (status_dir(promoted) / "000001.json").read_bytes()
    assert status.parse(raw).rescans[0].kind is None
    assert outcome(tmp_path, key, promoted, TRUSTING)[:2] == (Status.PASSED, Status.PASSED)


def test_a_finding_beside_an_error_is_recorded_as_an_incomplete_finding() -> None:
    from lazaret_ml.runs import Fact

    verified = Verification(location="x", repo_id="org/model", commit="c" * 40)
    verified.checks = [Check(name=n, status=Status.PASSED, detail="") for n in CHECKS]
    check = Check(
        name="modelaudit",
        status=Status.FAILED,
        detail="x",
        reason=Reason.SCANNER_ERROR,
        facts=[Fact(reason=Reason.FINDING, status=Status.WARNING)],
    )
    ran = RescanResult(verified, checks=[check], scanners={"modelaudit": "1"})
    ran.scanned_by = {"modelaudit": ["model.safetensors"]}
    [made] = _rescans(ran)
    assert (made.result, made.incomplete) == ("finding", True)


# 2. A trusted finding fails whatever the policy requires.


@pytest.mark.parametrize("policy", [TRUSTING, required("modelscan")], ids=["none", "other"])
def test_a_trusted_finding_fails_without_being_required(
    tmp_path: Path, key: Path, promoted: Path, policy: ConsumerPolicy
) -> None:
    publish(tmp_path, promoted, rescans=[rescan("modelaudit", "finding")])
    strict, lenient, detail = outcome(tmp_path, key, promoted, policy)
    assert (strict, lenient) == (Status.FAILED, Status.FAILED)
    assert "the rescan by modelaudit found" in detail


def test_an_untrusted_finding_is_not_a_failure_in_report_mode(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    publish(tmp_path, promoted, OTHER_PRIVATE, rescans=[rescan("modelaudit", "finding")])
    strict, lenient, detail = outcome(tmp_path, key, promoted, TRUSTING)
    assert (strict, lenient) == (Status.FAILED, Status.WARNING)
    assert "not signed by a trusted status key" in detail


def test_a_finding_about_other_files_says_nothing_about_these(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    _, _, files = folder_hashes(promoted)
    publish(
        tmp_path,
        promoted,
        files={**files, "model.safetensors": "f" * 64},
        rescans=[rescan("modelaudit", "finding")],
    )
    assert outcome(tmp_path, key, promoted, TRUSTING)[:2] == (Status.PASSED, Status.PASSED)


@pytest.mark.parametrize(
    ("later", "cleared"),
    [
        (rescan("modelaudit", "clean", NOW + timedelta(hours=1)), True),
        (rescan("modelaudit", "error", NOW + timedelta(hours=1)), False),
        (rescan("modelaudit", "clean", NOW + timedelta(hours=1), legacy=True), False),
        (rescan("modelaudit", "clean", NOW), False),  # same time: the finding wins
        (rescan("modelscan", "clean", NOW + timedelta(hours=1)), False),  # another scanner
        (
            Rescan(
                scanner="modelaudit",
                at=NOW + timedelta(hours=1),
                result="clean",
                kind="scanner",
                scanned=[],
            ),
            False,
        ),  # had nothing to scan
    ],
    ids=["later-clean", "later-error", "later-legacy-clean", "tie", "other-scanner", "skipped"],
)
def test_only_a_later_completed_clean_rescan_clears_a_finding(
    tmp_path: Path, key: Path, promoted: Path, later: Rescan, cleared: bool
) -> None:
    publish(tmp_path, promoted, rescans=[rescan("modelaudit", "finding")])
    clock = NOW + timedelta(hours=2)
    publish(tmp_path, promoted, at=clock, rescans=[later])
    strict, lenient, _ = outcome(tmp_path, key, promoted, TRUSTING, clock)
    expected = Status.PASSED if cleared else Status.FAILED
    assert (strict, lenient) == (expected, expected)


def test_a_clean_rescan_never_takes_back_a_revocation(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    publish(tmp_path, promoted, revoke="leaks data")
    later = NOW + timedelta(hours=1)
    publish(tmp_path, promoted, at=later, rescans=[rescan("modelaudit", "clean", later)])
    strict, lenient, detail = outcome(tmp_path, key, promoted, TRUSTING, later)
    assert (strict, lenient) == (Status.FAILED, Status.FAILED) and "leaks data" in detail


# 3. Evidence from the future proves nothing.


@pytest.mark.parametrize("record_ahead", [True, False], ids=["record", "rescan"])
def test_future_evidence_cannot_meet_a_one_day_limit(
    tmp_path: Path, key: Path, promoted: Path, record_ahead: bool
) -> None:
    future = (NOW + timedelta(days=365)).isoformat()
    issued, at = (future, NOW.isoformat()) if record_ahead else (NOW.isoformat(), future)
    write_signed(promoted, 1, body(promoted, 1, issued, [entry("clean", at)]))
    policy = required("modelaudit", max_status_age_days=1, max_rescan_age_days=1)
    strict, lenient, detail = outcome(tmp_path, key, promoted, policy)
    assert (strict, lenient) == (Status.FAILED, Status.WARNING)
    assert "ahead of the verifying clock" in detail or "dated after the record" in detail


@pytest.mark.parametrize(
    ("ahead", "ok"),
    [(SKEW, True), (SKEW + timedelta(seconds=1), False)],
    ids=["at-skew", "past-skew"],
)
def test_the_clock_skew_allowance(
    tmp_path: Path, key: Path, promoted: Path, ahead: timedelta, ok: bool
) -> None:
    when = (NOW + ahead).isoformat()
    write_signed(promoted, 1, body(promoted, 1, when, [entry("clean", when)]))
    strict = outcome(tmp_path, key, promoted, required("modelaudit", max_status_age_days=1))[0]
    assert (strict is Status.PASSED) is ok


def test_a_naive_time_is_not_a_valid_record(tmp_path: Path, key: Path, promoted: Path) -> None:
    naive = NOW.replace(tzinfo=None).isoformat()
    write_signed(promoted, 1, body(promoted, 1, naive, [entry("clean", NOW.isoformat())]))
    strict, lenient, detail = outcome(tmp_path, key, promoted, required("modelaudit"))
    assert (strict, lenient) == (Status.FAILED, Status.WARNING) and "not a status record" in detail
    with pytest.raises(status.StatusError, match="time zone"):
        publish(tmp_path, promoted, at=NOW.replace(tzinfo=None))


def test_an_equivalent_offset_is_the_same_time(tmp_path: Path, key: Path, promoted: Path) -> None:
    india = NOW.astimezone(timezone(timedelta(hours=5, minutes=30))).isoformat()
    write_signed(promoted, 1, body(promoted, 1, india, [entry("clean", india)]))
    policy = required("modelaudit", max_status_age_days=1, max_rescan_age_days=1)
    assert verify(tmp_path, key, promoted, policy, now=NOW).verified


def test_a_wrongly_dated_record_cannot_supersede_or_clear(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    """The newest record is dated a year ahead and holds a clean rescan: it is not the
    newest valid evidence, does not clear the earlier finding, and its revocation (in
    another such record) still counts."""
    finding = entry("finding", NOW.isoformat(), detail="bad pickle")
    write_signed(promoted, 1, body(promoted, 1, NOW.isoformat(), [finding]))
    future = (NOW + timedelta(days=365)).isoformat()
    write_signed(promoted, 2, body(promoted, 2, future, [finding, entry("clean", future)]))
    strict, lenient, detail = outcome(tmp_path, key, promoted, TRUSTING, NOW + timedelta(hours=1))
    assert (strict, lenient) == (Status.FAILED, Status.FAILED) and "bad pickle" in detail
    revoked = {**body(promoted, 3, future, []), "revoked": True, "reason": "leaks data"}
    write_signed(promoted, 3, revoked)
    assert "leaks data" in outcome(tmp_path, key, promoted, TRUSTING)[2]


def test_the_publisher_refuses_a_rescan_dated_after_its_record(
    tmp_path: Path, promoted: Path
) -> None:
    with pytest.raises(status.StatusError, match="dated after"):
        publish(
            tmp_path, promoted, rescans=[rescan("modelaudit", "clean", NOW + timedelta(days=1))]
        )
