"""`cmpnd optimize gepa <file>` stages the author's own file.

Every test here runs the real import check in a real child process against a real
staged ZIP, because what these prove is that the bytes the kernel would import are the
bytes the author wrote — and a mocked child proves nothing about that. The three
programs the first three tests stage are the three shapes the source generator this
path replaced got wrong: a metric whose signature annotates a type its own file
defines, a judge wrapped in a `dspy.Module` imported from a sibling file, and a field
read whose name collides with an import.
"""

from __future__ import annotations

import json
import zipfile
from io import BytesIO
from pathlib import Path

import pytest

from cmpnd import authored
from tests.dspy_features import needs_instruction_proposer

_PROGRAM = """import dspy

dspy.configure(lm=dspy.LM("openai/gpt-4o-mini"))
program = dspy.Predict("question -> answer")
trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
valset = [dspy.Example(question="3+3", answer="6").with_inputs("question")]
"""


def _write(tmp_path: Path, body: str, name: str = "task.py") -> Path:
    file = tmp_path / name
    file.write_text(body)
    return file


def _manifest(bundle: bytes) -> dict[str, object]:
    with zipfile.ZipFile(BytesIO(bundle)) as archive:
        return json.loads(archive.read("manifest.json"))


def _names(bundle: bytes) -> list[str]:
    with zipfile.ZipFile(BytesIO(bundle)) as archive:
        return sorted(archive.namelist())


def test_a_metric_annotating_a_type_its_own_file_defines(tmp_path):
    """The file defines `Rating`, the signature annotates `list[Rating]`, and the
    bundle carries the file — so there is no walk to miss the type and no generated
    module to raise `NameError` at import."""
    source = (
        _PROGRAM
        + """
from typing_extensions import TypedDict


class Rating(TypedDict):
    index: int
    score: int


class JudgeSet(dspy.Signature):
    trends: list[dict] = dspy.InputField()
    ratings: list[Rating] = dspy.OutputField()


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")
"""
    )
    prepared = authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")

    assert _names(prepared.program_bundle) == ["manifest.json", "task.py"]
    with zipfile.ZipFile(BytesIO(prepared.program_bundle)) as archive:
        assert archive.read("task.py") == source.encode()
    assert _manifest(prepared.program_bundle)["metric"] == "task.py"
    assert _manifest(prepared.program_bundle)["metric_entrypoint"] == "metric"


def test_a_judge_module_imported_from_a_sibling_include(tmp_path):
    """A `dspy.Module` in `judge.py` reaches the kernel as `judge.py`: the metric
    imports it there as it does here, and the class it names inside its own methods
    travels because the file does."""
    (tmp_path / "judge.py").write_text("""import dspy


class JudgeSet(dspy.Signature):
    answer: str = dspy.InputField()
    verdict: float = dspy.OutputField()


class LocalJudge(dspy.Module):
    def __init__(self):
        super().__init__()
        self.rate = dspy.Predict(JudgeSet)
""")
    source = (
        _PROGRAM
        + """
from judge import LocalJudge


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    LocalJudge()
    return dspy.Prediction(score=1.0, feedback="")
"""
    )
    prepared = authored.prepare_optimize_file(
        _write(tmp_path, source), optimizer="gepa", includes=[tmp_path / "judge.py"]
    )

    assert _names(prepared.program_bundle) == ["judge.py", "manifest.json", "task.py"]
    assert _manifest(prepared.program_bundle)["members"] == ["manifest.json", "judge.py", "task.py"]


def test_a_field_read_whose_name_collides_with_an_import(tmp_path):
    """`gold.subgenres` is a field of the example and `subgenres` is an import the
    metric never loads. Nothing here inspects bytecode, so nothing mistakes one for
    the other."""
    (tmp_path / "trend_spotter.py").write_text("subgenres = ['a', 'b']\n")
    source = (
        _PROGRAM
        + """
from trend_spotter import subgenres


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=float(bool(getattr(gold, "subgenres", subgenres))), feedback="")
"""
    )
    prepared = authored.prepare_optimize_file(
        _write(tmp_path, source), optimizer="gepa", includes=[tmp_path / "trend_spotter.py"]
    )

    assert "trend_spotter.py" in _names(prepared.program_bundle)


def test_the_datasets_leave_the_file_as_data_beside_the_authored_members(tmp_path):
    """The run's bundle is the program's bundle plus two NDJSON members, and the
    manifest's `members` names only the code — which is what lets an executor union
    the two mounts instead of refusing a conflict."""
    source = (
        _PROGRAM
        + """

def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")
"""
    )
    prepared = authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")

    assert _names(prepared.optimization_bundle) == [
        "manifest.json",
        "task.py",
        "trainset.ndjson",
        "valset.ndjson",
    ]
    assert _manifest(prepared.optimization_bundle)["members"] == ["manifest.json", "task.py"]
    assert _manifest(prepared.optimization_bundle) == _manifest(prepared.program_bundle)
    with zipfile.ZipFile(BytesIO(prepared.optimization_bundle)) as archive:
        rows = archive.read("trainset.ndjson").decode().strip().splitlines()
        assert [json.loads(row) for row in rows] == [{"inputs": {"question": "2+2"}, "labels": {"answer": "4"}}]
        assert prepared.facts.trainset_rows == 1 and prepared.facts.valset_rows == 1


