"""The provenance check on its own, against statements built in the test."""

import copy
from typing import Any

from lazaret_ml.trust import provenance

COMMIT = "a" * 40
FILES = {
    "model.safetensors": "1" * 64,
    "config.json": "2" * 64,
    "lazaret.cdx.json": "3" * 64,
    "lazaret.intoto.json": "4" * 64,
}


def statement() -> dict[str, Any]:
    return {
        "_type": provenance.STATEMENT_TYPE,
        "predicateType": provenance.PREDICATE_TYPE,
        "subject": [
            {"name": "config.json", "digest": {"sha256": "2" * 64}},
            {"name": "model.safetensors", "digest": {"sha256": "1" * 64}},
        ],
        "predicate": {
            "buildDefinition": {
                "buildType": provenance.BUILD_TYPE,
                "externalParameters": {"repo": "org/m", "mode": "normal"},
                "resolvedDependencies": [
                    {
                        "name": "source",
                        "uri": f"git+https://huggingface.co/org/m@{COMMIT}",
                        "digest": {"gitCommit": COMMIT},
                    }
                ],
            },
            "runDetails": {
                "byproducts": [{"name": "lazaret.cdx.json", "digest": {"sha256": "3" * 64}}]
            },
        },
    }


def test_a_matching_statement_passes() -> None:
    assert provenance.check(statement(), "org/m", COMMIT, FILES) == []


def test_another_commit_fails() -> None:
    problems = provenance.check(statement(), "org/m", "b" * 40, FILES)
    assert problems == [
        f"source is git+https://huggingface.co/org/m@{COMMIT}, not org/m@{'b' * 40}"
    ]


def test_another_repo_fails() -> None:
    assert provenance.check(statement(), "org/other", COMMIT, FILES)[0].startswith("source is")


def test_changed_hash_and_missing_subject_fail() -> None:
    files = dict(FILES, **{"model.safetensors": "9" * 64})
    del files["config.json"]
    assert provenance.check(statement(), "org/m", COMMIT, files) == [
        "subject missing: config.json",
        "hash differs from the provenance: model.safetensors",
    ]


def test_manifest_hash_must_match() -> None:
    files = dict(FILES, **{"lazaret.cdx.json": "8" * 64})
    assert provenance.check(statement(), "org/m", COMMIT, files) == [
        "the manifest's hash differs from the provenance"
    ]


def test_wrong_types_fail() -> None:
    bad = copy.deepcopy(statement())
    bad["predicateType"] = "https://slsa.dev/provenance/v0.2"
    bad["_type"] = "https://in-toto.io/Statement/v0.1"
    bad["predicate"]["buildDefinition"]["buildType"] = "https://example.invalid/other"
    assert len(provenance.check(bad, "org/m", COMMIT, FILES)) == 3


def test_not_a_statement_fails() -> None:
    junks: list[Any] = list(({}, [], {"subject": "x"}, {"subject": [], "predicate": {}}))
    for junk in junks:
        assert provenance.check(junk, "org/m", COMMIT, FILES) == [
            "lazaret.intoto.json is not a Lazaret provenance statement"
        ]


def test_worker_images_come_from_the_sandbox_checks() -> None:
    from lazaret_ml.hub.source import ModelRef
    from lazaret_ml.runs import Check, Status, StepId, new_run

    one, two = "sha256:" + "a" * 64, "sha256:" + "b" * 64
    run = new_run(ModelRef("org/m", "main"))
    used: list[tuple[StepId, str]] = [("download", one), ("scan", one), ("rebuild", two)]
    for step_id, image_id in used:
        detail = f"docker + gVisor x (DirectFS off), image lazaret-worker:1 ({image_id}); kernel"
        run.step(step_id).checks.append(Check(name="sandbox", status=Status.PASSED, detail=detail))
    run.step("scan").checks.append(
        Check(name="other", status=Status.PASSED, detail=f"image fake:1 ({'sha256:' + 'c' * 64})")
    )
    assert provenance.worker_images(run) == [
        {"image": "lazaret-worker:1", "id": one},
        {"image": "lazaret-worker:1", "id": two},
    ]
