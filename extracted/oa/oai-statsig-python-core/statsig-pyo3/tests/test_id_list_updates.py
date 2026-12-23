"""ID-list file updates through the actual Python binding and Rust evaluator.

Only HTTP responses are local fixtures. The SDK's polling, range downloads,
membership storage, publication and evaluation all run normally.
"""

import base64
import hashlib
import json
from threading import Lock
from time import monotonic, sleep

import pytest
from statsig_python_core import (
    DynamicConfigEvaluationOptions,
    EvaluationCache,
    FeatureGateEvaluationOptions,
    Statsig,
    StatsigOptions,
    StatsigUser,
    StatsigUserContext,
)
from werkzeug import Response


def _member_key(user_id):
    return base64.b64encode(hashlib.sha256(user_id.encode()).digest()).decode()[:8]


def _specs():
    rule = {
        "name": "member",
        "id": "member",
        "salt": "member",
        "conditions": ["member"],
        "passPercentage": 100,
        "returnValue": True,
        "idType": "userID",
    }
    gate = {
        "type": "feature_gate",
        "entity": "feature_gate",
        "salt": "member",
        "enabled": True,
        "defaultValue": False,
        "idType": "userID",
        "version": 1,
        "rules": [rule],
    }
    config = {
        **gate,
        "type": "dynamic_config",
        "entity": "dynamic_config",
        "defaultValue": {"member": False},
        "rules": [{**rule, "returnValue": {"member": True}}],
    }
    return {
        "time": 1_800_000_100_001,
        "has_updates": True,
        "feature_gates": {"membership": gate},
        "dynamic_configs": {"membership": config},
        "layer_configs": {},
        "experiment_to_layer": {},
        "condition_map": {
            "member": {
                "type": "unit_id",
                "operator": "in_segment_list",
                "targetValue": "members",
                "idType": "userID",
            }
        },
    }


