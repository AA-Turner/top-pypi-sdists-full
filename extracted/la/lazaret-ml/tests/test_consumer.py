"""`lazaret verify --policy`: the consumer's own rules, checked on the signed manifest."""

import json
from functools import partial
from pathlib import Path

import pytest

from lazaret_ml import approver_keys
from lazaret_ml.config import Config, Secrets
from lazaret_ml.gpu.machine import rented, run_session
from lazaret_ml.runs import Check, RunState, Status
from lazaret_ml.steps import gpu_test as step_module
from lazaret_ml.trust.consumer import ConsumerPolicy, PolicyError, ServingPolicy, check, load_policy
from lazaret_ml.trust.verify import CHECKS, FileReader, Verification, verify_promoted
from test_gpu_test import JOB, FakeHost, FakeMachines, fake_keygen, gpu_config, ready_run
from test_promote import config_for, key, passed_run, promote, target
from test_verify import cli, location, public

__all__ = ["key"]  # the fixture, used by name

ANA_PRIVATE, ANA_PUBLIC = approver_keys.generate()
MALLORY_PRIVATE, MALLORY_PUBLIC = approver_keys.generate()
ANA_KEYS = {"ana@example.com": ANA_PUBLIC}


@pytest.mark.parametrize(
    "bom",
    [
        {"properties": [{"name": "lazaret:warning:scan/example", "value": 1}]},
        {"properties": [{"name": "lazaret:approval:1:covers", "value": []}]},
        {"components": ["component"]},
        {"components": [{"properties": [1]}]},
    ],
)
def test_policy_rejects_invalid_manifest_fields(tmp_path: Path, bom: dict[str, object]) -> None:
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(bom), encoding="utf-8")
    assert check(ConsumerPolicy(allowed_kinds=["safetensors"]), path)


def warned(tmp_path: Path) -> RunState:
    run = passed_run(tmp_path)
    scan = run.step("scan")
    scan.checks.append(Check(name="modelaudit", status=Status.WARNING, detail="odd global"))
    scan.status = Status.WARNING
    return run


def team_config(tmp_path: Path, key: Path) -> Config:
    data = config_for(tmp_path, key, ["ana@example.com"]).model_dump(mode="json")
    data["approvals"]["keys"] = {"ana@example.com": ANA_PUBLIC}
    return Config.model_validate(data)


def verify(tmp_path: Path, key: Path, policy: ConsumerPolicy | None) -> Verification:
    folder = target(tmp_path)
    return verify_promoted(
        location(folder), FileReader(folder), public(key), tmp_path / "out", policy
    )


def policy_check(result: Verification) -> tuple[Status, str]:
    [found] = [(c.status, c.detail) for c in result.checks if c.name == "policy"]
    return found


@pytest.fixture
def single(tmp_path: Path, key: Path) -> Path:
    run = warned(tmp_path)
    run.sign_off("ana@example.com", "checked")
    promote(tmp_path, run, config_for(tmp_path, key, ["ana@example.com"]))
    assert run.promoted is not None
    return tmp_path


@pytest.fixture
def team(tmp_path: Path, key: Path) -> Path:
    run = warned(tmp_path)
    approval = run.sign_off("ana@example.com", "checked")
    approval.signature = approver_keys.sign(run, approval, ANA_PRIVATE)
    promote(tmp_path, run, team_config(tmp_path, key))
    assert run.promoted is not None
    return tmp_path


def test_no_policy_adds_no_check(single: Path, key: Path) -> None:
    result = verify(single, key, None)
    assert result.verified
    assert [c.name for c in result.checks] == list(CHECKS)


def test_the_gate_policy_alone_passes(single: Path, key: Path) -> None:
    result = verify(single, key, ConsumerPolicy())
    assert result.verified, result.checks
    assert policy_check(result) == (Status.PASSED, "the manifest meets the consumer policy")


@pytest.fixture
def serving_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> RunState:
    run = ready_run(tmp_path)
    monkeypatch.setattr(
        step_module, "rented", partial(rented, run=fake_keygen, sleep=lambda s: None)
    )
    monkeypatch.setattr(
        step_module,
        "run_session",
        lambda host, files, job, session: run_session(FakeHost(), files, job, session),
    )
    machines = FakeMachines()
    step_module.run_gpu_test(
        run,
        gpu_config(tmp_path, "digitalocean", restrict_node_egress=True),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: machines,
    )
    assert run.step("gpu-test").status is Status.PASSED, run.step("gpu-test").checks
    return run


