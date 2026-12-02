"""``cmpnd.LMOverrides`` writes a deploy's ``lm_overrides``, and ``cmpnd.LMSettings`` reads the
deployment GET's ``lm_settings``.

The override keys are the deploy contract's: ``model`` and the ``SamplingParameters`` keys the
worker applies (``docs/worker-api.yaml``), each sampling value a JSON scalar. The read fixture is
the body serve's own GET test answers (``serve/internal/deploymentsapi/lm_settings_read_test.go``).
"""

from __future__ import annotations

import dataclasses
import json
import math
import pathlib

import pytest
import yaml

import cmpnd
from cmpnd.lm_settings import (
    EffectiveLMSettings,
    KernelSource,
    LMOverrides,
    LMSettings,
    LMSettingsError,
    LMSettingsRecord,
    Overlay,
    ProviderDefault,
    SDKSource,
    SetTo,
    Unknown,
    Unset,
)

# The keys the worker drops before the kernel sees them, so a deploy may not override them.
_UNAPPLIED = {"response_format", "tools", "tool_choice"}


def _spec_sampling() -> dict[str, object]:
    spec = pathlib.Path(__file__).parents[2] / "docs" / "worker-api.yaml"
    return yaml.safe_load(spec.read_text())["components"]["schemas"]["SamplingParameters"]["properties"]


class TestLMOverridesKeys:
    def test_the_fields_are_model_and_the_sampling_keys_the_worker_applies(self):
        fields = {f.name for f in dataclasses.fields(LMOverrides)}
        assert fields == {"model", *(set(_spec_sampling()) - _UNAPPLIED)}

    def test_each_field_takes_the_type_the_spec_gives_its_key(self):
        expected = {"number": float, "integer": int, "string": str, "boolean": bool}
        for key, schema in _spec_sampling().items():
            if key in _UNAPPLIED:
                continue
            assert isinstance(schema, dict)
            # `stop` is a string or a list in the spec; a deploy takes only a scalar.
            want = str if key == "stop" else expected[schema["type"]]
            assert LMOverrides.KEY_TYPES[key] is want, key

    def test_it_is_exported(self):
        assert cmpnd.LMOverrides is LMOverrides
        assert cmpnd.LMSettings is LMSettings


class TestLMOverridesWire:
    def test_only_the_fields_set_travel(self):
        overrides = LMOverrides(reasoning_effort="high", temperature=0.2, model="openai/gpt-5-mini")
        assert overrides.to_wire() == {"reasoning_effort": "high", "temperature": 0.2, "model": "openai/gpt-5-mini"}

    def test_false_and_zero_are_values_not_absence(self):
        assert LMOverrides(logprobs=False, temperature=0, seed=0).to_wire() == {
            "logprobs": False,
            "temperature": 0,
            "seed": 0,
        }

    def test_nothing_set_is_empty(self):
        assert LMOverrides().to_wire() == {}
        assert not LMOverrides()
        assert LMOverrides(n=1)

    def test_it_is_frozen(self):
        overrides = LMOverrides(temperature=0.1)
        with pytest.raises(dataclasses.FrozenInstanceError):
            overrides.temperature = 0.5  # pyright: ignore[reportAttributeAccessIssue]


class TestLMOverridesRefusals:
    @pytest.mark.parametrize(
        ("kwargs", "error", "match"),
        [
            ({"temperature": "hot"}, TypeError, r"temperature must be a number"),
            ({"temperature": True}, TypeError, r"temperature must be a number"),
            ({"temperature": math.nan}, ValueError, r"temperature must be a finite number"),
            ({"max_tokens": 1.5}, TypeError, r"max_tokens must be an integer"),
            ({"max_tokens": True}, TypeError, r"max_tokens must be an integer"),
            ({"logprobs": 1}, TypeError, r"logprobs must be true or false"),
            ({"stop": ["\n"]}, TypeError, r"stop must be a string"),
            ({"reasoning_effort": ""}, ValueError, r"reasoning_effort must not be empty"),
            ({"model": "  "}, ValueError, r"model must not be empty"),
        ],
    )
    def test_a_value_of_the_wrong_type_is_refused(self, kwargs, error, match):
        with pytest.raises(error, match=match):
            LMOverrides(**kwargs)

    def test_an_unknown_key_is_refused_by_the_constructor(self):
        with pytest.raises(TypeError):
            LMOverrides(effort="high")  # pyright: ignore[reportCallIssue]


