"""Team mode: approvals signed with each reviewer's own key; single-operator mode."""

import json
from pathlib import Path

import pytest

from lazaret_ml import approver_keys, decisions
from lazaret_ml.config import SECRET_NAMES, ConfigError, load_config
from lazaret_ml.runs import Approval, Check, Status
from test_decisions import CONFIG, cli, saved, store

ANA_PRIVATE, ANA_PUBLIC = approver_keys.generate()
BEN_PRIVATE, BEN_PUBLIC = approver_keys.generate()

TEAM = CONFIG.replace(
    "approvals:\n  required: 1\n",
    f"approvals:\n  required: 2\n  keys:\n    ana@example.com: {ANA_PUBLIC}\n"
    f"    Ben@Example.com: {BEN_PUBLIC}\n",
)


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in [*SECRET_NAMES, "LAZARET_APPROVER", "LAZARET_APPROVER_KEY"]:
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / "lazaret.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


@pytest.fixture
def team(config: Path) -> Path:
    config.write_text(TEAM, encoding="utf-8")
    return config


def approve(config: Path, who: str, key: str | None, *extra: str):  # type: ignore[no-untyped-def]
    env = {"LAZARET_APPROVER_KEY": key} if key is not None else {}
    return cli(
        config,
        "approve",
        saved_id(config),
        "--check",
        "scan/modelaudit",
        "--reason",
        "checked",
        "--by",
        who,
        "--json",
        *extra,
        env=env,
    )


def saved_id(config: Path) -> str:
    [run_id] = [p.name for p in (config.parent / "runs").iterdir() if p.is_dir()]
    return run_id


def test_keys_parse_and_round_trip() -> None:
    assert approver_keys.public_of(ANA_PRIVATE) == ANA_PUBLIC
    assert approver_keys.check_public(ANA_PUBLIC) == ANA_PUBLIC
    for bad in ["ana", "ed25519:", "ed25519:!!!", "ed25519:" + "QUFB" * 3, ANA_PRIVATE]:
        with pytest.raises(approver_keys.ApproverKeyError):
            approver_keys.check_public(bad)


