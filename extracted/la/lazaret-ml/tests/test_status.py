"""Status records: revocation and rescans published after promotion, checked by verify."""

import base64
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from typer.testing import CliRunner

from lazaret_ml import approver_keys
from lazaret_ml.cli import app
from lazaret_ml.runs import Status
from lazaret_ml.trust import status
from lazaret_ml.trust.bucket import BucketError, FileBucket
from lazaret_ml.trust.consumer import ConsumerPolicy
from lazaret_ml.trust.status import Rescan, StatusRecord
from lazaret_ml.trust.verify import FileReader, Verification, status_location, verify_promoted
from test_promote import config_for, key, passed_run, promote, target
from test_verify import location, public

__all__ = ["key"]  # the fixture, used by name

GATE_PRIVATE, GATE_PUBLIC = approver_keys.generate()
OTHER_PRIVATE, OTHER_PUBLIC = approver_keys.generate()
NOW = datetime(2026, 12, 14, tzinfo=UTC)
REPO = "org/model"


@pytest.fixture
def promoted(tmp_path: Path, key: Path) -> Path:
    run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    assert run.promoted is not None
    return target(tmp_path)


def folder_hashes(folder: Path) -> tuple[str, str, dict[str, str]]:
    marker = json.loads((folder / "promoted.json").read_text(encoding="utf-8"))
    objects: dict[str, str] = marker["objects"]
    commit = folder.name
    files = {
        k.removeprefix("model/"): v
        for k, v in objects.items()
        if k.startswith("model/")
        and k not in {"model/lazaret.cdx.json", "model/lazaret.intoto.json"}
    }
    return commit, objects["model/lazaret.cdx.json"], files


def status_dir(folder: Path) -> Path:
    return folder.parent / f"{folder.name}{status.STATUS_SUFFIX}"


def publish(
    tmp_path: Path,
    folder: Path,
    private: str = GATE_PRIVATE,
    at: datetime = NOW,
    **kw: Any,
) -> StatusRecord:
    commit, manifest_sha, files = folder_hashes(folder)
    bucket_root = tmp_path / "bucket"
    work = tmp_path / f"work-{len(list(tmp_path.glob('work-*')))}"
    return status.publish(
        FileBucket(bucket_root),
        f"{REPO}/{commit}{status.STATUS_SUFFIX}/",
        FileReader(status_dir(folder)),
        private,
        work,
        repo=REPO,
        commit=commit,
        manifest_sha256=kw.pop("manifest_sha256", manifest_sha),
        files=kw.pop("files", files),
        now=at,
        **kw,
    )


def verify(
    tmp_path: Path,
    key: Path,
    folder: Path,
    policy: ConsumerPolicy,
    report_only: bool = False,
    now: datetime = NOW,
) -> Verification:
    out = tmp_path / f"out-{len(list(tmp_path.glob('out-*')))}"
    return verify_promoted(
        location(folder),
        FileReader(folder),
        public(key),
        out,
        policy,
        FileReader(status_dir(folder)),
        report_only,
        now,
    )


def status_check(result: Verification) -> tuple[Status, str]:
    [found] = [(c.status, c.detail) for c in result.checks if c.name == "status"]
    return found


TRUSTING = ConsumerPolicy(status_keys=[GATE_PUBLIC], max_status_age_days=30)


def test_the_status_folder_sits_beside_the_commit_folder() -> None:
    where = status_location("s3://b/models/org/model/" + "a" * 40 + "/")
    assert where == "s3://b/models/org/model/" + "a" * 40 + ".status/"


