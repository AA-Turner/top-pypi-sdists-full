import json

import pytest
from pytest_httpserver import HTTPServer
from statsig_python_core import Statsig, StatsigOptions, StatsigUser

from mock_scrapi import MockScrapi
from utils import get_test_data_resource

SEC_EXPO_AS_PRIMARY_FLAGS = {"sec_expo_as_primary:abc123"}
SEC_EXPO_AS_PRIMARY_FLAG_BUCKET = 307
EMAIL_EXPOSURE = {"gate": "test_email", "gateValue": "false", "ruleID": "default"}
GLOBAL_HOLDOUT_EXPOSURE = {
    "gate": "global_holdout",
    "gateValue": "false",
    "ruleID": "3QoA4ncNdVGBaMt3N1KYjz:0.50:1",
}


def _create_statsig(httpserver: HTTPServer, experimental_flags, sec_expo_number):
    mock_scrapi = MockScrapi(httpserver)
    dcs_content = json.loads(get_test_data_resource("eval_proj_dcs.json"))
    if sec_expo_number is not None:
        dcs_content.setdefault("sdk_configs", {})["sec_expo_number"] = sec_expo_number

    mock_scrapi.stub(
        "/v2/download_config_specs",
        response=json.dumps(dcs_content),
        method="GET",
    )
    mock_scrapi.stub("/v1/get_id_lists", response="{}", method="POST")
    mock_scrapi.stub("/v1/log_event", response='{"success": true}', method="POST")

    options = StatsigOptions()
    options.specs_url = mock_scrapi.url_for_endpoint("/v2/download_config_specs")
    options.id_lists_url = mock_scrapi.url_for_endpoint("/v1/get_id_lists")
    options.log_event_url = mock_scrapi.url_for_endpoint("/v1/log_event")
    options.output_log_level = "none"
    options.experimental_flags = experimental_flags

    # SDKs with the same key share rollout settings, including omitted values.
    statsig = Statsig(f"secret-sec-expo-{sec_expo_number}", options)
    statsig.initialize().wait()

    return statsig, mock_scrapi


def _assert_exposures(events, event_name, metadata, secondary, *, promoted):
    primary, *others = events
    assert primary["eventName"] == event_name
    for key, value in metadata.items():
        assert primary["metadata"][key] == value

    if not promoted:
        assert primary["secondaryExposures"] == secondary
        assert others == []
        return

    assert primary["secondaryExposures"] == []
    assert [event["metadata"] for event in others] == secondary
    for event in others:
        assert event["eventName"] == "statsig::gate_exposure"
        assert event["secondaryExposures"] == []
        assert event["user"] == primary["user"]
        assert event["time"] == primary["time"]


@pytest.mark.parametrize(
    "experimental_flags, sec_expo_number, promoted",
    [
        (None, 1000, False),
        (SEC_EXPO_AS_PRIMARY_FLAGS, None, False),
        (SEC_EXPO_AS_PRIMARY_FLAGS, 0, False),
        (SEC_EXPO_AS_PRIMARY_FLAGS, SEC_EXPO_AS_PRIMARY_FLAG_BUCKET, False),
        (SEC_EXPO_AS_PRIMARY_FLAGS, SEC_EXPO_AS_PRIMARY_FLAG_BUCKET + 1, True),
        (SEC_EXPO_AS_PRIMARY_FLAGS, 1000, True),
    ],
)
def test_secondary_exposures_roll_out_from_zero_to_thousand(
    httpserver: HTTPServer, experimental_flags, sec_expo_number, promoted
):
    statsig, mock_scrapi = _create_statsig(
        httpserver, experimental_flags, sec_expo_number
    )
    try:
        assert statsig.check_gate(
            StatsigUser("a_user_id"), "test_nested_gate_condition"
        )
        statsig.flush_events().wait()
        _assert_exposures(
            mock_scrapi.get_logged_events(),
            "statsig::gate_exposure",
            {
                "gate": "test_nested_gate_condition",
                "gateValue": "true",
                "ruleID": "6MlXHRavmo1ujM1NkZNjhQ",
            },
            [
                EMAIL_EXPOSURE,
                {
                    "gate": "test_environment_tier",
                    "gateValue": "false",
                    "ruleID": "default",
                },
            ],
            promoted=promoted,
        )
    finally:
        statsig.shutdown().wait()


@pytest.mark.parametrize(
    "evaluate, event_name, metadata, secondary",
    [
        pytest.param(
            lambda statsig: statsig.get_dynamic_config(
                StatsigUser("a_user_id"), "operating_system_config"
            ),
            "statsig::config_exposure",
            {"config": "operating_system_config", "ruleID": "default"},
            [EMAIL_EXPOSURE],
            id="dynamic_config",
        ),
        pytest.param(
            lambda statsig: statsig.get_experiment(
                StatsigUser("a-user", email="daniel@statsig.com"),
                "running_exp_in_unlayered_with_holdout",
            ),
            "statsig::config_exposure",
            {
                "config": "running_exp_in_unlayered_with_holdout",
                "ruleID": "5suobe8yyvznqasn9Ph1dI",
            },
            [
                GLOBAL_HOLDOUT_EXPOSURE,
                {
                    "gate": "exp_holdout",
                    "gateValue": "false",
                    "ruleID": "1rEqLOpCROaRafv7ubGgax",
                },
            ],
            id="experiment",
        ),
        pytest.param(
            lambda statsig: statsig.get_layer(
                StatsigUser("a_user_id"), "layer_in_global_holdout"
            ).get_string("shared_param", ""),
            "statsig::layer_exposure",
            {"config": "layer_in_global_holdout", "parameterName": "shared_param"},
            [GLOBAL_HOLDOUT_EXPOSURE],
            id="layer",
        ),
    ],
)
def test_dynamic_config_experiment_and_layer_log_secondary_exposures_as_primary(
    httpserver: HTTPServer, evaluate, event_name, metadata, secondary
):
    statsig, mock_scrapi = _create_statsig(
        httpserver, SEC_EXPO_AS_PRIMARY_FLAGS, sec_expo_number=1000
    )
    try:
        evaluate(statsig)
        statsig.flush_events().wait()
        _assert_exposures(
            mock_scrapi.get_logged_events(),
            event_name,
            metadata,
            secondary,
            promoted=True,
        )
    finally:
        statsig.shutdown().wait()