@pytest.mark.parametrize(
    "use_evaluation_cache", [False, True], ids=["uncached", "cached"]
)
@pytest.mark.parametrize("elias_fano", [None, False], ids=["default", "hash"])
@pytest.mark.parametrize("lazy", [False, True], ids=["eager", "lazy"])
def test_membership_append_remove_and_new_file_reset(
    httpserver, use_evaluation_cache, elias_fano, lazy
):
    specs = _specs()
    # Real targeting hashes are eight ASCII bytes. Include fallback parser keys
    # in the same file; direct non-eight-byte membership is covered in Rust.
    initial = (
        f"+{_member_key('alice')}\n+{_member_key('steady')}\n"
        "+short\n+longer-than-eight\n+🙂\n"
    ).encode()
    files = {"first": initial}
    current = {"file_id": "first", "creation_time": 1}
    downloads = []
    lock = Lock()

    httpserver.expect_request("/v2/download_config_specs").respond_with_json(specs)
    httpserver.expect_request("/v1/log_event").respond_with_json({"success": True})

    def manifest(_request):
        with lock:
            file_id = current["file_id"]
            body = {
                "members": {
                    "name": "members",
                    "url": httpserver.url_for(f"/members/{file_id}"),
                    "size": len(files[file_id]),
                    "creationTime": current["creation_time"],
                    "fileID": file_id,
                }
            }
        return Response(json.dumps(body), mimetype="application/json")

    def download(request):
        file_id = request.path.rsplit("/", 1)[1]
        range_header = request.headers["Range"]
        assert range_header.startswith("bytes=") and range_header.endswith("-")
        start = int(range_header[len("bytes=") : -1])
        media_type = "application/vnd.statsig.id-list-ef;version=1"
        offers_snapshot = request.headers.get("Accept") == media_type
        assert offers_snapshot == (elias_fano is None and start == 0)
        size = int(request.headers["statsig-id-list-file-size"])
        with lock:
            data = files[file_id][start:size]
            downloads.append((file_id, start, size))
        assert data
        return Response(
            data,
            status=206,
            mimetype="text/plain",
            headers={"Content-Range": f"bytes {start}-{start + len(data) - 1}/{size}"},
        )

    httpserver.expect_request("/v1/get_id_lists").respond_with_handler(manifest)
    for file_id in ("first", "replacement"):
        httpserver.expect_request(f"/members/{file_id}").respond_with_handler(download)

    sdk = Statsig(
        "secret-local-id-list-test",
        StatsigOptions(
            specs_url=httpserver.url_for("/v2/download_config_specs"),
            id_lists_url=httpserver.url_for("/v1/get_id_lists"),
            log_event_url=httpserver.url_for("/v1/log_event"),
            specs_sync_interval_ms=60_000,
            id_lists_sync_interval_ms=1000,
            lazy_load_id_lists=lazy,
            download_id_list_file_api=httpserver.url_for("/"),
            enable_id_list_elias_fano=elias_fano,
            fallback_to_statsig_api=False,
            output_log_level="none",
            evaluation_cache=EvaluationCache() if use_evaluation_cache else None,
        ),
    )
    context = StatsigUserContext(custom={"fixture": "id-list-updates"})
    gate_options = FeatureGateEvaluationOptions(disable_exposure_logging=True)
    config_options = DynamicConfigEvaluationOptions(disable_exposure_logging=True)

    def membership(user_id):
        user = StatsigUser(user_id)
        return (
            sdk.get_feature_gate(user, "membership", gate_options).value,
            sdk.get_feature_gate_with_context(
                context, "membership", user_id=user_id, options=gate_options
            ).value,
            sdk.get_dynamic_config(user, "membership", config_options).value.get(
                "member", False
            ),
        )

    def wait_for(expected):
        deadline = monotonic() + 10
        while True:
            actual = {user_id: membership(user_id) for user_id in expected}
            if all(actual[user_id] == (value,) * 3 for user_id, value in expected.items()):
                return
            assert monotonic() < deadline, actual
            sleep(0.02)

    try:
        assert sdk.initialize().wait(10) and sdk.is_initialized()
        wait_for({"alice": True, "bob": False, "steady": True})
        old_member = sdk.get_dynamic_config(
            StatsigUser("alice"), "membership", config_options
        )
        old_nonmember = sdk.get_feature_gate(
            StatsigUser("bob"), "membership", gate_options
        )

        first_delta = f"+{_member_key('bob')}\n-{_member_key('alice')}\n".encode()
        with lock:
            files["first"] += first_delta
        wait_for({"alice": False, "bob": True, "steady": True})
        with lock:
            assert ("first", len(initial), len(initial) + len(first_delta)) in downloads

        second_delta = f"-{_member_key('bob')}\n+{_member_key('alice')}\n".encode()
        with lock:
            previous_size = len(files["first"])
            files["first"] += second_delta
        wait_for({"alice": True, "bob": False, "steady": True})
        with lock:
            assert ("first", previous_size, previous_size + len(second_delta)) in downloads

        # A new file identity must replace membership, even when its content is
        # shorter. This does not exercise same-file creation-time replay.
        replacement = f"+{_member_key('bob')}\n".encode()
        with lock:
            files["replacement"] = replacement
            current.update(file_id="replacement", creation_time=2)
        wait_for({"alice": False, "bob": True, "steady": False})
        with lock:
            assert ("replacement", 0, len(replacement)) in downloads

        # Public evaluation results are retained snapshots. User contexts own
        # targeting metadata, not old SDK snapshots, and saw every update above.
        assert old_member.value == {"member": True}
        assert old_nonmember.value is False
        assert old_member.details.lcut == specs["time"]
        assert (
            sdk.get_feature_gate(StatsigUser("bob"), "membership").details.lcut
            == specs["time"]
        )
    finally:
        assert sdk.shutdown().wait(10)