@pytest.mark.parametrize(
    ("overrides", "problem"),
    [
        ({}, None),
        ({"engine": "sglang"}, "required engine"),
        ({"image": "example.org/serving@sha256:" + "a" * 64}, "required serving image"),
        ({"platform": "linux/arm64"}, "required platform"),
        ({"gpus": 2}, "required GPU count"),
        ({"trust_remote_code": True}, "remote code enabled"),
        ({"tool_call_parser": "hermes"}, "serving tool-call parser"),
    ],
)
def test_serving_policy_compares_signed_gpu_test_to_deployment(
    tmp_path: Path,
    key: Path,
    serving_run: RunState,
    overrides: dict[str, object],
    problem: str | None,
) -> None:
    promote(tmp_path, serving_run, config_for(tmp_path, key))
    data = {"engine": "vllm", "image": JOB.image, "platform": "linux/amd64", "gpus": 1, **overrides}
    result = verify(tmp_path, key, ConsumerPolicy(serving=ServingPolicy.model_validate(data)))
    status, detail = policy_check(result)
    assert result.verified is (problem is None)
    if problem is None:
        assert status is Status.PASSED
    else:
        assert status is Status.FAILED and problem in detail


@pytest.mark.parametrize(
    ("tool", "value", "network", "problem"),
    [
        ("node_egress", "", "canary", "restricted node egress"),
        ("gpu_allocation", "local", "canary", "dedicated GPU rental"),
        ("container_capabilities", "", "canary", "dropped capabilities"),
        ("container_network", "canary", "none", "container network isolation"),
        ("trust_remote_code", "enabled", "canary", "remote code disabled"),
    ],
)
def test_serving_policy_rejects_weaker_or_missing_isolation_evidence(
    tmp_path: Path,
    key: Path,
    serving_run: RunState,
    tool: str,
    value: str,
    network: str,
    problem: str,
) -> None:
    serving_run.executions["gpu-test"].tools[tool] = value
    promote(tmp_path, serving_run, config_for(tmp_path, key))
    policy = ConsumerPolicy(
        serving=ServingPolicy.model_validate(
            {"engine": "vllm", "image": JOB.image, "platform": "linux/amd64", "network": network}
        )
    )
    result = verify(tmp_path, key, policy)
    assert not result.verified
    assert problem in policy_check(result)[1]


def test_serving_policy_fails_for_legacy_gpu_evidence(single: Path, key: Path) -> None:
    policy = ConsumerPolicy(
        serving=ServingPolicy(engine="vllm", image=JOB.image, platform="linux/amd64")
    )
    result = verify(single, key, policy)
    assert not result.verified
    assert "no completed GPU serving test" in policy_check(result)[1]


def test_serving_policy_rejects_signed_partial_coverage(
    tmp_path: Path, key: Path, serving_run: RunState
) -> None:
    execution = serving_run.executions["gpu-test"]
    execution.inputs.pop("README.md")
    execution.not_covered["README.md"] = "not staged"
    promote(tmp_path, serving_run, config_for(tmp_path, key))
    result = verify(
        tmp_path,
        key,
        ConsumerPolicy(
            serving=ServingPolicy(engine="vllm", image=JOB.image, platform="linux/amd64")
        ),
    )
    assert not result.verified
    assert any(
        check.name == "provenance" and check.status is Status.PASSED for check in result.checks
    )
    assert "did not cover exactly the promoted model files" in policy_check(result)[1]


