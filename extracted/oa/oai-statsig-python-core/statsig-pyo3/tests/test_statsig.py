from statsig_python_core import Statsig, StatsigOptions, StatsigUser, notify_python_fork
from pytest_httpserver import HTTPServer
import json
import threading
from utils import get_test_data_resource
import pytest


def test_runtime_thread_start_callback_runs_on_each_statsig_worker():
    notify_python_fork()
    callback_thread_ids = []
    callback_lock = threading.Lock()
    callbacks_complete = threading.Event()

    def on_thread_start():
        with callback_lock:
            callback_thread_ids.append(threading.get_ident())
            if len(callback_thread_ids) == 2:
                callbacks_complete.set()

    statsig = Statsig(
        "secret-key",
        StatsigOptions(
            sdk_runtime_thread_count=2,
            runtime_thread_start_callback=on_thread_start,
        ),
    )

    assert callbacks_complete.wait(timeout=5)
    assert len(set(callback_thread_ids)) == 2

    del statsig
    notify_python_fork()


@pytest.fixture
def statsig_setup(httpserver: HTTPServer):
    dcs_content = get_test_data_resource("eval_proj_dcs.json")
    json_data = json.loads(dcs_content)
    json_data["dynamic_configs"]["big_number"]["servedVersion"] = 7
    json_data["feature_gates"]["test_public"]["servedVersion"] = 6

    httpserver.expect_request(
        "/v2/download_config_specs"
    ).respond_with_json(json_data)

    httpserver.expect_request("/v1/get_id_lists", method="POST").respond_with_json({})
    httpserver.expect_request("/v1/log_event").respond_with_json({"success": True})

    options = StatsigOptions(
        specs_url=httpserver.url_for("/v2/download_config_specs"),
        id_lists_url=httpserver.url_for("/v1/get_id_lists"),
        log_event_url=httpserver.url_for("/v1/log_event"),
    )
    statsig = Statsig("secret-key", options)

    statsig.initialize().wait()

    yield statsig

    # Teardown
    statsig.shutdown().wait()


def _assert_json_round_trip(evaluation):
    data = evaluation.to_dict()
    assert isinstance(data, dict)
    assert data["name"] == evaluation.name
    assert isinstance(data["details"], dict)
    assert json.loads(json.dumps(data)) == data
    return data


def test_check_gate(statsig_setup):
    statsig = statsig_setup

    assert statsig.check_gate(StatsigUser("a-user"), "test_public")


def test_get_feature_gate(statsig_setup):
    statsig = statsig_setup
    gate = statsig.get_feature_gate(StatsigUser("a-user"), "test_public")

    assert gate.value is True
    assert gate.name == "test_public"
    assert gate.rule_id == "6X3qJgyfwA81IJ2dxI7lYp"
    assert gate.id_type == "userID"
    assert gate.details.reason == "Network:Recognized"
    assert gate.details.served_version == 6
    assert isinstance(gate.details.lcut, int)
    assert isinstance(gate.details.received_at, int)
    data = _assert_json_round_trip(gate)
    assert data["value"] is True


def test_get_dynamic_config(statsig_setup):
    statsig = statsig_setup
    user = StatsigUser("my_user")
    config = statsig.get_dynamic_config(user, "big_number")

    assert isinstance(config.value, dict)
    assert config.get_float("foo", 0.0) == config.value["foo"] == 1e21
    assert config.get_integer("rar", 1) == config.value["rar"] == 9999999999
    assert config.get("missing", "default") == "default"
    assert config.get_integer("missing", -1) == -1
    assert "missing" not in config.value
    assert config.name == "big_number"
    assert config.rule_id == "default"
    assert config.id_type == "userID"
    assert config.details.reason == "Network:Recognized"
    assert config.details.served_version == 7
    assert isinstance(config.details.lcut, int)
    assert isinstance(config.details.received_at, int)
    data = _assert_json_round_trip(config)
    assert data["value"] == config.get_value() == config.value

    nested = statsig.get_dynamic_config(user, "operating_system_config")
    assert nested.value["obj"] == {"a": "bc"}
    assert nested.value["arr"] == ["hi", "there"]


def test_get_experiment(statsig_setup):
    statsig = statsig_setup
    experiment = statsig.get_experiment(
        StatsigUser("my_user"), "experiment_with_many_params"
    )

    value = experiment.value
    assert isinstance(value, dict)
    assert experiment.get_string("a_string", "ERR") == value["a_string"] == "test_2"
    assert experiment.name == "experiment_with_many_params"
    assert experiment.rule_id == "7kGqFczL8Ztc2vv3tWGmvO"
    assert experiment.id_type == "userID"
    assert experiment.group_name == "Test #2"
    assert experiment.details.reason == "Network:Recognized"
    assert isinstance(experiment.details.lcut, int)
    assert isinstance(experiment.details.received_at, int)
    data = _assert_json_round_trip(experiment)
    assert data["value"] == experiment.get_value() == value


def test_get_layer(statsig_setup):
    statsig = statsig_setup
    layer = statsig.get_layer(StatsigUser("my_user"), "layer_with_many_params")

    value = layer.get_value()
    assert isinstance(value, dict)
    assert layer.get_string("a_string", "ERR") == value["a_string"] == "test_2"
    assert layer.name == "layer_with_many_params"
    assert layer.rule_id == "7kGqFczL8Ztc2vv3tWGmvO"
    assert layer.details.reason == "Network:Recognized"
    assert isinstance(layer.details.lcut, int)
    assert isinstance(layer.details.received_at, int)
    data = _assert_json_round_trip(layer)
    assert data["__value"] == value


def test_gcir(statsig_setup):
    statsig = statsig_setup

    response_data = statsig.get_client_initialize_response(StatsigUser("my_user"))
    response = json.loads(response_data)

    assert len(response["feature_gates"]) > 0
    assert len(response["dynamic_configs"]) > 0
    assert len(response["layer_configs"]) > 0
