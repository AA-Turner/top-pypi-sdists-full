import json

import pytest
from pytest_httpserver import HTTPServer
from statsig_python_core import StatsigOptions, Statsig

from utils import get_test_data_resource


@pytest.fixture
def statsig_setup(httpserver: HTTPServer):
    dcs_content = get_test_data_resource("eval_proj_dcs.json")
    json_data = json.loads(dcs_content)

    httpserver.expect_request(
        "/v2/download_config_specs"
    ).respond_with_json(json_data)

    httpserver.expect_request("/v1/log_event").respond_with_json({"success": True})

    httpserver.expect_request("/v1/get_id_lists").respond_with_json({})

    yield httpserver


def test_initialize_with_details_success(statsig_setup):
    mock_server = statsig_setup
    options = StatsigOptions(
        specs_url=mock_server.url_for("/v2/download_config_specs"),
        id_lists_url=mock_server.url_for("/v1/get_id_lists"),
        log_event_url=mock_server.url_for("/v1/log_event"),
    )
    statsig = Statsig("secret-key", options)

    init_details = statsig.initialize_with_details().result()
    assert init_details.is_config_spec_ready
    assert init_details.is_id_list_ready is True
    assert init_details.init_success
    assert init_details.duration > 0
    assert init_details.source == "Network"
    assert init_details.failure_details is None


def test_is_config_spec_ready_reports_current_specs_state(statsig_setup):
    mock_server = statsig_setup
    options = StatsigOptions(
        specs_url=mock_server.url_for("/v2/download_config_specs"),
        id_lists_url=mock_server.url_for("/v1/get_id_lists"),
        log_event_url=mock_server.url_for("/v1/log_event"),
    )
    statsig = Statsig("secret-key", options)

    try:
        assert not statsig.is_config_spec_ready()

        statsig.initialize().wait()

        assert statsig.is_config_spec_ready()
    finally:
        statsig.shutdown().wait()


def test_initialize_with_details_failure(statsig_setup):
    mock_server = statsig_setup
    options = StatsigOptions(
        specs_url="invalid-url",
        id_lists_url=mock_server.url_for("/v1/get_id_lists"),
        log_event_url=mock_server.url_for("/v1/log_event"),
    )
    statsig = Statsig("secret-key", options)

    init_details = statsig.initialize_with_details().result()
    assert not init_details.is_config_spec_ready
    assert init_details.is_id_list_ready is True
    assert init_details.init_success
    assert init_details.duration >= 0
    assert init_details.source == "NoValues"
    assert init_details.failure_details is not None
