"""Binding declarations preserve aliases without merging equal LM objects."""

from types import SimpleNamespace

import pytest

from cmpnd import lm_configuration as lc
from tests._deployment_signature_helpers import available_signature, known_metadata


@pytest.fixture(autouse=True)
def reset():
    lc.begin_authored()
    yield
    lc.reset()


def test_object_aliases_share_declaration_but_equal_objects_do_not():
    lm = SimpleNamespace(model="custom/model")
    other = SimpleNamespace(model="custom/model")
    lc.configure_lm(lm, supported_params=["response_format"], supports_response_schema=True)
    resolved = lc.resolve({"default-lm": lm, "judge": lm, "other": other})
    assert resolved["default-lm"] == resolved["judge"]
    assert "other" not in resolved
    assert resolved["judge"]["model"] == "custom/model"


@pytest.mark.parametrize("effort", ["low", "none", "high"])
def test_deployment_binding_retains_dspy_reasoning_effort(effort):
    lm = SimpleNamespace(model="openai/example", dump_state=lambda: {"reasoning_effort": effort, "api_key": "secret"})
    binding = lc.lm_binding(lm, "program LM", sampling_keys=lc.DEPLOYMENT_SAMPLING_KEYS)
    assert binding["sampling"] == {"reasoning_effort": effort}


@pytest.mark.parametrize("effort", [None, 42, {"budget": 32}, ""])
def test_deployment_binding_omits_malformed_reasoning_effort(effort):
    lm = SimpleNamespace(model="openai/example", dump_state=lambda: {"reasoning_effort": effort})
    binding = lc.lm_binding(lm, "program LM", sampling_keys=lc.DEPLOYMENT_SAMPLING_KEYS)
    assert "reasoning_effort" not in binding.get("sampling", {})


def test_deployment_binding_never_sends_the_retired_effort_name():
    lm = SimpleNamespace(
        model="openai/example", dump_state=lambda: {"reasoning_effort": None, "thinking_effort": "low"}
    )
    binding = lc.lm_binding(lm, "program LM", sampling_keys=lc.DEPLOYMENT_SAMPLING_KEYS)
    assert "sampling" not in binding


def test_named_and_object_declarations_must_agree():
    lm = SimpleNamespace(model="custom/model")
    lc.configure_lm(lm, supported_params=["response_format"])
    lc.configure_lm("judge", supports_response_schema=False)
    with pytest.raises(ValueError, match="conflicting.*judge"):
        lc.resolve({"judge": lm})


def test_repeated_identical_declarations_are_idempotent():
    lc.configure_lm("judge", supported_params=["response_format"])
    lc.configure_lm("judge", supported_params=["response_format"])
    assert list(lc.resolve({"judge": "custom/model"})) == ["judge"]
    with pytest.raises(ValueError, match="conflicting.*judge"):
        lc.configure_lm("judge", supported_params=[])


def test_unresolved_declarations_name_the_target():
    lc.configure_lm("jduge", supported_params=["response_format"])
    with pytest.raises(ValueError, match="unresolved.*jduge"):
        lc.resolve({"judge": "custom/model"})


def test_an_unbound_object_is_not_matched_by_model_name():
    lc.configure_lm(SimpleNamespace(model="custom/model"), supported_params=[])
    with pytest.raises(ValueError, match="unresolved.*object"):
        lc.resolve({"judge": SimpleNamespace(model="custom/model")})


def test_mutating_the_model_requires_a_new_declaration():
    lm = SimpleNamespace(model="custom/original")
    lc.configure_lm(lm, supported_params=["response_format"])
    lm.model = "custom/replacement"
    with pytest.raises(ValueError, match="model changed.*new declaration"):
        lc.resolve({"judge": lm})


def test_restored_declaration_rejects_model_substitution_and_conflicts():
    lc.configure_lm("judge", supported_params=["response_format"])
    stored = lc.resolve({"judge": "custom/original"})
    lc.reset()
    lc.restore(stored)
    assert lc.resolve({"judge": "custom/original"}) == stored
    with pytest.raises(ValueError, match="model changed.*judge"):
        lc.resolve({"judge": "custom/replacement"})
    with pytest.raises(ValueError, match="conflicting.*judge"):
        lc.restore({"judge": {**stored["judge"], "model": "custom/replacement"}})


def test_generated_program_packages_the_resolved_default_binding():
    import io
    import json
    import zipfile

    import dspy

    from cmpnd import packaging

    lm = dspy.LM("openai/example")
    program = dspy.Predict("question -> answer")
    program.set_lm(lm)
    lc.configure_lm(lm, supported_params=["response_format"])
    with zipfile.ZipFile(io.BytesIO(packaging.generate_source_zip(program))) as archive:
        declarations = json.loads(archive.read("manifest.json"))["lm_capabilities"]
    assert declarations == lc.resolve({"default-lm": lm})