class TestLMOverridesFromAssignments:
    def test_each_value_parses_as_its_keys_type(self):
        overrides = LMOverrides.from_assignments(
            [
                "reasoning_effort=high",
                "temperature=0.2",
                "max_tokens=512",
                "logprobs=true",
                "model=openai/gpt-5-mini",
                "stop=END=1",
            ]
        )
        assert overrides == LMOverrides(
            reasoning_effort="high",
            temperature=0.2,
            max_tokens=512,
            logprobs=True,
            model="openai/gpt-5-mini",
            stop="END=1",
        )

    def test_a_string_value_stays_verbatim(self):
        assert LMOverrides.from_assignments(["stop=123"]).stop == "123"

    def test_a_whitespace_stop_is_a_stop(self) -> None:
        assert LMOverrides(stop="\n").to_wire() == {"stop": "\n"}
        with pytest.raises(ValueError, match="stop must not be empty"):
            LMOverrides(stop="")
        with pytest.raises(ValueError, match="reasoning_effort must not be empty"):
            LMOverrides(reasoning_effort=" ")

    def test_an_unknown_key_names_the_nearest_one(self):
        with pytest.raises(ValueError, match=r"'reasoning_efort'.*reasoning_effort"):
            LMOverrides.from_assignments(["reasoning_efort=high"])

    def test_a_dropped_sampling_key_is_unknown(self):
        with pytest.raises(ValueError, match=r"'response_format' is not an LM setting"):
            LMOverrides.from_assignments(["response_format=json"])

    @pytest.mark.parametrize(
        ("assignment", "match"),
        [
            ("temperature", r"KEY=VALUE"),
            ("=0.2", r"KEY=VALUE"),
            ("temperature=warm", r"temperature takes a number"),
            ("max_tokens=1.5", r"max_tokens takes an integer"),
            ("logprobs=yes", r"logprobs takes true or false"),
            ("temperature=nan", r"temperature takes a number"),
            ("reasoning_effort=", r"reasoning_effort must not be empty"),
            ("temperature=null", r"temperature takes a number"),
        ],
    )
    def test_a_malformed_assignment_is_refused(self, assignment, match):
        with pytest.raises(ValueError, match=match):
            LMOverrides.from_assignments([assignment])

    def test_a_key_given_twice_is_refused(self):
        with pytest.raises(ValueError, match=r"temperature.*more than once"):
            LMOverrides.from_assignments(["temperature=0.1", "temperature=0.2"])


# The body serve's TestTheDeploymentGETAnswersTheRecordAndItsResolution answers, as serve
# encodes it: the record in canonical form and each binding's resolution.
_GET_LM_SETTINGS = json.loads("""
{"effective": {"default-lm": {
    "max_tokens": {"value": 100, "from": "kernel"},
    "model": {"value": "openai/gpt-5-mini", "from": "sdk"},
    "reasoning_effort": {"value": "high", "from": "deploy"},
    "temperature": {"value": 0.70, "from": "sdk"},
    "top_p": {"unknown": true, "from": "kernel"}}},
 "record": {"version": 1, "bindings": {"default-lm": {
    "source": {
      "sdk": {"set": {"model": "openai/gpt-5-mini", "temperature": 0.70}},
      "kernel": {"set": {"max_tokens": 100, "reasoning_effort": "low"}, "unknown": ["top_p"],
                 "inspected": {"source_digest": "sha256:src", "kernel_digest": "sha256:kernel"}}},
    "overlays": [{"origin": "deploy", "set": {"reasoning_effort": "high"}}]}}}}
""")