@pytest.mark.parametrize("lazy", [None, False, True], ids=["unset", "eager", "lazy"])
@pytest.mark.parametrize("shared", [False, True], ids=["private", "shared-directory"])
@pytest.mark.parametrize("selected", [[], ["members"], ["unused"]])
def test_lazy_loading_downloads_only_evaluated_lists(httpserver, lazy, shared, tmp_path, selected):
    """Exercise the option through initialization and the synchronous Python getter."""
    body = f"+{_member_key('alice')}\n".encode()
    downloads = []
    lock = Lock()
    httpserver.expect_request("/v2/download_config_specs").respond_with_json(_specs())
    httpserver.expect_request("/v1/log_event").respond_with_json({"success": True})
    httpserver.expect_request("/v1/get_id_lists").respond_with_json(
        {
            name: {
                "name": name,
                "url": httpserver.url_for(f"/lists/{name}"),
                "size": len(body),
                "creationTime": 1,
                "fileID": name,
            }
            for name in ("members", "unused")
        }
    )

    def download(request):
        with lock:
            downloads.append(request.path)
        return Response(
            body,
            status=206,
            headers={"Content-Range": f"bytes 0-{len(body) - 1}/{len(body)}"},
        )

    for name in ("members", "unused"):
        httpserver.expect_request(f"/lists/{name}").respond_with_handler(download)

    sdk = Statsig(
        "secret-local-lazy-test",
        StatsigOptions(
            specs_url=httpserver.url_for("/v2/download_config_specs"),
            id_lists_url=httpserver.url_for("/v1/get_id_lists"),
            log_event_url=httpserver.url_for("/v1/log_event"),
            specs_sync_interval_ms=60_000,
            id_lists_sync_interval_ms=60_000,
            shared_id_lists_dir=str(tmp_path / "id-lists") if shared else None,
            id_lists_to_load_on_init=selected,
            fallback_to_statsig_api=False,
            output_log_level="none",
            **({"lazy_load_id_lists": lazy} if lazy is not None else {}),
        ),
    )
    try:
        assert sdk.initialize().wait(10) and sdk.is_initialized()
        with lock:
            assert sorted(downloads) == (
                sorted(f"/lists/{name}" for name in selected) if lazy else ["/lists/members", "/lists/unused"]
            )

        if shared and lazy and not selected:
            assert not (tmp_path / "id-lists").exists()

        # Only call the public synchronous getter: it must initiate the load itself.
        # A cold call may hit its 120 ms budget on a busy test host. The background
        # load must still finish, and subsequent evaluations must reuse that body.
        deadline = monotonic() + 5
        user = StatsigUser("alice")
        while not sdk.get_dynamic_config(user, "membership").value.get("member", False):
            assert monotonic() < deadline
            sleep(0.01)
        for _ in range(5):
            assert sdk.get_dynamic_config(user, "membership").value["member"] is True
        with lock:
            assert downloads.count("/lists/members") == 1
            assert downloads.count("/lists/unused") == (1 if not lazy or "unused" in selected else 0)
        assert (tmp_path / "id-lists").exists() is shared
    finally:
        assert sdk.shutdown().wait(10)


@pytest.mark.parametrize("in_manifest", [False, True], ids=["absent-name", "missing-body"])
def test_unavailable_selected_list_keeps_existing_initialization_and_fallback(httpserver, in_manifest):
    httpserver.expect_request("/v2/download_config_specs").respond_with_json(_specs())
    entry = {
        "name": "members",
        "url": httpserver.url_for("/lists/members"),
        "size": 10,
        "creationTime": 1,
        "fileID": "members",
    }
    httpserver.expect_request("/v1/get_id_lists").respond_with_json(
        {"members": entry} if in_manifest else {}
    )
    available = False
    body = f"+{_member_key('alice')}\n".encode()

    def download(_request):
        return Response(body if available else "not found", status=200 if available else 404)

    httpserver.expect_request("/lists/members").respond_with_handler(download)
    sdk = Statsig(
        "secret-local-selected-list-test",
        StatsigOptions(
            specs_url=httpserver.url_for("/v2/download_config_specs"),
            id_lists_url=httpserver.url_for("/v1/get_id_lists"),
            lazy_load_id_lists=True,
            id_lists_to_load_on_init=["members"],
            fallback_to_statsig_api=False,
            disable_all_logging=True,
            disable_country_lookup=True,
            output_log_level="none",
        ),
    )
    try:
        assert sdk.initialize().wait(10)
        details = sdk.get_initialize_details()
        assert details.init_success and details.is_config_spec_ready
        # An absent selection isn't an init error; an attempted 404 isn't list-ready.
        assert details.is_id_list_ready is not in_manifest
        config = sdk.get_dynamic_config(StatsigUser("alice"), "membership")
        assert config.value == {"member": False}
        expected_reasons = ["PartialEvaluation:IdListLoadFailure"]
        if in_manifest:
            expected_reasons.append("PartialEvaluation:IdListLoadTimeout")
        assert any(reason in config.details.reason for reason in expected_reasons)
        if in_manifest:
            # A failed preload must not require a manifest poll before getters can retry.
            available = True
            deadline = monotonic() + 2
            while not sdk.get_dynamic_config(StatsigUser("alice"), "membership").value["member"]:
                assert monotonic() < deadline
                sleep(0.01)
    finally:
        assert sdk.shutdown().wait(10)