@pytest.mark.parametrize(
    "kwargs",
    [
        {"supported_params": "response_format"},
        {"supported_params": [3]},
        {"supports_response_schema": "yes"},
        {"supports_response_schema": True, "supported_params": []},
        {"supports_function_calling": "yes"},
        {"supports_reasoning": 1},
    ],
)
def test_invalid_capability_values_are_rejected(kwargs):
    with pytest.raises(ValueError):
        lc.configure_lm("judge", **kwargs)


def test_a_declaration_carries_only_what_was_stated():
    """An unstated capability is absent, so the kernel keeps what DSPy reports for it."""
    lm = SimpleNamespace(model="openai/gpt-4o")
    lc.configure_lm(lm, supports_function_calling=False, supports_reasoning=True)
    assert lc.resolve({"judge": lm}) == {
        "judge": {"model": "openai/gpt-4o", "supports_function_calling": False, "supports_reasoning": True}
    }


def test_a_schema_stated_without_parameters_keeps_dspys_parameters():
    lm = SimpleNamespace(model="openai/gpt-4o")
    lc.configure_lm(lm, supports_response_schema=True)
    assert lc.resolve({"judge": lm}) == {"judge": {"model": "openai/gpt-4o", "supports_response_schema": True}}


def test_stating_nothing_declares_nothing_but_binds_the_object():
    lm = SimpleNamespace(model="openai/gpt-4o")
    lc.configure_lm(lm)
    assert lc.resolve({"judge": lm}) == {"judge": {"model": "openai/gpt-4o"}}


def test_a_restored_declaration_keeps_each_stated_capability():
    stored = {
        "judge": {
            "model": "custom/model",
            "supports_function_calling": True,
            "supports_reasoning": False,
            "supports_response_schema": True,
            "supported_params": ["response_format", "tools"],
        }
    }
    lc.restore(stored)
    assert lc.resolve({"judge": "custom/model"}) == stored


def test_a_stored_system_one_declaration_in_the_earlier_shape_restores():
    # A completed optimization's saved bundle keeps the declaration its SDK wrote, and
    # continuing the run loads that bundle again.
    stored = {
        "judge": {
            "model": "typesafe/jev-latest",
            "supported_params": [],
            "supports_response_schema": False,
            "dialect": "system_one",
        }
    }
    lc.restore(stored)
    assert lc.resolve({"judge": "typesafe/jev-latest"}) == {
        "judge": {"model": "typesafe/jev-latest", "protocol": "system_one"}
    }


def test_a_stored_system_one_declaration_that_states_a_capability_is_refused():
    stored = {
        "judge": {
            "model": "typesafe/jev-latest",
            "supported_params": ["response_format"],
            "dialect": "system_one",
        }
    }
    with pytest.raises(lc.LMConfigurationError, match="System One binding"):
        lc.restore(stored)


def test_generated_optimization_replays_the_same_snapshot_for_metric_and_proposer():
    import io
    import zipfile

    from cmpnd import optimization

    lc.configure_lm("judge", supported_params=["response_format"])
    declarations = lc.resolve({"judge": "custom/model"})
    bundle = optimization._build_optimization_bundle([], [], metric, propose, declarations)
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        for member in ["metric.py", "proposer.py"]:
            namespace = {}
            lc.reset()
            exec(archive.read(member), namespace)
            assert lc.resolve({"judge": "custom/model"}) == declarations


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return 1.0


def propose(candidate, dataset, components, lms=None):
    return candidate


def test_authored_bundle_pins_the_default_model():
    import io
    import json
    import zipfile

    from cmpnd import authored

    prepared = authored.prepare_stdin(
        """
import cmpnd
import dspy
lm = dspy.LM("openai/example")
cmpnd.configure_lm(lm, supported_params=["response_format"], supports_response_schema=True)
dspy.configure(lm=lm)
program = dspy.Predict("question -> answer")
""",
        api_key="test_key",
    )
    with zipfile.ZipFile(io.BytesIO(prepared.bundle)) as archive:
        declaration = json.loads(archive.read("manifest.json"))["lm_capabilities"]["default-lm"]
    assert declaration == {
        "model": "openai/example",
        "supported_params": ["response_format"],
        "supports_response_schema": True,
    }


