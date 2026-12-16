import json
from time import sleep
from typing import Optional
import pytest

from statsig_python_core import (
    DataStore,
    DataStoreBase,
    SpecAdapterConfig,
    StatsigOptions,
    StatsigUser,
    Statsig,
    DataStoreResponse,
    DataStoreBytesResponse,
    DataStoreGetBytesRequest,
)
from pytest_httpserver import HTTPServer
from utils import get_test_data_resource, get_test_data_resource_bytes

known_lcut = 1767981029384

dcs_content = get_test_data_resource("eval_proj_dcs.json")
json_data = json.loads(dcs_content)
eval_proj_protobuf = get_test_data_resource_bytes("eval_proj_dcs.pb.br")

del json_data["checksum"]
NO_UPDATE_BYTES_RESPONSE = json.dumps({"has_updates": False}).encode()

updated_dcs_json_data = json_data.copy()
if "time" in updated_dcs_json_data:
    updated_dcs_json_data["time"] += 10


class MockDataStore(DataStore):
    VERBOSE = False

    def __init__(self, test_param: str = ""):
        super().__init__()
        self.test_param = test_param
        self.init_called = False
        self.content_set = None
        self.get_called_count = 0
        self.should_poll = False

    def initialize(self):
        self.init_called = True
        self._log("Initializing MockDataStore")

    def shutdown(self):
        self._log("Shutting down MockDataStore")

    def get(self, key: str) -> Optional[DataStoreResponse]:
        self._log(f"Getting value for key: {key}")
        self.get_called_count += 1
        return DataStoreResponse(result=dcs_content, time=1234567890)

    def set(self, key: str, value: str, time: Optional[int] = None):
        self.content_set = value
        self._log(f"Setting value for key: {key}")

    def support_polling_updates_for(self, key: str) -> bool:
        self._log(
            f"Checking if polling updates are supported for key: {key}: should_poll={self.should_poll}"
        )
        return self.should_poll

    def _log(self, message: str):
        if self.VERBOSE:
            print(message)


class MockBytesDataStore(DataStore):
    VERBOSE = False

    def __init__(self, test_param: str = ""):
        super().__init__()
        self.test_param = test_param
        self.init_called = False
        self.content_set = None
        self.stored_time = 1767981029384
        self.stored_checksum = "8506699639233708000"
        self.get_called_count = 0
        self.get_bytes_called_count = 0
        self.get_bytes_requests = []
        self.set_called_count = 0
        self.set_bytes_called_count = 0
        self.returned_no_update = False
        self.should_poll = False
        # DataStore only auto-registers byte methods defined on the concrete class.
        self.get_bytes_fn = self.get_bytes
        self.set_bytes_fn = self.set_bytes

    def initialize(self):
        self.init_called = True
        self._log("Initializing MockBytesDataStore")

    def shutdown(self):
        self._log("Shutting down MockBytesDataStore")

    def get(self, key: str) -> Optional[DataStoreResponse]:
        self.get_called_count += 1
        return None

    def set(self, key: str, value: str, time: Optional[int] = None):
        self.set_called_count += 1
        self._log(f"Setting value for key via string path: {key}")

    def get_bytes(
        self,
        key: str,
        request: Optional[DataStoreGetBytesRequest] = None,
    ) -> Optional[DataStoreBytesResponse]:
        self._log(f"Getting bytes for key: {key}")
        self.get_bytes_called_count += 1
        self.get_bytes_requests.append(request)
        if request is not None and request.checksum is not None and request.checksum == self.stored_checksum:
            self.returned_no_update = True
            return DataStoreBytesResponse(
                result=NO_UPDATE_BYTES_RESPONSE,
                time=request.since_time,
                checksum=request.checksum,
                has_updates=False,
            )
        return DataStoreBytesResponse(result=eval_proj_protobuf, time=1234567890, checksum=self.stored_checksum)

    def set_bytes(
        self,
        key: str,
        value: bytes,
        time: Optional[int] = None,
        checksum: Optional[str] = None,
    ):
        self.content_set = value
        self.stored_time = time
        self.stored_checksum = checksum
        self.set_bytes_called_count += 1
        self._log(f"Setting bytes for key: {key}")

    def support_polling_updates_for(self, key: str) -> bool:
        self._log(
            f"Checking if polling updates are supported for key: {key}: should_poll={self.should_poll}"
        )
        return self.should_poll

    def _log(self, message: str):
        if self.VERBOSE:
            print(message)