@pytest.mark.parametrize(
    ("policy", "problem"),
    [
        (ConsumerPolicy(warnings="none"), "warning scan/modelaudit (policy allows none)"),
        (ConsumerPolicy(warnings="routine"), "warning scan/modelaudit is a finding"),
        (
            ConsumerPolicy(forbid_warnings=["scan/modelaudit"]),
            "warning scan/modelaudit is forbidden by the policy",
        ),
        (
            ConsumerPolicy(min_approvers=2),
            "warning scan/modelaudit has 1 approver(s), the policy needs 2",
        ),
        (
            ConsumerPolicy(signed_approvals=True, approver_keys=ANA_KEYS),
            "the gate was not in team mode",
        ),
        (ConsumerPolicy(passed_steps=["scan"]), "step scan is warning, not passed"),
        (ConsumerPolicy(allowed_kinds=["safetensors"]), "config.json is data"),
    ],
)
def test_stricter_rules_fail_verification(
    single: Path, key: Path, policy: ConsumerPolicy, problem: str
) -> None:
    result = verify(single, key, policy)
    assert not result.verified
    status, detail = policy_check(result)
    assert status is Status.FAILED
    assert problem in detail


def test_signed_approvals_from_team_mode_pass(team: Path, key: Path) -> None:
    policy = ConsumerPolicy(signed_approvals=True, min_approvers=1, approver_keys=ANA_KEYS)
    result = verify(team, key, policy)
    assert result.verified, result.checks
    bom = json.loads((team / "out" / "model" / "lazaret.cdx.json").read_text("utf-8"))
    props = {p["name"]: p["value"] for p in bom["properties"]}
    assert props["lazaret:approvals_mode"] == "team"
    assert props["lazaret:approval:1:signed"] == "true"
    assert props["lazaret:approval:1:covers"] == "scan/modelaudit"


def test_an_unsigned_approval_in_team_mode_does_not_count(tmp_path: Path, key: Path) -> None:
    """Promotion refuses it anyway; the manifest of an older team-mode run could still
    carry one, and the policy must not count it."""
    from lazaret_ml.trust import consumer

    manifest = tmp_path / "bom.json"
    manifest.write_text(
        json.dumps(
            {
                "properties": [
                    {"name": "lazaret:approvals_mode", "value": "team"},
                    {"name": "lazaret:warning:scan/x", "value": "finding: odd"},
                    {"name": "lazaret:approval:1:by", "value": "ana@example.com"},
                    {"name": "lazaret:approval:1:covers", "value": "scan/x"},
                    {"name": "lazaret:approval:1:signed", "value": "false"},
                ]
            }
        ),
        encoding="utf-8",
    )
    policy = ConsumerPolicy(signed_approvals=True, min_approvers=1, approver_keys=ANA_KEYS)
    problems = consumer.check(policy, manifest, "org/m", "c" * 40)
    assert problems == ["warning scan/x has 0 signed approver(s), the policy needs 1"]


def test_signed_approvals_need_the_consumers_own_keys() -> None:
    with pytest.raises(ValueError, match="signed_approvals needs approver_keys"):
        ConsumerPolicy(signed_approvals=True)
    with pytest.raises(ValueError, match="an approver key must start with"):
        ConsumerPolicy(signed_approvals=True, approver_keys={"ana@example.com": "nope"})


def _manifest_props(team: Path) -> tuple[Path, dict[str, str]]:
    path = team / "out" / "model" / "lazaret.cdx.json"
    bom = json.loads(path.read_text("utf-8"))
    return path, {p["name"]: p["value"] for p in bom["properties"]}


def _rewrite(path: Path, changes: dict[str, str]) -> None:
    bom = json.loads(path.read_text("utf-8"))
    for prop in bom["properties"]:
        if prop["name"] in changes:
            prop["value"] = changes[prop["name"]]
    path.write_text(json.dumps(bom), encoding="utf-8")


def _signed_check(path: Path, keys: dict[str, str]) -> list[str]:
    from lazaret_ml.trust import consumer

    policy = ConsumerPolicy(signed_approvals=True, min_approvers=1, approver_keys=keys)
    repo, commit = _team_source()
    return consumer.check(policy, path, repo, commit)


def _team_source() -> tuple[str, str]:
    from fakes import COMMIT

    return "org/model", COMMIT


def test_the_gate_saying_signed_is_not_enough(team: Path, key: Path) -> None:
    """The manifest's ``signed: true`` is the gate's word; the consumer checks the
    signature itself, with its own key for that approver."""
    assert verify(team, key, None).verified
    path, props = _manifest_props(team)
    assert props["lazaret:approval:1:signed"] == "true"
    assert _signed_check(path, ANA_KEYS) == []
    # The consumer trusts another key for ana: the same manifest does not count.
    assert _signed_check(path, {"ana@example.com": MALLORY_PUBLIC}) == [
        "warning scan/modelaudit has 0 signed approver(s), the policy needs 1"
    ]
    # No key for ana at all.
    assert _signed_check(path, {"bob@example.com": ANA_PUBLIC})


