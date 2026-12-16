"""Compare fresh context reads with full DynamicConfig results and emitted events."""

import copy
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_native_user_context as native_context
from statsig_python_core import (
    DynamicConfigEvaluationOptions,
    EvaluationCache,
    StatsigUserContext,
)

make_sdk = native_context.make_sdk
FLAG = "python_dynamic_context_value_reason"
CONFIG = "operating_system_config"


def _specs():
    specs = native_context._specs()
    config = specs["dynamic_configs"][CONFIG]
    template = copy.deepcopy(config["rules"][0])
    specs["condition_map"]["custom-operation"] = {
        "type": "user_field",
        "targetValue": ["read"],
        "operator": "any",
        "field": "operation",
        "additionalValues": {},
        "idType": "userID",
    }
    config["rules"] = [
        dict(
            template,
            passPercentage=100,
            conditions=["custom-operation"],
            returnValue={"read": [1, {"retain": False, "optional": None}]},
        )
    ]
    config["defaultValue"] = {"write": [1]}
    return specs


def _events(sdk, log):
    assert sdk.flush_events().wait(10)
    return [native_context._event_payload(e) for e in native_context._exposures(log)]


@pytest.mark.parametrize(
    "flags, silent, frozen, cached, full_reads",
    [
        (None, True, False, False, 1),
        (set(), True, False, False, 1),
        ({FLAG + "_invalid"}, True, False, False, 1),
        ({FLAG}, False, False, False, 1),
        ({FLAG}, True, True, False, 1),
        ({FLAG}, True, False, True, 1),
        ({FLAG}, True, False, False, 0),
    ],
)
def test_only_opted_in_silent_reads_skip_full_result(
    make_sdk, monkeypatch, flags, silent, frozen, cached, full_reads
):
    sdk, log, _ = make_sdk(
        experimental_flags=flags,
        evaluation_cache=EvaluationCache() if cached else None,
    )
    original = sdk.get_dynamic_config_with_context
    calls = []

    def traced(*args, **kwargs):
        calls.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(sdk, "get_dynamic_config_with_context", traced)
    options = DynamicConfigEvaluationOptions(
        disable_exposure_logging=silent, freeze_value=frozen
    )
    result = sdk.get_dynamic_config_value_with_context(
        StatsigUserContext(), CONFIG, "one", None, options
    )
    assert result is not None
    assert len(calls) == full_reads
    assert len(_events(sdk, log)) == int(not silent)


@pytest.mark.parametrize("cached", [False, True])
def test_value_reason_mutation_and_exposures_match_full_reads(make_sdk, cached):
    control = EvaluationCache() if cached else None
    trial = EvaluationCache() if cached else None
    base, left, _ = make_sdk(specs=_specs(), evaluation_cache=control)
    fast, right, _ = make_sdk(
        specs=_specs(), experimental_flags={FLAG}, evaluation_cache=trial
    )
    context = StatsigUserContext(custom={"operation": "read"})
    for i in range(16):
        opts = DynamicConfigEvaluationOptions(
            disable_exposure_logging=(i % 2 == 0), freeze_value=(i % 4 >= 2)
        )
        for name in (CONFIG, "missing"):
            for overlay in (None, {"operation": "write"}, None):
                args = (context, name, f"id-{i}", overlay, opts)
                result = base.get_dynamic_config_with_context(*args)
                value, reason = fast.get_dynamic_config_value_with_context(*args)
                assert type(value) is type(result.value)
                assert (value, reason) == (
                    result.value,
                    result.get_evaluation_details().reason,
                )
                if name == CONFIG and not opts.freeze_value and not cached:
                    if overlay:
                        value["write"].clear()
                    else:
                        assert value["read"][1]["retain"] is False
                        value["read"][1]["retain"] = True
    expected = _events(base, left)
    assert expected and _events(fast, right) == expected
    if cached:
        assert (control.misses, control.hits) == (trial.misses, trial.hits)


def test_concurrent_overlays_are_isolated(make_sdk):
    fast, events, _ = make_sdk(specs=_specs(), experimental_flags={FLAG})
    context = StatsigUserContext(custom={"operation": "read"})
    opts = DynamicConfigEvaluationOptions(disable_exposure_logging=True)

    def one(index):
        overlay = {"operation": "write"} if index % 2 else None
        value, _ = fast.get_dynamic_config_value_with_context(
            context, CONFIG, str(index), overlay, opts
        )
        assert set(value) == ({"write"} if overlay else {"read"})
        value.clear()

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(one, range(160)))
    assert not _events(fast, events)


def test_fresh_user_and_override_on_each_read(make_sdk):
    sdk, events, _ = make_sdk(specs=_specs(), experimental_flags={FLAG})
    context = StatsigUserContext(custom={"operation": "read"})
    opts = DynamicConfigEvaluationOptions(disable_exposure_logging=True)
    sdk.override_dynamic_config(CONFIG, {"overridden": True}, "selected")
    for user_id in ("selected", "other", "selected"):
        expected = sdk.get_dynamic_config_with_context(
            context, CONFIG, user_id, None, opts
        )
        value, reason = sdk.get_dynamic_config_value_with_context(
            context, CONFIG, user_id, None, opts
        )
        assert (value, reason) == (
            expected.value,
            expected.get_evaluation_details().reason,
        )
        assert ("overridden" in value) == (user_id == "selected")
    assert not _events(sdk, events)