def test_authored_optimization_preserves_shared_object_and_named_declarations():
    import io
    import json
    import zipfile

    from cmpnd import authored

    prepared = authored.prepare_optimize_stdin(
        """
import cmpnd
import dspy
lm = dspy.LM("openai/example")
cmpnd.configure_lm(lm, supported_params=["response_format"])
cmpnd.configure_lm("proposer", supported_params=["response_format"], supports_response_schema=True)
dspy.configure(lm=lm)
program = dspy.Predict("question -> answer")
lms = {"judge": lm, "proposer": dspy.LM("openai/other")}
trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
valset = trainset
def metric(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
    return dspy.Prediction(score=1, feedback="ok")
def proposer(candidate, dataset, components, lms=None):
    return candidate
""",
        optimizer="gepa",
        api_key="test_key",
    )
    for bundle in [prepared.program_bundle, prepared.optimization_bundle]:
        assert bundle is not None
        with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
            declarations = json.loads(archive.read("manifest.json"))["lm_capabilities"]
        assert declarations["default-lm"] == declarations["judge"]
        assert declarations["proposer"]["model"] == "openai/other"
        assert declarations["proposer"]["supports_response_schema"] is True


def test_runtime_rejects_an_unbound_object_instead_of_matching_its_model():
    lc.configure_lm(SimpleNamespace(model="custom/model"), supported_params=["response_format"])
    with pytest.raises(lc.LMConfigurationError, match="unresolved LM object"):
        lc.resolve_call({"default-lm": "custom/model"}, {"default-lm": "custom/model"})


def test_authored_optimization_keeps_lm_arguments_configured_after_preparation():
    import io
    import json
    import zipfile
    from unittest.mock import patch

    import dspy

    from cmpnd import authored, configuration, optimization

    prepared = authored.prepare_optimize_stdin(
        """
import dspy
trainset = [dspy.Example(question="2+2").with_inputs("question")]
valset = trainset
def metric(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
    return dspy.Prediction(score=1, feedback="ok")
""",
        optimizer="gepa",
        program_allowed=False,
    )
    judge = dspy.LM("openai/example")
    lc.configure_lm(judge, supported_params=["response_format"], supports_response_schema=True)
    with (
        patch.object(configuration, "require_config", autospec=True, return_value=configuration.Config(api_key="test")),
        patch.object(optimization, "_refuse_conflicting_members", autospec=True),
        patch.object(
            optimization, "_deployment_signature_facts", autospec=True, return_value=authored.ProgramFacts.minimal()
        ),
        patch.object(optimization, "_run_optimization", autospec=True, return_value=("d_best", 1.0, "op_run")) as run,
    ):
        optimization.optimize_authored(
            prepared,
            optimizer="gepa",
            deployment_id="d_parent",
            lms={"judge": judge},
            max_metric_calls=1,
            cfg=configuration.require_config(),
        )
    with zipfile.ZipFile(io.BytesIO(run.call_args.args[1])) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["lm_capabilities"] == lc.resolve({"judge": judge})
        assert archive.read("program.py") == prepared.members["program.py"]


def test_independent_local_workflows_do_not_retain_other_objects():
    lc.reset()
    first = SimpleNamespace(model="custom/first")
    second = SimpleNamespace(model="custom/second")
    lc.configure_lm(first, supported_params=["response_format"])
    assert lc.resolve({"judge": first})["judge"]["model"] == "custom/first"
    lc.configure_lm(second, supported_params=[])
    assert lc.resolve({"judge": second})["judge"]["model"] == "custom/second"
    assert lc.resolve({"judge": first})["judge"]["supported_params"] == ["response_format"]
    assert lc.resolve({"judge": SimpleNamespace(model="custom/first")}) == {}


def test_named_declarations_require_authored_scope():
    lc.reset()
    with pytest.raises(lc.LMConfigurationError, match="authored"):
        lc.configure_lm("judge", supported_params=[])


@pytest.mark.parametrize("value", [[], None, {"judge": []}, {"judge": None}])
def test_malformed_snapshots_are_binding_errors(value):
    with pytest.raises(lc.LMConfigurationError):
        lc.restore(value)


def test_existing_deployment_preserves_model_for_capability_resolution(monkeypatch):
    from functools import partial

    import httpx

    from cmpnd import configuration, optimization

    def respond(request):
        assert request.url.path == "/api/v1/deployments/d_existing/signature"
        metadata = known_metadata(inputs=[])
        metadata["interface"]["outputs"] = []
        return httpx.Response(200, json=available_signature("d_existing", metadata=metadata))

    monkeypatch.setattr(httpx, "Client", partial(httpx.Client, transport=httpx.MockTransport(respond)))
    facts = optimization._deployment_signature_facts(
        configuration.Config(api_key="test", endpoint="https://example.test"), "d_existing"
    )
    assert facts is not None
    assert facts.model == "custom/model"
    lc.configure_lm("default-lm", supported_params=["response_format"])
    assert lc.resolve({"default-lm": facts.model})["default-lm"]["model"] == "custom/model"