@pytest.mark.parametrize(
    "change",
    ["by", "statement-run", "statement-commit", "statement-checks", "signature", "missing"],
)
def test_a_forged_or_moved_approval_does_not_count(team: Path, key: Path, change: str) -> None:
    import base64

    assert verify(team, key, None).verified
    path, props = _manifest_props(team)
    base = "lazaret:approval:1"
    statement = json.loads(base64.b64decode(props[f"{base}:statement"]))

    def resigned(body: dict[str, object]) -> dict[str, str]:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        private = Ed25519PrivateKey.from_private_bytes(
            base64.b64decode(ANA_PRIVATE.removeprefix("ed25519-private:"))
        )
        return {
            f"{base}:statement": base64.b64encode(raw).decode(),
            f"{base}:signature": base64.b64encode(private.sign(raw)).decode(),
        }

    if change == "by":  # recorded under someone else, who also has a key here
        changes = {f"{base}:by": "bob@example.com"}
        keys = {**ANA_KEYS, "bob@example.com": ANA_PUBLIC}
    elif change == "statement-run":  # ana's real signature, from another run
        changes, keys = resigned({**statement, "run_id": "other"}), ANA_KEYS
    elif change == "statement-commit":
        changes, keys = resigned({**statement, "commit": "0" * 40}), ANA_KEYS
    elif change == "statement-checks":  # signed for another warning only
        changes, keys = resigned({**statement, "checks": ["scan/other"]}), ANA_KEYS
    elif change == "signature":
        bad = MALLORY_PRIVATE  # signed by someone else's key
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        raw = base64.b64decode(props[f"{base}:statement"])
        private = Ed25519PrivateKey.from_private_bytes(
            base64.b64decode(bad.removeprefix("ed25519-private:"))
        )
        changes = {f"{base}:signature": base64.b64encode(private.sign(raw)).decode()}
        keys = ANA_KEYS
    else:
        changes, keys = {f"{base}:statement": "", f"{base}:signature": ""}, ANA_KEYS
    _rewrite(path, changes)
    assert _signed_check(path, keys), change


def test_policy_is_not_read_from_a_manifest_whose_signature_failed(single: Path, key: Path) -> None:
    from lazaret_ml.trust.verify import Signer

    folder = target(single)
    result = verify_promoted(
        location(folder),
        FileReader(folder),
        Signer(public_key=single / "missing.pem"),
        single / "out",
        ConsumerPolicy(),
    )
    assert policy_check(result) == (Status.FAILED, "not run: the signature did not verify")


def test_policy_file(tmp_path: Path) -> None:
    path = tmp_path / "policy.yaml"
    path.write_text("warnings: routine\nmin_approvers: 2\n", encoding="utf-8")
    assert load_policy(path) == ConsumerPolicy(warnings="routine", min_approvers=2)
    path.write_text("warnings: sometimes\n", encoding="utf-8")
    with pytest.raises(PolicyError):
        load_policy(path)
    path.write_text("unknown_rule: 1\n", encoding="utf-8")
    with pytest.raises(PolicyError):
        load_policy(path)


def test_cli_policy(single: Path, key: Path) -> None:
    policy = single / "policy.yaml"
    policy.write_text("warnings: none\n", encoding="utf-8")
    folder = location(target(single))
    pem = str(key.parent / "public.pem")
    result = cli(folder, "--public-key", pem, "--policy", str(policy), "--json")
    assert result.exit_code == 1
    data = json.loads(result.stdout)
    assert data["verified"] is False
    assert data["checks"][-1]["name"] == "policy"
    policy.write_text("warnings: [", encoding="utf-8")
    broken = cli(folder, "--public-key", pem, "--policy", str(policy), "--json")
    assert broken.exit_code == 2
    assert "cannot read the policy" in json.loads(broken.stdout)["error"]


BOB_PRIVATE, BOB_PUBLIC = approver_keys.generate()
REPO, COMMIT_ID, RUN = "org/model", "c" * 40, "20261215T000000Z-00000000"