class ReadOnlyBytesDataStore(MockBytesDataStore):
    def is_read_only(self) -> bool:
        return True


class FailingReadOnlyBytesDataStore(MockBytesDataStore):
    def is_read_only(self) -> bool:
        raise RuntimeError("Unable to determine datastore role")


class WriteOnceBytesDataStore(MockBytesDataStore):
    def write_once(self) -> bool:
        return True


class FailingWriteOnceBytesDataStore(MockBytesDataStore):
    def write_once(self) -> bool:
        raise RuntimeError("Unable to determine datastore write policy")


@pytest.fixture
def statsig_setup(httpserver: HTTPServer):
    data_store = MockDataStore(test_param="test_param")

    httpserver.expect_request(
        "/v2/download_config_specs"
    ).respond_with_json(updated_dcs_json_data)
    httpserver.expect_request("/v1/log_event").respond_with_json({"success": True})

    options = StatsigOptions(
        specs_url=httpserver.url_for("/v2/download_config_specs"),
        log_event_url=httpserver.url_for("/v1/log_event"),
        data_store=data_store,
        specs_sync_interval_ms=1,
    )

    statsig = Statsig("secret-key", options)
    user = StatsigUser(user_id="test_user_id")

    yield statsig, data_store, user

    statsig.shutdown().wait()


@pytest.fixture
def statsig_bytes_setup(httpserver: HTTPServer, request):
    mode = getattr(request, "param", "writable")
    store_type = {
        "writable": MockBytesDataStore,
        "legacy": MockBytesDataStore,
        "read_only": ReadOnlyBytesDataStore,
        "error": FailingReadOnlyBytesDataStore,
        "write_once": WriteOnceBytesDataStore,
        "write_once_error": FailingWriteOnceBytesDataStore,
    }[mode]
    data_store = store_type(test_param="test_param")
    if mode == "legacy":
        del data_store.is_read_only_fn
        del data_store.write_once_fn

    httpserver.expect_request(
        "/v2/download_config_specs"
    ).respond_with_json(updated_dcs_json_data)
    httpserver.expect_request("/v1/log_event").respond_with_json({"success": True})

    options = StatsigOptions(
        specs_url=httpserver.url_for("/v2/download_config_specs"),
        log_event_url=httpserver.url_for("/v1/log_event"),
        data_store=data_store,
        specs_sync_interval_ms=1,
    )

    statsig = Statsig("secret-key", options)
    user = StatsigUser(user_id="test_user_id")

    yield statsig, data_store, user

    statsig.shutdown().wait()


@pytest.mark.parametrize("explicit_url", [False, True])
def test_datastore_only_specs_need_an_explicit_manifest_url(httpserver, explicit_url):
    httpserver.expect_request("/manifest").respond_with_json({})
    options = StatsigOptions(
        data_store=MockDataStore(),
        spec_adapter_configs=[SpecAdapterConfig("data_store")],
        id_lists_url=httpserver.url_for("/manifest") if explicit_url else None,
        disable_all_logging=True,
    )
    sdk = Statsig("secret-test", options)
    try:
        details = sdk.initialize_with_details().result()
        assert details.is_config_spec_ready
        assert details.is_id_list_ready is (True if explicit_url else None)
        assert len(httpserver.log) == int(explicit_url)
    finally:
        sdk.shutdown().wait()