@pytest.mark.parametrize(
    ("approvals", "message"),
    [
        ("approvals:\n  required: 2\n  approvers: [a@x.com, b@x.com]\n", "without approvals.keys"),
        (
            f"approvals:\n  approvers: [a@x.com]\n  keys:\n    c@x.com: {ANA_PUBLIC}\n",
            "names people not in approvals.approvers",
        ),
        (
            f"approvals:\n  approvers: [a@x.com, b@x.com]\n  keys:\n    a@x.com: {ANA_PUBLIC}\n",
            "every approver needs a key; missing: b@x.com",
        ),
        ("approvals:\n  approvers: [a@x.com]\n  keys:\n    a@x.com: nope\n", "must start with"),
    ],
)
def test_config_rules(tmp_path: Path, approvals: str, message: str) -> None:
    text = CONFIG.split("approvals:")[0] + approvals
    (tmp_path / "lazaret.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load_config(tmp_path / "lazaret.yaml")


def test_team_mode_needs_each_reviewer_to_sign(team: Path) -> None:
    run = saved(team)
    first = approve(team, "ana@example.com", ANA_PRIVATE)
    assert first.exit_code == 0, first.output
    data = json.loads(first.stdout)
    assert data["approvals"][0]["signature"]
    assert data["review"]["mode"] == "team"
    assert data["promotable"] is False  # 1 of 2
    second = approve(team, "ben@example.com", BEN_PRIVATE)
    assert second.exit_code == 0, second.output
    assert json.loads(second.stdout)["promotable"] is True
    loaded = store(team).load(run.run_id, require_mac=True)
    approvals = load_config(team).approvals
    assert not loaded.promotion_blockers(approvals.required, approvals.approvers, approvals.keys)


@pytest.mark.parametrize(
    ("key", "message"),
    [
        (None, "team mode: set LAZARET_APPROVER_KEY"),
        (BEN_PRIVATE, "LAZARET_APPROVER_KEY is not the key listed for ana@example.com"),
        ("ed25519-private:abc", "LAZARET_APPROVER_KEY: "),
    ],
)
def test_approving_without_your_own_key_is_refused(
    team: Path, key: str | None, message: str
) -> None:
    run = saved(team)
    result = approve(team, "ana@example.com", key)
    assert result.exit_code != 0
    assert message in result.output
    assert store(team).load(run.run_id).approvals == []


def test_forged_approvals_do_not_count(team: Path) -> None:
    """Someone with the run state key, but not the reviewers' keys, writes approvals."""
    run = saved(team)
    approvals = load_config(team).approvals
    [(step_id, check)] = run.warnings()
    genuine = run.sign_off("ana@example.com", "checked", warnings=[(step_id, check)])
    genuine.signature = approver_keys.sign(run, genuine, ANA_PRIVATE)
    unsigned = run.sign_off("ben@example.com", "typed my name", warnings=[(step_id, check)])
    assert run.approvers_of(step_id, check, approvals.approvers, approvals.keys) == [
        "ana@example.com"
    ]
    # Ana's signature copied onto an approval in Ben's name.
    unsigned.signature = genuine.signature
    assert not run.approval_counts(unsigned, approvals.keys)
    # Ben's own key, but over another reason than the one recorded.
    unsigned.signature = approver_keys.sign(
        run, unsigned.model_copy(update={"reason": "other"}), BEN_PRIVATE
    )
    assert not run.approval_counts(unsigned, approvals.keys)
    # A signature over another run.
    other = saved(team)
    moved = Approval.model_validate(genuine.model_dump())
    assert not other.approval_counts(moved, approvals.keys)
    assert run.promotion_blockers(approvals.required, approvals.approvers, approvals.keys)
    # Without keys (single operator) the same records would count.
    assert not run.promotion_blockers(1, approvals.approvers)


def test_reservation_counts_signed_approvals_only(team: Path) -> None:
    run = saved(team)
    approvals = load_config(team).approvals
    run.sign_off("ana@example.com", "checked")
    run.sign_off("ben@example.com", "checked")
    store(team).save(run)
    reservation, blockers = store(team).reserve_publication(
        run, approvals.required, approvals.approvers, keys=approvals.keys
    )
    assert reservation is None
    assert blockers[-1].startswith("1 warning(s) need sign-off: scan/modelaudit (0/2)")


def test_single_operator_mode_is_unchanged_and_says_so(config: Path) -> None:
    run = saved(config)
    result = approve(config, "ana@example.com", None)
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["approvals"][0]["signature"] == ""
    assert data["review"]["mode"] == "single-operator"
    assert data["promotable"] is True
    assert store(config).load(run.run_id).approvals[0].by == "ana@example.com"


@pytest.mark.parametrize("key", [None, BEN_PRIVATE, "ed25519-private:bad"])
def test_team_rejection_requires_own_key(team: Path, key: str | None) -> None:
    run = saved(team)
    result = cli(
        team,
        "reject",
        run.run_id,
        "--by",
        "ana@example.com",
        "--reason",
        "no",
        env={"LAZARET_APPROVER_KEY": key} if key else {},
    )
    assert result.exit_code != 0 and "LAZARET_APPROVER_KEY" in result.output
    assert store(team).load(run.run_id, require_mac=True).rejected is None


def test_signed_rejection_binds_the_reviewed_snapshot(team: Path) -> None:
    run = saved(team)
    config = load_config(team).approvals
    run.step("scan").checks.append(Check(name="failed", status=Status.FAILED, detail="blocked"))
    store(team).save(run)
    result = cli(
        team,
        "reject",
        run.run_id,
        "--by",
        "ANA@example.com",
        "--reason",
        "  unsafe  ",
        "--json",
        env={"LAZARET_APPROVER_KEY": ANA_PRIVATE},
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["rejection_signature"] == "verified"
    assert ANA_PRIVATE not in result.stdout
    loaded = store(team).load(run.run_id, require_mac=True)
    rejection = loaded.rejected
    assert rejection and rejection.reason == "unsafe" and rejection.revision == run.revision
    assert approver_keys.verify(loaded, rejection, ANA_PUBLIC)
    changes: list[dict[str, object]] = [
        {"by": "ben@example.com"},
        {"reason": "other"},
        {"revision": 99},
        {"findings_digest": "other"},
        {"signature": "!"},
    ]
    for change in changes:
        altered = rejection.model_copy(update=change)
        assert not approver_keys.verify(loaded, altered, ANA_PUBLIC)
        report = decisions.run_report(loaded.model_copy(update={"rejected": altered}), config)
        assert report["rejection_signature"] == "invalid"
        assert report["decision"] == "rejected" and not report["promotable"]
    assert not approver_keys.verify(
        loaded.model_copy(update={"run_id": "other"}), rejection, ANA_PUBLIC
    )
    assert (
        decisions.rejection_signature(loaded, config.model_copy(update={"keys": {}}))
        == "unknown-key"
    )
    for field in ("repo_id", "commit", "requested_revision"):
        replay = loaded.model_copy(deep=True)
        setattr(replay.source, field, "other")
        assert decisions.rejection_signature(replay, config) == "invalid"
    approval = Approval(
        by=rejection.by, at=rejection.at, reason=rejection.reason, signature=rejection.signature
    )
    assert not approver_keys.verify(loaded, approval, ANA_PUBLIC)
    for check in run.step("scan").checks[-2:]:
        changed = loaded.model_copy(deep=True)
        next(c for c in changed.step("scan").checks if c.name == check.name).findings.append("new")
        assert decisions.rejection_signature(changed, config) == "findings-changed"
    # A pipeline save can advance the revision after a reviewer rejects.
    store(team).save(run)
    assert decisions.rejection_signature(run, config) == "verified"


def test_unsigned_rejection_remains_final_after_enabling_keys(config: Path) -> None:
    run = saved(config, warn=False)
    decisions.reject(
        store(config), load_config(config).approvals, run.run_id, "ana@example.com", "old"
    )
    config.write_text(TEAM, encoding="utf8")
    policy = load_config(config).approvals
    loaded = store(config).load(run.run_id, require_mac=True)
    assert decisions.rejection_signature(loaded, policy) == "unsigned"
    store(config).save(loaded)
    assert (
        store(config).reserve_publication(
            loaded, policy.required, policy.approvers, keys=policy.keys
        )[0]
        is None
    )


@pytest.mark.parametrize("publish_first", [True, False])
def test_signed_rejection_and_publication_are_exclusive(team: Path, publish_first: bool) -> None:
    publisher = saved(team, warn=False)
    policy = load_config(team).approvals

    def reject() -> None:
        decisions.reject(
            store(team),
            policy,
            publisher.run_id,
            "ana@example.com",
            "unsafe",
            private_key=ANA_PRIVATE,
        )

    if not publish_first:
        reject()
    reservation, blockers = store(team).reserve_publication(
        publisher, policy.required, policy.approvers, keys=policy.keys
    )
    if publish_first:
        assert reservation and not blockers
        with pytest.raises(decisions.DecisionError, match="publication"):
            reject()
        assert store(team).load(publisher.run_id).rejected is None
    else:
        assert reservation is None and blockers
        assert decisions.rejection_signature(publisher, policy) == "verified"


def test_simultaneous_rejection_and_promotion(team: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    run = saved(team, warn=False)
    policy = load_config(team).approvals
    start = Barrier(2, timeout=10)

    def reject() -> bool:
        start.wait()
        try:
            decisions.reject(
                store(team), policy, run.run_id, "ana@example.com", "no", private_key=ANA_PRIVATE
            )
        except decisions.DecisionError as exc:
            assert "publication" in str(exc)
            return False
        return True

    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(reject)
        start.wait()
        reservation, _ = store(team).reserve_publication(
            run, policy.required, policy.approvers, keys=policy.keys
        )
        rejected = result.result()
    loaded = store(team).load(run.run_id, require_mac=True)
    assert rejected == (reservation is None) == (loaded.rejected is not None)
    assert loaded.reservation == reservation
    if rejected:
        assert decisions.rejection_signature(loaded, policy) == "verified"


def test_approver_key_command(tmp_path: Path, config: Path) -> None:
    out = tmp_path / "ana.key"
    result = cli(config, "approver-key", "--out", str(out))
    assert result.exit_code == 0, result.output
    private = out.read_text(encoding="utf-8").strip()
    assert private.startswith(approver_keys.PRIVATE_PREFIX)
    assert approver_keys.public_of(private) in result.stdout
    assert private not in result.stdout
    again = cli(config, "approver-key", "--out", str(out))
    assert again.exit_code != 0 and "not overwriting" in again.output
    assert out.read_text(encoding="utf-8").strip() == private


def test_review_warning_check(team: Path) -> None:
    """A changed warning needs a new signed approval, as in single-operator mode."""
    run = saved(team)
    approvals = load_config(team).approvals
    [(step_id, check)] = run.warnings()
    approval = run.sign_off("ana@example.com", "checked")
    approval.signature = approver_keys.sign(run, approval, ANA_PRIVATE)
    assert run.approvers_of(step_id, check, approvals.approvers, approvals.keys)
    run.step("scan").checks[-1] = Check(name="modelaudit", status=Status.WARNING, detail="new")
    [(step_id, changed)] = run.warnings()
    assert not run.approvers_of(step_id, changed, approvals.approvers, approvals.keys)
