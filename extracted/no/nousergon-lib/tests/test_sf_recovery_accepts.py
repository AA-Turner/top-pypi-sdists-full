"""The SF recovery checks must accept the good cases, not only refuse the bad ones.

Each test here failed against a one-line weakening of ``sf_recovery``: a run that ended degraded, or
whose fix is given as a commit, could no longer be restarted, and only on the day we needed it.
"""

from __future__ import annotations

import io
import json
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from nousergon_lib import sf_recovery as sfr

ACCT, REGION = "123456789012", "us-east-1"
ENV = {
    "ACCOUNT_ID": ACCT,
    "AWS_REGION": REGION,
    "ALLOWED_STATE_MACHINE_PREFIXES": "ex-",
    "RECOVERY_BUCKET": "bucket",
    "DECISION_PREFIX": "ops/sf-recovery/decisions/",
    "ALERT_TOPIC_ARN": f"arn:aws:sns:{REGION}:{ACCT}:alerts",
    "MARKET_GATE_FUNCTION": "gate",
    "GITHUB_PAT_SSM_PARAM": "/pat",
    "DRILL_STATE_MACHINE": "ex-example",
}
CFG = sfr.Settings.from_env(ENV)
SHA = "a" * 40
FIX_REF = f"nousergon-data@{SHA}"


# ── output_says_degraded: each degraded shape alone must be accepted ─────────


@pytest.mark.parametrize(
    "output",
    [
        {"degraded": True},
        {"degraded_summary": {"degraded": True}},
        {"status": "degraded"},
    ],
    ids=["degraded-flag", "degraded-summary", "degraded-status-lowercase"],
)
def test_a_degraded_run_is_recognised_however_its_output_marks_it(output: dict[str, object]) -> None:
    assert sfr.output_says_degraded(output) is True


@pytest.mark.parametrize(
    "output",
    [None, {"status": "OK"}],
    ids=["no-output", "status-ok"],
)
def test_a_clean_or_missing_output_is_not_degraded(output: dict[str, object] | None) -> None:
    assert sfr.output_says_degraded(output) is False


# ── verify_fix_ref: commits on main must be accepted, off-main refused ───────


def _compare(status: str) -> Callable[[str], Mapping[str, object]]:
    def get(path: str) -> Mapping[str, object]:
        assert path == f"repos/nousergon/nousergon-data/compare/main...{SHA}"
        return {"status": status}

    return get


@pytest.mark.parametrize("status", ["identical", "behind"], ids=["at-main-head", "behind-main"])
def test_a_commit_on_main_is_accepted_as_a_fix(status: str) -> None:
    evidence, refusal = sfr.verify_fix_ref(FIX_REF, _compare(status))
    assert refusal is None, refusal
    assert evidence["compare_status"] == status


@pytest.mark.parametrize("status", ["ahead", "diverged"], ids=["ahead-of-main", "diverged-from-main"])
def test_a_commit_off_main_is_refused_as_a_fix(status: str) -> None:
    _, refusal = sfr.verify_fix_ref(FIX_REF, _compare(status))
    assert refusal is not None


# ── market_refusal: the pre-session boundary is exactly 08:00 ET ─────────────


def _pre_open(now_et: str) -> dict[str, object]:
    return {"verdict": "proceed", "is_market_hours": False, "reason": "pre-open", "now_et": now_et}


def test_pre_open_one_minute_before_the_session_still_clears() -> None:
    assert sfr.market_refusal(_pre_open("2026-12-23T07:59:00")) is None


def test_pre_open_at_the_session_start_is_refused() -> None:
    assert sfr.market_refusal(_pre_open("2026-12-23T08:00:00")) is not None


# ── run_date_of: input, else the UTC day of a New York evening, else unknown ─


def test_run_date_comes_from_the_input_when_present() -> None:
    start = datetime(2026, 12, 24, 2, 0, tzinfo=timezone.utc)
    assert sfr.run_date_of({"run_date": "2026-12-23"}, start) == "2026-12-23"


def test_a_new_york_evening_start_gets_its_utc_day() -> None:
    # 2026-12-23 21:00 in New York is already 2026-12-24 in UTC.
    start = datetime(2026, 12, 23, 21, 0, tzinfo=ZoneInfo("America/New_York"))
    assert sfr.run_date_of({}, start) == "2026-12-24"


@pytest.mark.parametrize("bad_rd", ["", 20261223, None], ids=["empty-string", "non-string", "none"])
def test_a_blank_or_non_string_input_run_date_falls_back_to_the_start_day(bad_rd: object) -> None:
    start = datetime(2026, 12, 24, 2, 0, tzinfo=timezone.utc)
    assert sfr.run_date_of({"run_date": bad_rd}, start) == "2026-12-24"


def test_no_input_run_date_and_no_start_is_unknown() -> None:
    assert sfr.run_date_of({}, None) == "unknown"


# ── read_marker: missing is nothing, denied raises ───────────────────────────


class _S3Error(Exception):
    """What boto3 raises: a ClientError carrying an error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.response = {"Error": {"Code": code}}


class _MarkerS3:
    def __init__(self, *, error: str | None = None, payload: dict[str, object] | None = None) -> None:
        self.error = error
        self.payload = payload

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, object]:
        if self.error is not None:
            raise _S3Error(self.error)
        return {"Body": io.BytesIO(json.dumps(self.payload or {}).encode())}


@pytest.mark.parametrize("code", ["NoSuchKey", "404"], ids=["no-such-key", "http-404"])
def test_a_missing_completion_marker_reads_as_nothing(code: str) -> None:
    assert sfr.read_marker(CFG, _MarkerS3(error=code), "ex-example", "2026-12-23") is None


def test_an_access_denied_marker_read_raises_rather_than_looking_missing() -> None:
    with pytest.raises(_S3Error):
        sfr.read_marker(CFG, _MarkerS3(error="AccessDenied"), "ex-example", "2026-12-23")


# ── lazy GitHub token: read once per run, and not until GitHub is asked ──────


class _CountingSSM:
    def __init__(self) -> None:
        self.reads = 0

    def get_parameter(self, *, Name: str, WithDecryption: bool) -> dict[str, object]:
        self.reads += 1
        return {"Parameter": {"Value": "tok"}}


def test_the_github_token_is_read_once_for_two_github_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    ssm = _CountingSSM()
    seen: list[tuple[str, str]] = []

    def fake_get(path: str, token: str) -> Mapping[str, object]:
        seen.append((path, token))
        return {}

    monkeypatch.setattr(sfr, "github_get", fake_get)
    get = sfr._lazy_github(CFG, ssm)
    assert ssm.reads == 0  # nothing asked of GitHub yet

    get("repos/nousergon/one")
    get("repos/nousergon/two")
    assert ssm.reads == 1
    assert seen == [("repos/nousergon/one", "tok"), ("repos/nousergon/two", "tok")]