def statement_for(by: str, labels: list[str], findings: list[str]) -> bytes:
    body = {
        "schema": 1,
        "run_id": RUN,
        "repo": REPO,
        "commit": COMMIT_ID,
        "by": by.strip().lower(),
        "at": "2026-12-15T00:00:00+00:00",
        "reason": "checked",
        "covers": ["k"],
        "checks": labels,
        "warnings_digest": "d",
        "findings": findings,
    }
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()


def manifest(
    tmp_path: Path,
    warnings: dict[str, list[str]],
    approvals: list[tuple[str, list[str], list[str], str | None]],
    drop: tuple[str, ...] = (),
) -> Path:
    """A signed-looking manifest: each warning with its finding identities, and each
    approval (by, labels, findings, private key or None) with its signed statement."""
    import base64

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    props = {"lazaret:run_id": RUN, "lazaret:approvals_mode": "team"}
    for label, ids in warnings.items():
        props[f"lazaret:warning:{label}"] = "finding: odd"
        for finding in ids:
            props[f"lazaret:finding:{finding}"] = f"{label}: odd"
    for number, (by, labels, findings, private) in enumerate(approvals, 1):
        base = f"lazaret:approval:{number}"
        props[f"{base}:by"] = by
        props[f"{base}:covers"] = " ".join(labels)
        props[f"{base}:signed"] = "true"
        raw = statement_for(by, labels, findings)
        props[f"{base}:statement"] = base64.b64encode(raw).decode()
        if private is not None:
            key_ = Ed25519PrivateKey.from_private_bytes(
                base64.b64decode(private.removeprefix("ed25519-private:"))
            )
            props[f"{base}:signature"] = base64.b64encode(key_.sign(raw)).decode()
        for name in drop:
            props.pop(f"{base}:{name}", None)
    path = tmp_path / "lazaret.cdx.json"
    bom = {"properties": [{"name": k, "value": v} for k, v in props.items()]}
    path.write_text(json.dumps(bom), encoding="utf-8")
    return path


def checked(path: Path, **policy: object) -> list[str]:
    from lazaret_ml.trust import consumer

    rules = {"signed_approvals": True, "approver_keys": {**ANA_KEYS}, **policy}
    return consumer.check(ConsumerPolicy.model_validate(rules), path, REPO, COMMIT_ID)


W = "scan/modelaudit"


def test_signed_approvals_need_one_verified_signature_by_default(tmp_path: Path) -> None:
    # min_approvers left at 0: a signature that does not verify must not pass.
    wrong = manifest(tmp_path, {W: ["a"]}, [("ana@example.com", [W], ["a"], MALLORY_PRIVATE)])
    assert checked(wrong) == [f"warning {W} has 0 signed approver(s), the policy needs 1"]
    right = manifest(tmp_path, {W: ["a"]}, [("ana@example.com", [W], ["a"], ANA_PRIVATE)])
    assert checked(right) == []


@pytest.mark.parametrize("missing", ["signature", "statement"])
def test_a_missing_signature_or_statement_never_counts(tmp_path: Path, missing: str) -> None:
    path = manifest(
        tmp_path, {W: ["a"]}, [("ana@example.com", [W], ["a"], ANA_PRIVATE)], drop=(missing,)
    )
    assert checked(path)


def test_an_approver_the_consumer_has_no_key_for_never_counts(tmp_path: Path) -> None:
    path = manifest(tmp_path, {W: ["a"]}, [("bob@example.com", [W], ["a"], BOB_PRIVATE)])
    assert checked(path)


def test_the_same_reviewer_counts_once(tmp_path: Path) -> None:
    keys = {**ANA_KEYS, "bob@example.com": BOB_PUBLIC}
    twice: list[tuple[str, list[str], list[str], str | None]] = [
        ("ana@example.com", [W], ["a"], ANA_PRIVATE),
        (" Ana@Example.com ", [W], ["a"], ANA_PRIVATE),
    ]
    path = manifest(tmp_path, {W: ["a"]}, twice)
    assert checked(path, approver_keys=keys, min_approvers=2) == [
        f"warning {W} has 1 signed approver(s), the policy needs 2"
    ]
    both = [twice[0], ("bob@example.com", [W], ["a"], BOB_PRIVATE)]
    assert checked(manifest(tmp_path, {W: ["a"]}, both), approver_keys=keys, min_approvers=2) == []