@pytest.mark.parametrize("flags", [None, set(), {"python_specs_snapshot_export=true"}])
def test_specs_export_requires_exact_opt_in(flags):
    sdk = Statsig(
        "secret-test",
        StatsigOptions(
            data_store=MockDataStore(),
            spec_adapter_configs=[SpecAdapterConfig("data_store")],
            disable_all_logging=True,
            experimental_flags=flags,
        ),
    )
    try:
        assert sdk.initialize_with_details().result().is_config_spec_ready
        assert sdk.export_specs_snapshot() is None
    finally:
        sdk.shutdown().wait()


def test_export_specs_snapshot_once_for_offline_replay(httpserver: HTTPServer):
    path = "/v2/download_config_specs"
    httpserver.expect_request(path).respond_with_data(
        dcs_content, content_type="application/json"
    )
    sdk = Statsig(
        "secret-test",
        StatsigOptions(
            specs_url=httpserver.url_for(path),
            disable_all_logging=True,
            experimental_flags={"python_specs_snapshot_export"},
        ),
    )
    try:
        assert sdk.export_specs_snapshot() is None
        sdk.initialize().wait()
        payload = sdk.export_specs_snapshot()
        assert payload is not None
        assert sdk.export_specs_snapshot() is None
    finally:
        sdk.shutdown().wait()

    snapshot = json.loads(payload)
    assert snapshot["response_format"] == "dcs-v2"
    assert snapshot["time"] == known_lcut

    class FrozenStore(DataStore):
        def is_read_only(self):
            return True

        def get(self, key):
            return DataStoreResponse(result=payload, time=snapshot["time"])

    offline = Statsig(
        "secret-offline",
        StatsigOptions(
            data_store=FrozenStore(),
            spec_adapter_configs=[SpecAdapterConfig("data_store")],
            fallback_to_statsig_api=False,
            disable_all_logging=True,
        ),
    )
    try:
        assert offline.initialize_with_details().result().is_config_spec_ready
        assert offline.check_gate(StatsigUser("a-user"), "test_public")
    finally:
        offline.shutdown().wait()


def test_data_store_usage_get_with_test_param():
    data_store = MockDataStore(test_param="test_param")
    assert data_store.test_param == "test_param"


def test_data_store_usage_get(statsig_setup):
    statsig, data_store, user = statsig_setup
    data_store.should_poll = True
    statsig.initialize().wait()

    gate = statsig.get_feature_gate(user, "test_public")

    statsig.flush_events().wait()

    assert data_store.init_called
    assert gate.details.reason == "Adapter(DataStore):Recognized"
    assert gate.value is True
    assert gate.details.lcut == known_lcut

    for _ in range(100):
        if data_store.get_called_count >= 2:
            break
        sleep(0.05)

    assert data_store.get_called_count > 1


def test_data_store_usage_set(statsig_setup):
    statsig, data_store, user = statsig_setup
    data_store.should_poll = False
    statsig.initialize().wait()

    gate = statsig.get_feature_gate(user, "test_public")

    assert data_store.init_called
    assert gate.details.reason == "Adapter(DataStore):Recognized"
    sleep(1)

    gate_after = statsig.get_feature_gate(user, "test_public")
    statsig.flush_events().wait()

    assert gate_after.value is True
    assert gate_after.details.lcut == known_lcut + 10
    assert data_store.get_called_count == 1
    assert data_store.content_set is not None
    assert json.loads(data_store.content_set) == updated_dcs_json_data


@pytest.mark.parametrize("statsig_bytes_setup", ["writable", "legacy"], indirect=True)
def test_data_store_usage_get_bytes(statsig_bytes_setup):
    statsig, data_store, user = statsig_bytes_setup
    statsig.initialize().wait()

    gate = statsig.get_feature_gate(user, "test_public")

    statsig.flush_events().wait()

    assert data_store.init_called
    assert gate.details.reason == "Adapter(DataStore):Recognized"
    assert gate.value is True
    assert gate.details.lcut == known_lcut

    for _ in range(5):
        if data_store.set_bytes_called_count > 0:
            break
        sleep(0.05)

    assert data_store.get_bytes_called_count >= 1
    assert data_store.get_called_count == 0
    assert data_store.set_bytes_called_count > 0