def test_no_policy_status_rules_add_no_status_check(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    result = verify(tmp_path, key, promoted, ConsumerPolicy())
    assert result.verified
    assert "status" not in [c.name for c in result.checks]


def test_missing_evidence_fails_strict_and_warns_in_report_mode(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    strict = verify(tmp_path, key, promoted, TRUSTING)
    assert not strict.verified
    assert status_check(strict) == (Status.FAILED, "no status record")
    report = verify(tmp_path, key, promoted, TRUSTING, report_only=True)
    assert report.verified
    assert status_check(report) == (Status.WARNING, "report only: no status record")


def test_a_fresh_trusted_record_passes(tmp_path: Path, key: Path, promoted: Path) -> None:
    publish(tmp_path, promoted)
    result = verify(tmp_path, key, promoted, TRUSTING)
    assert result.verified, result.checks
    status_, detail = status_check(result)
    assert status_ is Status.PASSED and "newest 000001.json" in detail


@pytest.mark.parametrize("report_only", [False, True])
def test_a_revocation_fails_in_both_modes(
    tmp_path: Path, key: Path, promoted: Path, report_only: bool
) -> None:
    publish(tmp_path, promoted)
    publish(tmp_path, promoted, revoke="weights leak a key")
    result = verify(tmp_path, key, promoted, TRUSTING, report_only=report_only)
    assert not result.verified
    status_, detail = status_check(result)
    assert status_ is Status.FAILED and "revoked by 000002.json" in detail
    assert "weights leak a key" in detail


def test_a_revocation_cannot_be_taken_back(tmp_path: Path, key: Path, promoted: Path) -> None:
    publish(tmp_path, promoted, revoke="bad")
    later = publish(tmp_path, promoted)  # carried forward by the publisher
    assert later.revoked and later.reason == "bad"
    # Even a record made by hand without the revocation, signed by a trusted key, does
    # not undo it: any trusted record that revokes counts.
    commit, manifest_sha, files = folder_hashes(promoted)
    forged = StatusRecord(
        repo=REPO,
        commit=commit,
        manifest_sha256=manifest_sha,
        sequence=3,
        issued_at=NOW,
        files=files,
    )
    (status_dir(promoted) / "000003.json").write_bytes(forged.canonical())
    (status_dir(promoted) / "000003.json.sig").write_text(
        status.sign(forged, GATE_PRIVATE), encoding="utf-8"
    )
    result = verify(tmp_path, key, promoted, TRUSTING, report_only=True)
    assert status_check(result)[0] is Status.FAILED


def test_a_record_by_an_untrusted_key_does_not_count(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    publish(tmp_path, promoted, private=OTHER_PRIVATE, revoke="not theirs to say")
    result = verify(tmp_path, key, promoted, TRUSTING)
    status_, detail = status_check(result)
    assert status_ is Status.FAILED
    assert detail == "000001.json: not signed by a trusted status key"
    assert "revoked" not in detail
    assert verify(tmp_path, key, promoted, TRUSTING, report_only=True).verified


def test_a_changed_record_does_not_verify(tmp_path: Path, key: Path, promoted: Path) -> None:
    publish(tmp_path, promoted, revoke="bad")
    path = status_dir(promoted) / "000001.json"
    path.chmod(0o644)
    path.write_bytes(path.read_bytes().replace(b'"revoked":true', b'"revoked":false'))
    detail = status_check(verify(tmp_path, key, promoted, TRUSTING))[1]
    assert detail == "000001.json: not signed by a trusted status key"


def test_an_expired_record_is_stale_evidence(tmp_path: Path, key: Path, promoted: Path) -> None:
    publish(tmp_path, promoted, at=NOW - timedelta(days=45))
    strict = verify(tmp_path, key, promoted, TRUSTING)
    assert "is 45 day(s) old; the policy allows 30" in status_check(strict)[1]
    assert not strict.verified
    assert verify(tmp_path, key, promoted, TRUSTING, report_only=True).verified


def test_a_record_for_another_promotion_does_not_count(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    publish(tmp_path, promoted, manifest_sha256="0" * 64, revoke="other model")
    detail = status_check(verify(tmp_path, key, promoted, TRUSTING))[1]
    assert detail == "000001.json: about another promotion"


def test_an_unreadable_status_folder_is_unavailable_evidence(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    class Broken(FileReader):
        def keys(self) -> list[str]:
            raise BucketError("connection reset")

    out = tmp_path / "out"
    strict = verify_promoted(
        location(promoted), FileReader(promoted), public(key), out, TRUSTING, Broken(tmp_path)
    )
    assert status_check(strict) == (Status.FAILED, "status records unavailable: connection reset")


def rescan(scanner: str, result: str, at: datetime = NOW, *, legacy: bool = False) -> Rescan:
    """A scanner's rescan entry as Lazaret writes it now: a scanner that ran and read the
    promoted file. ``legacy``: as written before, with no record of what it read."""
    data: dict[str, Any] = {"scanner": scanner, "version": "1.0", "at": at, "result": result}
    if not legacy:
        data.update(kind="scanner", scanned=["model.safetensors"])
    return Rescan.model_validate(data)


RESCANNED = ConsumerPolicy(
    status_keys=[GATE_PUBLIC], require_rescan=["modelaudit"], max_rescan_age_days=7
)


def test_a_required_rescan_must_be_there_recent_and_clean(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    publish(tmp_path, promoted)
    assert (
        "no trusted rescan by modelaudit"
        in status_check(verify(tmp_path, key, promoted, RESCANNED))[1]
    )
    publish(tmp_path, promoted, rescans=[rescan("modelaudit", "clean", NOW - timedelta(days=9))])
    assert (
        "the rescan by modelaudit is 9 day(s) old"
        in status_check(verify(tmp_path, key, promoted, RESCANNED))[1]
    )
    publish(tmp_path, promoted, rescans=[rescan("modelaudit", "clean")])
    assert verify(tmp_path, key, promoted, RESCANNED).verified
    publish(tmp_path, promoted, rescans=[rescan("modelaudit", "finding")])
    report = verify(tmp_path, key, promoted, RESCANNED, report_only=True)
    assert not report.verified  # a trusted finding fails even in report mode
    assert "the rescan by modelaudit found" in status_check(report)[1]


def test_a_rescan_of_other_files_says_nothing_about_these(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    _, _, files = folder_hashes(promoted)
    other = {**files, "model.safetensors": "f" * 64}
    publish(tmp_path, promoted, files=other, rescans=[rescan("modelaudit", "clean")])
    detail = status_check(verify(tmp_path, key, promoted, RESCANNED))[1]
    assert "no trusted rescan by modelaudit of these files" in detail


def test_publisher_refuses_malformed_record_signed_by_own_key(
    tmp_path: Path, promoted: Path
) -> None:
    directory = status_dir(promoted)
    directory.mkdir(parents=True, exist_ok=True)
    name = status.record_name(1)
    data = b'{"incomplete":true}'
    (directory / name).write_bytes(data)
    raw = approver_keys._raw(GATE_PRIVATE, approver_keys.PRIVATE_PREFIX)
    signature = Ed25519PrivateKey.from_private_bytes(raw).sign(data)
    (directory / f"{name}.sig").write_bytes(base64.b64encode(signature))
    with pytest.raises(status.StatusError, match="cannot read own status record"):
        publish(tmp_path, promoted, revoke="test")
    assert {path.name for path in directory.iterdir()} == {name, f"{name}.sig"}


def test_rescans_carry_forward_and_a_taken_number_is_skipped(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    publish(tmp_path, promoted, rescans=[rescan("modelscan", "clean")])
    # A crashed publisher left a signature at 000002 and no record: never overwritten.
    stray = status_dir(promoted) / "000002.json.sig"
    stray.write_text("left over", encoding="utf-8")
    made = publish(tmp_path, promoted, rescans=[rescan("modelaudit", "clean")])
    assert made.sequence == 3
    assert [r.scanner for r in made.rescans] == ["modelscan", "modelaudit"]
    assert stray.read_text(encoding="utf-8") == "left over"
    assert verify(tmp_path, key, promoted, RESCANNED).verified


def test_two_publishers_never_overwrite_each_other(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    """Both read the folder before either writes: the second finds the number taken and
    fails, leaving the first record as it was."""
    commit, manifest_sha, files = folder_hashes(promoted)
    seen = FileReader(status_dir(promoted))

    class Stale(FileReader):
        def keys(self) -> list[str]:
            return []  # read before the first publisher wrote

    publish(tmp_path, promoted, revoke="first")
    first = (status_dir(promoted) / "000001.json").read_bytes()
    with pytest.raises(BucketError, match="already exists"):
        status.publish(
            FileBucket(tmp_path / "bucket"),
            f"{REPO}/{commit}{status.STATUS_SUFFIX}/",
            Stale(status_dir(promoted)),
            GATE_PRIVATE,
            tmp_path / "second",
            repo=REPO,
            commit=commit,
            manifest_sha256=manifest_sha,
            files=files,
            now=NOW,
        )
    assert (status_dir(promoted) / "000001.json").read_bytes() == first
    assert seen.keys() == ["000001.json", "000001.json.sig"]


def test_status_rules_need_status_keys() -> None:
    with pytest.raises(ValueError, match="status rules need status_keys"):
        ConsumerPolicy(require_rescan=["modelscan"])
    with pytest.raises(ValueError, match="status rules need status_keys"):
        ConsumerPolicy(max_status_age_days=3)


def test_a_record_must_be_canonical() -> None:
    record = StatusRecord(
        repo=REPO, commit="a" * 40, manifest_sha256="b" * 64, sequence=1, issued_at=NOW
    )
    assert status.parse(record.canonical()) == record
    with pytest.raises(status.StatusError):
        status.parse(json.dumps(json.loads(record.canonical()), indent=1).encode())


def test_cli_revoke_then_verify(tmp_path: Path, key: Path, promoted: Path) -> None:
    config = tmp_path / "lazaret.yaml"
    config.write_text(
        yaml.safe_dump(config_for(tmp_path, key).model_dump(mode="json", exclude_defaults=True)),
        encoding="utf-8",
    )
    base = ["--config", str(config), "--env-file", str(tmp_path / ".env")]
    where = location(promoted)
    refused = CliRunner().invoke(app, [*base, "revoke", where, "--reason", "x", "--json"])
    assert refused.exit_code == 2
    assert "LAZARET_STATUS_KEY" in json.loads(refused.stdout)["error"]
    done = CliRunner().invoke(
        app,
        [*base, "revoke", where, "--reason", "leaks data", "--json"],
        env={"LAZARET_STATUS_KEY": GATE_PRIVATE},
    )
    assert done.exit_code == 0, done.output
    assert json.loads(done.stdout)["status_record"].endswith(".status/000001.json")
    policy = tmp_path / "policy.yaml"
    policy.write_text(yaml.safe_dump({"status_keys": [GATE_PUBLIC]}), encoding="utf-8")
    pem = str(key.parent / "public.pem")
    missing = ["--config", "missing.yaml", "--env-file", "missing.env"]
    for extra in ([], ["--report-only"]):
        result = CliRunner().invoke(
            app,
            [
                *missing,
                "verify",
                where,
                "--public-key",
                pem,
                "--policy",
                str(policy),
                "--json",
                *extra,
            ],
        )
        assert result.exit_code == 1
        checks = json.loads(result.stdout)["checks"]
        assert checks[-1]["name"] == "status"
        assert "leaks data" in checks[-1]["detail"]


class Unreachable:
    """A status store that cannot be listed: not the same as one with no records."""

    def keys(self) -> list[str]:
        raise BucketError("connection refused")

    def fetch(self, key: str, to: Path) -> str:
        raise BucketError("connection refused")


class Unreadable(FileReader):
    """Lists its records, but cannot read them."""

    def fetch(self, key: str, to: Path) -> str:
        raise BucketError("access denied")


def test_a_missing_status_folder_starts_at_one(tmp_path: Path, promoted: Path) -> None:
    assert not status_dir(promoted).exists()
    assert publish(tmp_path, promoted).sequence == 1


def test_an_unreachable_status_store_is_not_an_empty_one(tmp_path: Path, promoted: Path) -> None:
    commit, manifest_sha, files = folder_hashes(promoted)
    for broken in ("unreachable", "unreadable"):
        reader: Any = Unreachable()
        if broken == "unreadable":
            publish(tmp_path, promoted, revoke="leaks data")
            reader = Unreadable(status_dir(promoted))
        with pytest.raises(status.StatusError, match="status record"):
            status.publish(
                FileBucket(tmp_path / "bucket"),
                f"{REPO}/{commit}{status.STATUS_SUFFIX}/",
                reader,
                GATE_PRIVATE,
                tmp_path / "work-x",
                repo=REPO,
                commit=commit,
                manifest_sha256=manifest_sha,
                files=files,
                now=NOW,
            )
    # Nothing was written past the revocation, which still holds.
    assert sorted(p.name for p in status_dir(promoted).glob("*.json")) == ["000001.json"]


def test_a_revocation_survives_a_status_key_rotation(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    """The old key revoked; the gate then moves to a new key and records a rescan. Records
    by the new key do not carry the old key's revocation (publish only reads its own).
    While consumers trust both keys the revocation fails verify. A consumer that trusts
    only the new key still fails in strict mode, on the record it cannot check, but in
    report-only mode that is a warning: so the new key must revoke again before the old
    key is dropped (README, rotating the status key)."""
    later = NOW + timedelta(days=1)
    publish(tmp_path, promoted, GATE_PRIVATE, revoke="leaks data")
    newer = publish(tmp_path, promoted, OTHER_PRIVATE, at=later)
    assert newer.sequence == 2 and not newer.revoked
    both = ConsumerPolicy(status_keys=[GATE_PUBLIC, OTHER_PUBLIC])
    for report_only in (False, True):
        found = status_check(verify(tmp_path, key, promoted, both, report_only, later))
        assert found[0] is Status.FAILED and "leaks data" in found[1]
    only_new = ConsumerPolicy(status_keys=[OTHER_PUBLIC])
    strict = status_check(verify(tmp_path, key, promoted, only_new, False, later))
    assert strict[0] is Status.FAILED and "not signed by a trusted status key" in strict[1]
    lenient = status_check(verify(tmp_path, key, promoted, only_new, True, later))
    assert lenient[0] is Status.WARNING
    publish(tmp_path, promoted, OTHER_PRIVATE, at=later, revoke="leaks data")
    for report_only in (False, True):
        found = status_check(verify(tmp_path, key, promoted, only_new, report_only, later))
        assert found[0] is Status.FAILED and "leaks data" in found[1]