def test_every_warning_needs_its_own_signatures(tmp_path: Path) -> None:
    other = "resolve/author"
    path = manifest(
        tmp_path, {W: ["a"], other: ["b"]}, [("ana@example.com", [W], ["a"], ANA_PRIVATE)]
    )
    assert checked(path) == [f"warning {other} has 0 signed approver(s), the policy needs 1"]


def test_a_minimum_of_two_needs_two_verified_reviewers(tmp_path: Path) -> None:
    keys = {**ANA_KEYS, "bob@example.com": BOB_PUBLIC}
    path = manifest(tmp_path, {W: ["a"]}, [("ana@example.com", [W], ["a"], ANA_PRIVATE)])
    assert checked(path, approver_keys=keys, min_approvers=2)


def test_a_model_without_warnings_needs_no_approval(tmp_path: Path) -> None:
    assert checked(manifest(tmp_path, {}, [])) == []


def test_a_policy_that_can_never_be_met_is_refused() -> None:
    with pytest.raises(ValueError, match="min_approvers"):
        ConsumerPolicy(signed_approvals=True, min_approvers=2, approver_keys=ANA_KEYS)


@pytest.mark.parametrize(
    ("signed", "listed", "counts"),
    [
        (["a", "b"], ["a", "b"], True),  # exactly what was approved
        (["b", "a"], ["a", "b"], True),  # order does not matter
        (["a"], ["a", "b"], False),  # signed for a subset of the warning's findings
        (["a", "x"], ["a", "b"], False),  # a finding replaced
        ([], ["a"], False),  # signed with no identities for a warning that has some
    ],
)
def test_a_signature_counts_only_for_the_findings_it_names(
    tmp_path: Path, signed: list[str], listed: list[str], counts: bool
) -> None:
    path = manifest(tmp_path, {W: listed}, [("ana@example.com", [W], signed, ANA_PRIVATE)])
    assert (checked(path) == []) is counts


def test_the_manifest_records_the_findings_the_signature_covers(team: Path, key: Path) -> None:
    """The gate's manifest and the approver's signed statement agree on the findings."""
    import base64

    assert verify(team, key, None).verified
    _, props = _manifest_props(team)
    statement = json.loads(base64.b64decode(props["lazaret:approval:1:statement"]))
    listed = props.get("lazaret:approval:1:findings", "").split()
    assert sorted(listed) == sorted(statement["findings"])


def test_a_signed_approval_of_real_findings_verifies_end_to_end(tmp_path: Path, key: Path) -> None:
    """Identities given by the step, approved and signed, written to the manifest by
    promote, then checked by a consumer that holds only the approver's public key."""
    from lazaret_ml.findings import assign_all

    run = warned(tmp_path)
    check = run.step("scan").checks[-1]
    check.items = ["odd global in a.pkl", "odd global in b.pkl"]
    config = team_config(tmp_path, key)
    assign_all(run, tmp_path / "quarantine", config)
    assert len(check.identities()) == 2
    approval = run.sign_off("ana@example.com", "checked")
    approval.signature = approver_keys.sign(run, approval, ANA_PRIVATE)
    promote(tmp_path, run, config)
    assert run.promoted is not None
    policy = ConsumerPolicy(signed_approvals=True, approver_keys=ANA_KEYS)
    result = verify(tmp_path, key, policy)
    assert policy_check(result) == (Status.PASSED, "the manifest meets the consumer policy")
    path, props = _manifest_props(tmp_path)
    listed = [k for k in props if k.startswith("lazaret:finding:")]
    assert len(listed) == 2
    # A finding added to the manifest after the approver signed is not covered.
    bom = json.loads(path.read_text("utf-8"))
    bom["properties"].append({"name": "lazaret:finding:ffff", "value": "scan/modelaudit: new"})
    path.write_text(json.dumps(bom), encoding="utf-8")
    assert _signed_check(path, ANA_KEYS) == [
        "warning scan/modelaudit has 0 signed approver(s), the policy needs 1"
    ]