@pytest.mark.parametrize(
    "statsig_bytes_setup",
    ["read_only", "error", "write_once", "write_once_error"],
    indirect=True,
)
def test_data_store_write_policy_retains_bootstrap_and_network_updates(statsig_bytes_setup):
    statsig, data_store, user = statsig_bytes_setup
    statsig.initialize().wait()

    gate = statsig.get_feature_gate(user, "test_public")
    assert gate.value is True
    assert gate.details.lcut == known_lcut
    assert gate.details.reason == "Adapter(DataStore):Recognized"
    assert data_store.get_bytes_called_count > 0

    for _ in range(100):
        gate = statsig.get_feature_gate(user, "test_public")
        if gate.details.lcut == known_lcut + 10:
            break
        sleep(0.05)

    assert gate.value is True
    assert gate.details.lcut == known_lcut + 10
    expected_writes = int(isinstance(
        data_store, (WriteOnceBytesDataStore, FailingWriteOnceBytesDataStore)
    ))
    for _ in range(100):
        if data_store.set_bytes_called_count == expected_writes:
            break
        sleep(0.05)
    assert data_store.set_bytes_called_count == expected_writes
    assert data_store.set_called_count == 0


def test_data_store_is_writable_by_default():
    assert DataStoreBase().is_read_only() is False
    assert DataStore().is_read_only() is False
    assert DataStoreBase().write_once() is False
    assert DataStore().write_once() is False


def test_data_store_usage_get_bytes_request_has_since_time_after_initial_poll(statsig_bytes_setup):
    statsig, data_store, user = statsig_bytes_setup
    data_store.should_poll = True
    statsig.initialize().wait()

    gate = statsig.get_feature_gate(user, "test_public")
    assert gate.details.reason == "Adapter(DataStore):Recognized"

    for _ in range(100):
        if data_store.get_bytes_called_count >= 2:
            break
        sleep(0.05)

    assert data_store.get_bytes_called_count >= 2

    first_request = data_store.get_bytes_requests[0]
    second_request = data_store.get_bytes_requests[1]

    assert isinstance(first_request, DataStoreGetBytesRequest)
    assert first_request.since_time is None
    assert first_request.checksum is None
    assert isinstance(second_request, DataStoreGetBytesRequest)
    assert second_request.since_time is not None


def test_data_store_usage_get_bytes_request_checksum_match_returns_no_update(statsig_bytes_setup):
    statsig, data_store, user = statsig_bytes_setup
    data_store.should_poll = True
    statsig.initialize().wait()

    gate = statsig.get_feature_gate(user, "test_public")
    assert gate.details.reason == "Adapter(DataStore):Recognized"

    for _ in range(100):
        if data_store.get_bytes_called_count >= 2:
            break
        sleep(0.05)

    assert data_store.get_bytes_called_count >= 2
    assert data_store.returned_no_update

    request_with_checksum = next(
        request
        for request in data_store.get_bytes_requests
        if request is not None and request.checksum is not None
    )
    assert request_with_checksum.checksum == data_store.stored_checksum
    assert request_with_checksum.since_time == data_store.stored_time

    # no second write should occur when server responds with {"has_updates": false}
    for _ in range(100):
        if data_store.get_bytes_called_count > 2:
            break
        sleep(0.05)



def test_data_store_usage_set_bytes(statsig_bytes_setup):
    statsig, data_store, user = statsig_bytes_setup
    data_store.should_poll = False
    statsig.initialize().wait()

    gate = statsig.get_feature_gate(user, "test_public")

    assert data_store.init_called
    assert gate.details.reason == "Adapter(DataStore):Recognized"
    sleep(1)

    gate_after = statsig.get_feature_gate(user, "test_public")
    statsig.flush_events().wait()

    assert gate_after.value is True
    assert gate_after.details.lcut == known_lcut + 10
    assert data_store.get_bytes_called_count == 1
    assert data_store.set_bytes_called_count > 0
    assert data_store.content_set is not None
    assert json.loads(data_store.content_set) == updated_dcs_json_data