def test_a_proposer_the_file_binds_is_named_by_the_manifest(tmp_path):
    source = (
        _PROGRAM
        + """

def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")


def proposer(candidate, reflective_dataset, components, lms=None):
    return {}
"""
    )
    prepared = authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")

    manifest = _manifest(prepared.optimization_bundle)
    assert manifest["proposer"] == "task.py"
    assert manifest["proposer_entrypoint"] == "proposer"
    assert prepared.facts.proposer_entrypoint == "proposer"


def test_a_file_that_binds_no_proposer_names_none(tmp_path):
    """Absence is a run that takes the platform's proposer, not a bundle built wrong."""
    source = (
        _PROGRAM
        + """

def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")
"""
    )
    prepared = authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")

    assert "proposer" not in _manifest(prepared.optimization_bundle)
    assert prepared.facts.proposer_entrypoint is None


@needs_instruction_proposer
def test_an_instruction_proposer_the_file_binds_travels_as_its_settings(tmp_path):
    """The kernel builds its own InstructionProposer from the settings, so the manifest
    names no proposer entrypoint and the settings ride beside the datasets as data."""
    source = (
        _PROGRAM
        + """
from dspy.teleprompt.gepa.instruction_proposal import InstructionProposer


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")


proposer = InstructionProposer(additional_instructions="Be terse.", max_chars=200)
"""
    )
    prepared = authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")

    assert "proposer" not in _manifest(prepared.optimization_bundle)
    assert prepared.facts.proposer_entrypoint is None
    assert "instruction_proposer.json" in _names(prepared.optimization_bundle)
    assert "instruction_proposer.json" not in _manifest(prepared.optimization_bundle)["members"]
    with zipfile.ZipFile(BytesIO(prepared.optimization_bundle)) as archive:
        settings = json.loads(archive.read("instruction_proposer.json"))
    assert settings["additional_instructions"] == "Be terse." and settings["max_chars"] == 200


def test_a_file_that_binds_no_metric_is_refused_naming_it(tmp_path):
    prepared = lambda: authored.prepare_optimize_file(_write(tmp_path, _PROGRAM), optimizer="gepa")  # noqa: E731
    with pytest.raises(authored.SourceCheckError, match="binds no 'metric'"):
        prepared()


def test_a_two_argument_metric_is_refused_as_dspy_gepa_refuses_it(tmp_path):
    """The import check applies ``dspy.GEPA``'s own metric check before anything is uploaded."""
    source = (
        _PROGRAM
        + """

def metric(gold, pred):
    return 1.0
"""
    )
    with pytest.raises(authored.SourceCheckError) as raised:
        authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")
    message = str(raised.value)
    assert message.startswith(
        "GEPA metric must accept five arguments: (gold, pred, trace, pred_name, pred_trace). "
        "See https://dspy.ai/api/optimizers/GEPA for details."
    )
    # The metric by its module, name and signature, at its line in the author's own file,
    # and no traceback through the SDK's check.
    line = source.splitlines().index("def metric(gold, pred):") + 1
    assert f"task.metric(gold, pred) at task.py:{line}" in message
    assert "Traceback" not in message and "cmpnd/" not in message


def test_a_file_binding_a_program_is_refused_when_a_deployment_names_one(tmp_path):
    source = (
        _PROGRAM
        + """

def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")
"""
    )
    with pytest.raises(authored.SourceCheckError, match="two answers to which program"):
        authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa", program_allowed=False)


def test_a_file_binding_no_program_carries_only_the_run_bundle(tmp_path):
    """What `--deployment-id` stages: a metric, its datasets, and no program to deploy."""
    source = """import dspy

trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
valset = [dspy.Example(question="3+3", answer="6").with_inputs("question")]


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")
"""
    prepared = authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa", program_allowed=False)

    assert prepared.program_bundle is None
    assert prepared.facts.program_entrypoint is None
    manifest = _manifest(prepared.optimization_bundle)
    assert "program" not in manifest and "entrypoint" not in manifest
    assert manifest["metric"] == "task.py"


def test_a_file_that_binds_no_valset_is_refused_naming_it(tmp_path):
    source = """import dspy

program = dspy.Predict("question -> answer")
trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")
"""
    with pytest.raises(authored.SourceCheckError, match="binds no 'valset'"):
        authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")


