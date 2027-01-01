"""What a status record's rescans cover: the independent review's round 5 findings.

A clean scanner entry counts only for the verified files it read and only when it read
every file the gate has that scanner read; a finding stays until such a scan, later, by
the same scanner, covers the files it came from; every time is checked against the
verifying clock; and one of Lazaret's own checks can clear its own finding, never a
scanner's. Records are signed here directly, so the consumer is tested on its own.
"""

import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

import test_status_evidence as evidence
from fakes import FakeSandbox
from lazaret_ml.cli import _rescans
from lazaret_ml.runs import Check, Reason, Status
from lazaret_ml.steps.scan import _detonate
from lazaret_ml.trust import status
from lazaret_ml.trust.consumer import ConsumerPolicy
from lazaret_ml.trust.rescan import Rescan as RescanResult
from lazaret_ml.trust.verify import CHECKS, FileReader, Verification, check_status, must_read
from test_promote import key
from test_scan import make_run, scan
from test_status import GATE_PRIVATE, GATE_PUBLIC, NOW, folder_hashes, promoted, publish, rescan

__all__ = ["key", "promoted"]  # fixtures, used by name

SKEW = status.SKEW
AUDIT = evidence.required("modelaudit", max_status_age_days=1, max_rescan_age_days=1)
FAILS = (Status.FAILED, Status.FAILED)
WARNS = (Status.FAILED, Status.WARNING)
PASSES = (Status.PASSED, Status.PASSED)


def iso(delta: timedelta = timedelta()) -> str:
    return (NOW + delta).isoformat()


def record(folder: Path, sequence: int, issued: str, *entries: dict[str, Any]) -> None:
    evidence.write_signed(folder, sequence, evidence.body(folder, sequence, issued, list(entries)))


def both(tmp_path: Path, key: Path, folder: Path, policy: ConsumerPolicy) -> tuple[Status, Status]:
    return evidence.outcome(tmp_path, key, folder, policy)[:2]


# The independent review's five cases, unchanged in substance.


@pytest.mark.parametrize("case", ["future", "double_skew", "unrelated", "partial", "internal"])
def test_the_reviews_signed_evidence_cases(
    tmp_path: Path, key: Path, promoted: Path, case: str
) -> None:
    issued = at = NOW
    policy = AUDIT
    fields: dict[str, Any] = {}
    if case == "future":
        at += timedelta(days=365)
    if case == "double_skew":
        issued += timedelta(minutes=4)
        at += timedelta(minutes=8)
    if case == "unrelated":
        fields["scanned"] = ["not-a-promoted-file"]
    if case == "partial":
        assert {"config.json", "model.safetensors"} <= set(folder_hashes(promoted)[2])
        fields["scanned"] = ["config.json"]
    if case == "internal":
        fields = {"kind": "check", "scanner": "headers", "scanned": None}
        policy = evidence.TRUSTING
    if case in ("internal", "partial"):
        past = (NOW - timedelta(hours=1)).isoformat()
        previous = fields if case == "internal" else {}
        record(promoted, 1, past, evidence.entry("finding", past, **previous))
    record(promoted, 2, issued.isoformat(), evidence.entry("clean", at.isoformat(), **fields))
    strict, report, detail = evidence.outcome(tmp_path, key, promoted, policy)
    expected = {"internal": PASSES, "partial": FAILS}.get(case, WARNS)
    assert (strict, report) == expected, detail


# 1. Which files a clean scanner entry must have read.


def test_what_each_scanner_must_read_follows_the_gates_coverage_rule() -> None:
    files = dict.fromkeys(["config.json", "model.safetensors", "pytorch_model.bin"], "a" * 64)
    assert must_read("modelaudit", files) == {"model.safetensors", "pytorch_model.bin"}
    assert must_read("modelscan", files) == {"pytorch_model.bin"}
    assert must_read("fickling", files) == {"pytorch_model.bin"}
    assert must_read("gguf-radar", files) == set()  # no GGUF file: nothing to do
    assert must_read("headers", files) == set()  # one of Lazaret's checks, not a scanner
    assert must_read("not-a-scanner", files) == set()