class TestLMSettingsRead:
    def test_the_effective_settings_decode_per_binding(self):
        settings = LMSettings.from_wire(_GET_LM_SETTINGS)
        eff = settings.binding("default-lm")
        assert eff["model"] == SetTo(value="openai/gpt-5-mini", layer="sdk")
        assert eff["temperature"] == SetTo(value=0.7, layer="sdk")
        assert eff["reasoning_effort"] == SetTo(value="high", layer="deploy")
        assert eff["max_tokens"] == SetTo(value=100, layer="kernel")
        assert eff["top_p"] == Unknown(layer="kernel")
        assert eff.model == "openai/gpt-5-mini"

    def test_a_key_no_layer_mentioned_is_the_providers_default(self):
        eff = LMSettings.from_wire(_GET_LM_SETTINGS).binding("default-lm")
        assert eff["seed"] == ProviderDefault()
        assert "seed" not in eff.entries

    def test_a_binding_the_answer_lacks_resolves_to_provider_defaults(self):
        eff = LMSettings.from_wire(_GET_LM_SETTINGS).binding("judge")
        assert eff == EffectiveLMSettings(entries={})
        assert eff.model is None

    def test_the_record_decodes_its_layers(self):
        record = LMSettings.from_wire(_GET_LM_SETTINGS).record
        assert isinstance(record, LMSettingsRecord)
        binding = record.bindings["default-lm"]
        assert binding.sdk == SDKSource(values={"model": "openai/gpt-5-mini", "temperature": 0.7})
        assert binding.kernel == KernelSource(
            values={"max_tokens": 100, "reasoning_effort": "low"},
            unknown=("top_p",),
            source_digest="sha256:src",
            kernel_digest="sha256:kernel",
        )
        assert binding.overlays == (Overlay(origin="deploy", values={"reasoning_effort": "high"}),)

    def test_unset_and_unattributed_decode(self):
        settings = LMSettings.from_wire(
            {
                "effective": {
                    "default-lm": {
                        "reasoning_effort": {"unset": True, "from": "sweep"},
                        "temperature": {"value": 0.3, "from": "deploy", "unattributed": True},
                        "seed": {"provider_default": True},
                    }
                },
                "record": {
                    "version": 1,
                    "bindings": {
                        "default-lm": {
                            "source": {},
                            "overlays": [
                                {"origin": "deploy", "set": {"temperature": 0.3}, "attributed": False},
                                {"origin": "sweep", "unset": ["reasoning_effort"]},
                            ],
                        }
                    },
                },
            }
        )
        eff = settings.binding("default-lm")
        assert eff["reasoning_effort"] == Unset(layer="sweep")
        assert eff["temperature"] == SetTo(value=0.3, layer="deploy", unattributed=True)
        assert eff["seed"] == ProviderDefault()
        assert settings.record is not None
        overlays = settings.record.bindings["default-lm"].overlays
        assert overlays[0] == Overlay(origin="deploy", values={"temperature": 0.3}, attributed=False)
        assert overlays[1] == Overlay(origin="sweep", unset=("reasoning_effort",))

    def test_the_empty_record_an_older_row_holds(self):
        settings = LMSettings.from_wire({"effective": {}, "record": {"version": 1, "bindings": {}}})
        assert settings.effective == {}
        assert settings.record == LMSettingsRecord(bindings={})

    def test_a_sampling_key_this_sdk_does_not_know_decodes(self):
        settings = LMSettings.from_wire(
            {"effective": {"default-lm": {"min_p": {"value": 0.05, "from": "deploy"}}}, "record": None}
        )
        assert settings.binding("default-lm")["min_p"] == SetTo(value=0.05, layer="deploy")

    def test_a_record_version_this_sdk_does_not_read_keeps_the_effective_settings(self):
        settings = LMSettings.from_wire(
            {
                "effective": {"default-lm": {"model": {"value": "openai/gpt-5", "from": "sdk"}}},
                "record": {"version": 2, "bindings": {"default-lm": {"layers": []}}},
            }
        )
        assert settings.record is None
        assert settings.binding("default-lm").model == "openai/gpt-5"

    def test_fields_a_newer_serve_adds_are_ignored(self):
        settings = LMSettings.from_wire(
            {
                "effective": {"default-lm": {"model": {"value": "m", "from": "sdk", "note": "x"}}},
                "record": {"version": 1, "bindings": {"default-lm": {"source": {"sdk": {"set": {}}}, "extra": 1}}},
                "observed": {},
            }
        )
        assert settings.binding("default-lm").model == "m"

    @pytest.mark.parametrize(
        ("value", "match"),
        [
            ("nope", r"lm_settings must be an object"),
            ({"effective": []}, r"lm_settings.effective must be an object"),
            ({"effective": {"default-lm": {"model": {"from": "sdk"}}}}, r"default-lm.model.*value, unset, unknown"),
            (
                {"effective": {"default-lm": {"temperature": {"value": [1], "from": "sdk"}}}},
                r"default-lm.temperature.value must be a number, a string or a boolean",
            ),
            (
                {"effective": {"default-lm": {"temperature": {"value": 1, "from": "elsewhere"}}}},
                r"default-lm.temperature.from 'elsewhere' is not a layer",
            ),
        ],
    )
    def test_a_malformed_answer_is_refused(self, value, match):
        with pytest.raises(LMSettingsError, match=match):
            LMSettings.from_wire(value)