def test_the_file_path_never_asks_the_packager_to_write_a_metric(tmp_path, monkeypatch):
    """The generator this path replaced is not patched, it is bypassed — and the way
    to keep it bypassed is to fail if anything calls it."""
    from cmpnd import packaging

    def refuse(*_args, **_kwargs):
        raise AssertionError("the authored optimize path must not generate source")

    monkeypatch.setattr(packaging, "_generate_standalone_source", refuse)
    monkeypatch.setattr(packaging, "_generate_metric_source", refuse)
    monkeypatch.setattr(packaging, "generate_proposer_source", refuse)
    source = (
        _PROGRAM
        + """

def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")


def proposer(candidate, reflective_dataset, components, lms=None):
    return {}
"""
    )
    authored.prepare_optimize_file(_write(tmp_path, source), optimizer="gepa")


# --------------------------------------------------------------------------
# What `optimize_authored` does with what was staged
# --------------------------------------------------------------------------


class _Result:
    deployment_id = "d_best"
    score = 0.9


def _staged(program_bundle=b"program-zip", members=None):
    return authored.PreparedOptimize(
        optimization_bundle=b"run-zip",
        program_bundle=program_bundle,
        members=members if members is not None else {"task.py": b"metric = 1\n"},
        facts=authored.OptimizeFacts(program_entrypoint="program" if program_bundle else None),
        dependency_versions={"python": "3.12.0", "dspy": "3.3.1", "cmpnd": "0.0.0"},
    )


def test_the_program_is_deployed_from_the_same_bundle_the_metric_travels_in(monkeypatch):
    from cmpnd import configuration, deployment, optimization

    monkeypatch.setattr(
        configuration,
        "require_config",
        lambda: configuration.Config(api_key="k", endpoint="https://e", program_id="p_0123456789Ab"),
    )
    deployed: dict[str, object] = {}
    monkeypatch.setattr(
        deployment,
        "deploy_bundle_under",
        lambda bundle, facts, program, **kwargs: (
            deployed.update(bundle=bundle, facts=facts, program_id=program, **kwargs) or "d_parent"
        ),
    )
    ran: dict[str, object] = {}

    def steps(cfg, bundle, deployment_id, **kwargs):
        ran.update(bundle=bundle, deployment_id=deployment_id)
        return "d_best", 0.9, "op_run"

    monkeypatch.setattr(optimization, "_run_optimization", steps)

    result = optimization.optimize_authored(
        _staged(),
        optimizer="gepa",
        reflection_lm="openai/gpt-4o",
        max_metric_calls=10,
        cfg=configuration.require_config(),
    )

    assert deployed["bundle"] == b"program-zip"
    # The config's program id names the deployment the file's program becomes.
    assert deployed["program_id"] == "p_0123456789Ab"
    # The deployment only starts the run, so it is no version of the program.
    assert deployed["starts_run"] is True
    assert ran["bundle"] == b"run-zip" and ran["deployment_id"] == "d_parent"
    assert result.deployment_id == "d_best" and result.score == 0.9


def test_a_member_the_deployment_holds_with_different_bytes_is_refused_here(monkeypatch):
    """The executor mounts both bundles as one directory and refuses this. The CLI can
    say which file differs, because it has both."""
    import httpx

    from cmpnd import configuration, optimization

    monkeypatch.setattr(
        configuration,
        "require_config",
        lambda: configuration.Config(api_key="k", endpoint="https://e", program_id="p_0123456789Ab"),
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("path") == "judge.py":
            return httpx.Response(200, content=b"a different judge\n")
        return httpx.Response(200, json={"members": ["manifest.json", "judge.py", "program.py"]})

    real_client = httpx.Client
    monkeypatch.setattr(
        optimization.httpx, "Client", lambda **kwargs: real_client(transport=httpx.MockTransport(handler))
    )

    with pytest.raises(ValueError, match="judge.py"):
        optimization.optimize_authored(
            _staged(program_bundle=None, members={"judge.py": b"the judge the metric brings\n"}),
            optimizer="gepa",
            deployment_id="d_parent",
            reflection_lm="openai/gpt-4o",
            max_metric_calls=10,
            cfg=configuration.require_config(),
        )


def test_a_member_both_hold_identically_is_one_file_and_not_a_conflict(monkeypatch):
    import httpx

    from cmpnd import configuration, optimization

    monkeypatch.setattr(
        configuration,
        "require_config",
        lambda: configuration.Config(api_key="k", endpoint="https://e", program_id="p_0123456789Ab"),
    )
    shared = b"the one judge\n"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("path") == "judge.py":
            return httpx.Response(200, content=shared)
        return httpx.Response(200, json={"members": ["manifest.json", "judge.py", "program.py"]})

    real_client = httpx.Client
    monkeypatch.setattr(
        optimization.httpx, "Client", lambda **kwargs: real_client(transport=httpx.MockTransport(handler))
    )
    monkeypatch.setattr(optimization, "_run_optimization", lambda *args, **kwargs: ("d_best", 0.9, "op_run"))

    result = optimization.optimize_authored(
        _staged(program_bundle=None, members={"judge.py": shared}),
        optimizer="gepa",
        deployment_id="d_parent",
        reflection_lm="openai/gpt-4o",
        max_metric_calls=10,
        cfg=configuration.require_config(),
    )

    assert result.deployment_id == "d_best"