@pytest.mark.parametrize(
    ("fields", "words"),
    [
        ({"scanned": ["not-a-promoted-file"]}, "not in this promotion"),
        ({"scanned": ["model.safetensors", "not-a-promoted-file"]}, "not in this promotion"),
        ({"scanned": []}, "no files to scan"),
        ({"scanned": ["model.safetensors", "model.safetensors"]}, "more than once"),
        ({"scanned": ["config.json"]}, "did not read model.safetensors"),
        ({"incomplete": True}, "did not finish"),
        ({"kind": None, "scanned": None}, "predates records"),
        ({"scanned": None}, "does not say which files"),
    ],
    ids=["unknown", "mixed", "empty", "duplicate", "other-file", "incomplete", "legacy", "no-list"],
)
def test_a_clean_entry_must_have_read_exactly_verified_files(
    tmp_path: Path, key: Path, promoted: Path, fields: dict[str, Any], words: str
) -> None:
    made = {k: v for k, v in evidence.entry("clean", iso(), **fields).items() if v is not None}
    record(promoted, 1, iso(), made)
    strict, report, detail = evidence.outcome(tmp_path, key, promoted, AUDIT)
    assert (strict, report) == WARNS and words in detail


def test_a_complete_scan_of_the_files_the_scanner_must_read_counts(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    every = sorted(folder_hashes(promoted)[2])
    for sequence, scanned in enumerate((["model.safetensors"], every), start=1):
        record(promoted, sequence, iso(), evidence.entry("clean", iso(), scanned=scanned))
        assert both(tmp_path, key, promoted, AUDIT) == PASSES


def test_a_scanner_with_nothing_to_read_cannot_be_required(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    """The fixture has no pickle or GGUF file: ModelScan and gguf-radar have nothing to
    read, so even a signed entry that claims a full scan cannot count for them."""
    every = sorted(folder_hashes(promoted)[2])
    entries = [
        evidence.entry("clean", iso(), s, scanned=every) for s in ("modelscan", "gguf-radar")
    ]
    record(promoted, 1, iso(), *entries)
    for scanner in ("modelscan", "gguf-radar"):
        strict, report, detail = evidence.outcome(
            tmp_path, key, promoted, evidence.required(scanner)
        )
        assert (strict, report) == WARNS and "read none of these files" in detail


# Inventories with other formats, checked directly against check_status.

FILES = {
    "config.json": "1" * 64,
    "model.safetensors": "2" * 64,
    "a.bin": "3" * 64,
    "b.bin": "4" * 64,
}
COMMIT, MANIFEST = "c" * 40, "d" * 64


def sign(raw: bytes) -> bytes:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    private = Ed25519PrivateKey.from_private_bytes(
        base64.b64decode(GATE_PRIVATE.removeprefix("ed25519-private:"))
    )
    return base64.b64encode(private.sign(raw))


def direct(
    tmp_path: Path, records: list[list[dict[str, Any]]], policy: ConsumerPolicy
) -> tuple[list[str], list[str]]:
    """check_status over records about FILES, each issued at NOW, oldest first."""
    folder = tmp_path / "status"
    folder.mkdir(parents=True, exist_ok=True)
    for sequence, entries in enumerate(records, start=1):
        made = status.StatusRecord.model_validate(
            {
                "repo": "org/model",
                "commit": COMMIT,
                "manifest_sha256": MANIFEST,
                "sequence": sequence,
                "issued_at": iso(),
                "files": FILES,
                "rescans": entries,
            }
        )
        raw = made.canonical()
        name = status.record_name(sequence)
        (folder / name).write_bytes(raw)
        (folder / f"{name}.sig").write_bytes(sign(raw))
    work = tmp_path / "work"
    work.mkdir(parents=True, exist_ok=True)
    hard, soft, _ = check_status(
        FileReader(folder), work, "org/model", COMMIT, MANIFEST, FILES, policy, NOW
    )
    return hard, soft


def scanner(result: str, minutes: int, name: str = "modelscan", **fields: Any) -> dict[str, Any]:
    return evidence.entry(result, iso(timedelta(minutes=minutes)), name, **fields)


def test_a_format_specific_scanner_need_not_read_other_formats(tmp_path: Path) -> None:
    policy = ConsumerPolicy(status_keys=[GATE_PUBLIC], require_rescan=["modelscan"])
    pickles = scanner("clean", -1, scanned=["a.bin", "b.bin"])
    assert direct(tmp_path / "all", [[pickles]], policy) == ([], [])
    one = scanner("clean", -1, scanned=["a.bin"])
    _, soft = direct(tmp_path / "one", [[one]], policy)
    assert soft == ["the rescan by modelscan did not read b.bin"]
    # ModelAudit must also read the safetensors file; the pickles alone are not enough.
    audit = ConsumerPolicy(status_keys=[GATE_PUBLIC], require_rescan=["modelaudit"])
    short = scanner("clean", -1, "modelaudit", scanned=["a.bin", "b.bin"])
    assert direct(tmp_path / "audit", [[short]], audit)[1] == [
        "the rescan by modelaudit did not read model.safetensors"
    ]


# 2. A finding stays until a later complete scan covers the files it came from.

TRUSTING = ConsumerPolicy(status_keys=[GATE_PUBLIC])
PICKLES = ["a.bin", "b.bin"]


@pytest.mark.parametrize(
    ("finding", "later", "cleared"),
    [
        (["a.bin"], ["b.bin"], False),  # disjoint
        (["a.bin", "b.bin"], ["b.bin"], False),  # overlapping, not covering
        (["a.bin"], ["a.bin"], False),  # covers the finding, not what it must read
        (["a.bin"], PICKLES, True),  # complete
        (None, ["a.bin"], False),  # legacy finding: needs a complete scan
        (None, PICKLES, True),
        (["a.bin", "config.json"], PICKLES, False),  # the finding read config.json too
        (["a.bin", "config.json"], [*PICKLES, "config.json"], True),
    ],
    ids=[
        "disjoint",
        "overlap",
        "finding-only",
        "complete",
        "legacy-partial",
        "legacy-complete",
        "beyond-must-read",
        "beyond-covered",
    ],
)
def test_a_later_scan_must_cover_what_the_finding_concerns(
    tmp_path: Path, finding: list[str] | None, later: list[str], cleared: bool
) -> None:
    fields: dict[str, Any] = {"scanned": finding}
    if finding is None:
        fields["kind"] = None
    adverse = {k: v for k, v in scanner("finding", -60, **fields).items() if v is not None}
    hard, _ = direct(tmp_path, [[adverse], [scanner("clean", -1, scanned=later)]], TRUSTING)
    assert (hard == []) is cleared, hard


def test_a_later_finding_does_not_replace_an_earlier_one(tmp_path: Path) -> None:
    first = scanner("finding", -60, scanned=["a.bin"], detail="bad a")
    second = scanner("finding", -30, scanned=["b.bin"], detail="bad b")
    hard, _ = direct(tmp_path / "both", [[first], [first, second]], TRUSTING)
    assert [h.split(" (")[0] for h in hard] == [
        "the rescan by modelscan found: bad a",
        "the rescan by modelscan found: bad b",
    ]
    # A complete clean scan between them clears only the earlier one.
    between = scanner("clean", -45, scanned=PICKLES)
    hard, _ = direct(tmp_path / "between", [[first], [first, between], [second]], TRUSTING)
    assert [h.split(" (")[0] for h in hard] == ["the rescan by modelscan found: bad b"]
    # One after both clears both.
    after = scanner("clean", -1, scanned=PICKLES)
    assert direct(tmp_path / "after", [[first, second], [after]], TRUSTING)[0] == []


@pytest.mark.parametrize(
    "later",
    [
        scanner("clean", -60, scanned=PICKLES),  # the same time
        scanner("clean", -1, "fickling", scanned=PICKLES),  # another scanner
        scanner("error", -1, scanned=PICKLES),
        scanner("clean", -1, scanned=PICKLES, incomplete=True),
        scanner("clean", -1, kind="check", scanned=None),  # a check of that name
    ],
    ids=["tie", "other-scanner", "error", "incomplete", "check-same-name"],
)
@pytest.mark.parametrize(
    "policy",
    [TRUSTING, ConsumerPolicy(status_keys=[GATE_PUBLIC], require_rescan=["modelscan"])],
    ids=["none", "required"],
)
def test_a_complete_scan_clears_nothing_unless_it_is_later_by_the_same_scanner(
    tmp_path: Path, later: dict[str, Any], policy: ConsumerPolicy
) -> None:
    finding = scanner("finding", -60, scanned=PICKLES)
    hard, _ = direct(tmp_path, [[finding], [later]], policy)
    assert hard and "found" in hard[0]


def test_a_partial_rescan_of_the_promoted_folder_fails_both_modes(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    past = iso(-timedelta(hours=1))
    record(promoted, 1, past, evidence.entry("finding", past))
    record(promoted, 2, iso(), evidence.entry("clean", iso(), scanned=["config.json"]))
    for policy in (evidence.TRUSTING, AUDIT):
        assert both(tmp_path, key, promoted, policy) == FAILS
    # Other bytes: a complete clean scan of a different artifact clears nothing.
    _, _, files = folder_hashes(promoted)
    other = {**files, "model.safetensors": "f" * 64}
    publish(tmp_path, promoted, files=other, rescans=[rescan("modelaudit", "clean")])
    assert both(tmp_path, key, promoted, evidence.TRUSTING) == FAILS
    # A complete scan of these files, later, does.
    later = iso(timedelta(minutes=1))
    record(promoted, 4, later, evidence.entry("clean", later))
    strict, report, detail = evidence.outcome(tmp_path, key, promoted, evidence.TRUSTING)
    assert (strict, report) == PASSES, detail


# 3. Every time against the verifying clock.


@pytest.mark.parametrize(
    ("issued", "at", "ok"),
    [
        (timedelta(), SKEW, True),
        (timedelta(), SKEW + timedelta(seconds=1), False),
        (timedelta(minutes=4), timedelta(minutes=5), True),
        (timedelta(minutes=4), timedelta(minutes=8), False),  # the allowances do not add
        (SKEW, SKEW, True),
        (timedelta(), timedelta(days=365), False),
    ],
    ids=["rescan-at-skew", "rescan-past-skew", "both-within", "compounded", "both-at-skew", "year"],
)
def test_each_time_is_held_to_the_verifying_clock(
    tmp_path: Path, key: Path, promoted: Path, issued: timedelta, at: timedelta, ok: bool
) -> None:
    record(promoted, 1, iso(issued), evidence.entry("clean", iso(at)))
    expected = PASSES if ok else WARNS
    strict, report, detail = evidence.outcome(tmp_path, key, promoted, AUDIT)
    assert (strict, report) == expected, detail
    if not ok:
        assert "ahead of the verifying clock" in detail


@pytest.mark.parametrize(("ahead", "ok"), [(SKEW, True), (SKEW + timedelta(seconds=1), False)])
def test_equivalent_offsets_meet_the_same_boundary(
    tmp_path: Path, key: Path, promoted: Path, ahead: timedelta, ok: bool
) -> None:
    india = timezone(timedelta(hours=5, minutes=30))
    when = (NOW + ahead).astimezone(india).isoformat()
    record(promoted, 1, iso(), evidence.entry("clean", when))
    assert (both(tmp_path, key, promoted, AUDIT) == PASSES) is ok


def test_a_rescan_dated_ahead_clears_no_finding(tmp_path: Path, key: Path, promoted: Path) -> None:
    past = iso(-timedelta(hours=1))
    record(promoted, 1, past, evidence.entry("finding", past, detail="bad pickle"))
    record(promoted, 2, iso(), evidence.entry("clean", iso(timedelta(minutes=8))))
    strict, report, detail = evidence.outcome(tmp_path, key, promoted, evidence.TRUSTING)
    assert (strict, report) == FAILS and "bad pickle" in detail


def test_the_publisher_takes_a_rescan_exactly_at_the_skew_and_no_later(
    tmp_path: Path, promoted: Path
) -> None:
    made = publish(tmp_path, promoted, rescans=[rescan("modelaudit", "clean", NOW + SKEW)])
    assert made.rescans[0].at == NOW + SKEW
    late = NOW + SKEW + timedelta(seconds=1)
    with pytest.raises(status.StatusError, match="dated after"):
        publish(tmp_path, promoted, rescans=[rescan("modelaudit", "clean", late)])


# 4. Lazaret's own checks clear their own findings, and only those.


def check(result: str, at: str, name: str = "headers", **fields: Any) -> dict[str, Any]:
    return evidence.entry(result, at, name, **{"kind": "check", "scanned": None, **fields})


@pytest.mark.parametrize(
    ("later", "cleared"),
    [
        (check("clean", iso()), True),
        (check("clean", iso(), "roles"), False),  # a different check
        (evidence.entry("clean", iso(), "headers"), False),  # a scanner entry of that name
        (check("clean", iso(), incomplete=True), False),
        (check("error", iso()), False),
        (check("clean", iso(-timedelta(hours=1))), False),  # the same time
        ({**check("clean", iso()), "kind": None}, False),  # older entry: ambiguous
    ],
    ids=["same", "other-check", "cross-kind", "incomplete", "error", "tie", "legacy"],
)
def test_only_a_later_completed_run_of_the_same_check_clears_it(
    tmp_path: Path, key: Path, promoted: Path, later: dict[str, Any], cleared: bool
) -> None:
    past = iso(-timedelta(hours=1))
    record(promoted, 1, past, check("finding", past))
    record(promoted, 2, iso(), {k: v for k, v in later.items() if v is not None})
    expected = PASSES if cleared else FAILS
    assert both(tmp_path, key, promoted, evidence.TRUSTING) == expected


def test_a_check_never_clears_a_scanner_finding(tmp_path: Path, key: Path, promoted: Path) -> None:
    past = iso(-timedelta(hours=1))
    record(promoted, 1, past, evidence.entry("finding", past))
    record(promoted, 2, iso(), check("clean", iso(), "modelaudit"))
    assert both(tmp_path, key, promoted, evidence.TRUSTING) == FAILS


def test_an_older_check_finding_is_cleared_by_a_completed_check(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    """Entries from before kinds were recorded name a scanner only if they name one of
    Lazaret's scanners; "headers" was always one of its checks."""
    past = iso(-timedelta(hours=1))
    legacy = {k: v for k, v in check("finding", past).items() if k not in ("kind", "scanned")}
    record(promoted, 1, past, legacy)
    record(promoted, 2, iso(), check("clean", iso()))
    assert both(tmp_path, key, promoted, evidence.TRUSTING) == PASSES


def test_a_cleared_check_finding_leaves_a_revocation(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    past = iso(-timedelta(hours=1))
    record(promoted, 1, past, check("finding", past))
    revoked = {**evidence.body(promoted, 2, iso(), [check("clean", iso())]), "revoked": True}
    evidence.write_signed(promoted, 2, {**revoked, "reason": "leaks data"})
    strict, report, detail = evidence.outcome(tmp_path, key, promoted, evidence.TRUSTING)
    assert (strict, report) == FAILS and "leaks data" in detail and "found" not in detail


def test_a_check_with_nothing_to_apply_to_is_left_out_of_the_record(tmp_path: Path) -> None:
    verified = Verification(location="x", repo_id="org/model", commit="c" * 40)
    verified.checks = [Check(name=n, status=Status.PASSED, detail="") for n in CHECKS]
    checks = [
        Check(name="roles", status=Status.PASSED, detail="2 file(s) as signed"),
        Check(name="headers", status=Status.PASSED, detail="x", reason=Reason.INAPPLICABLE),
        Check(name="detonation", status=Status.PASSED, detail="x", reason=Reason.INAPPLICABLE),
    ]
    entries = _rescans(RescanResult(verified, checks=checks))
    assert [(e.scanner, e.kind, e.result) for e in entries] == [("roles", "check", "clean")]


def test_the_scan_step_marks_checks_that_had_nothing_to_apply_to(tmp_path: Path) -> None:
    run = scan(tmp_path, make_run({"model.gguf": "gguf"}, left_out=()), FakeSandbox())
    reasons = {c.name: c.reason for c in run.step("scan").checks}
    assert reasons["headers"] is None
    assert reasons["tensor-anomalies"] is None
    assert reasons["modelscan"] is Reason.INAPPLICABLE
    assert reasons["gguf-radar"] is None
    assert _detonate([], None, Path("q"), 60).reason is Reason.INAPPLICABLE  # type: ignore[arg-type]
    assert all(c.status is Status.PASSED for c in run.step("scan").checks if c.reason)


def test_the_round_5_dates_use_a_time_zone_aware_clock() -> None:
    with pytest.raises(status.StatusError, match="time zone"):
        status.dating_problems(
            status.StatusRecord.model_validate(
                {
                    "repo": "r",
                    "commit": "c",
                    "manifest_sha256": "m",
                    "sequence": 1,
                    "issued_at": iso(),
                }
            ),
            datetime(2026, 12, 14),
        )
