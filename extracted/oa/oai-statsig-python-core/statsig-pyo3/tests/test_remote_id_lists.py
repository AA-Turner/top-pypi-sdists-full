"""Remote ID-list membership through the Python binding."""

import base64
import asyncio
import hashlib
import json
from contextlib import contextmanager
from threading import Event
from time import monotonic, sleep

import pytest
from pytest_httpserver import HTTPServer
from shared_id_lists_http_server import _specs as id_list_specs
from shared_id_lists_http_server import changeset
from statsig_python_core import (
    BulkEvaluationOptions,
    Statsig,
    StatsigOptions,
    StatsigUser,
    StatsigUserContext,
)
from werkzeug import Response


@contextmanager
def _membership_sdk(
    httpserver,
    *,
    names=("members",),
    specs=None,
    id_type="userID",
    lookup=lambda body: body["id"] == "local-member",
    reply_revision=None,
    file_id="initial",
    flag="remote_id_lists",
    broken_local=False,
    lazy=None,
    lazy_dc=None,
    selected=None,
):
    specs = id_list_specs(names) if specs is None else specs
    for condition in specs["condition_map"].values():
        condition["idType"] = id_type
    httpserver.expect_request("/v2/download_config_specs").respond_with_json(specs)
    data = changeset(["local-member"]).encode()
    row = {
        "url": httpserver.url_for("/file"),
        "size": len(data),
        "fileID": "initial",
        "creationTime": 1,
        "lookupMode": "remote",
    }
    if file_id is None:
        del row["fileID"]
    else:
        row["fileID"] = file_id
    manifest = {name: {"name": name, **row} for name in names}
    if broken_local:
        manifest["other"] = {
            **row,
            "name": "other",
            "fileID": "other",
            "lookupMode": "local",
            "url": httpserver.url_for("/other"),
        }
        httpserver.expect_request("/other").respond_with_data("", status=503)
    httpserver.expect_request("/v1/get_id_lists").respond_with_json(manifest)
    httpserver.expect_request("/file").respond_with_data(
        data,
        status=206,
        headers={"Content-Range": f"bytes 0-{len(data) - 1}/{len(data)}"},
    )
    httpserver.expect_request("/v1/log_event").respond_with_json({"success": True})

    # SFP and the SDK must agree on the file cursor to cache an answer.
    cursor = (
        b"statsig-id-list-v1"
        + row["creationTime"].to_bytes(8, "big")
        + row["size"].to_bytes(8, "big")
        + row.get("fileID", "").encode()
    )
    revision = (
        reply_revision or base64.b64encode(hashlib.sha256(cursor).digest()).decode()
    )
    calls = []

    def membership(request):
        body = request.get_json()
        calls.append(body)
        member = lookup(body)
        if isinstance(member, Response):
            return member
        answer = {"is_member": member, "revision": revision}
        return Response(json.dumps(answer), mimetype="application/json")

    httpserver.expect_request(
        "/v1/id_list_membership", method="POST"
    ).respond_with_handler(membership)
    sdk = Statsig(
        "secret-local-membership",
        StatsigOptions(
            specs_url=httpserver.url_for("/v2/download_config_specs"),
            id_lists_url=httpserver.url_for("/v1/get_id_lists"),
            log_event_url=httpserver.url_for("/v1/log_event"),
            experimental_flags={flag} if flag else None,
            lazy_load_id_lists=lazy,
            id_lists_to_load_on_init=selected,
            enable_lazy_load_dc_to_lazy_load=lazy_dc,
            state_read_primary_attempts=1,
            fallback_to_statsig_api=False,
            output_log_level="none",
        ),
    )
    try:
        assert sdk.initialize().wait(5)
        yield sdk, calls
    finally:
        assert sdk.shutdown().wait(10)


@pytest.mark.parametrize("flag", [None, "REMOTE_ID_LISTS", "remote_id_lists"])
def test_remote_list_uses_sfp_only_when_enabled(httpserver, flag):
    remote = flag == "remote_id_lists"
    with _membership_sdk(
        httpserver, flag=flag, broken_local=remote, lookup=lambda _: True
    ) as (sdk, calls):
        user = StatsigUser("remote-only")
        response = json.loads(sdk.get_client_initialize_response(user, hash="none"))
        assert response["feature_gates"]["membership"]["value"] == remote
        assert sdk.check_gate(user, "membership") == remote
        assert len(calls) == int(remote)  # The second check reuses the first answer.
        assert sum(r.path == "/file" for r, _ in httpserver.log) == int(not remote)
        assert any(r.path == "/other" for r, _ in httpserver.log) == remote


@pytest.mark.parametrize("lazy_dc", [None, False, True])
@pytest.mark.parametrize("reply_revision", [None, base64.b64encode(bytes(32)).decode()])
def test_first_async_config_read_awaits_remote_membership(httpserver, lazy_dc, reply_revision):
    with _membership_sdk(
        httpserver, lazy_dc=lazy_dc, reply_revision=reply_revision, lookup=lambda _: True
    ) as (sdk, calls):
        config = asyncio.run(sdk.get_dynamic_config_async(StatsigUser("async-member"), "membership"))
        assert config.value["member"] is True
        assert "PartialEvaluation" not in config.details.reason
        assert len(calls) == 1


def test_async_reads_reuse_original_users_membership_cache(httpserver):
    with _membership_sdk(httpserver, lookup=lambda _: True) as (sdk, calls):
        user = StatsigUser("initially-cold")
        first = asyncio.run(sdk.get_dynamic_config_async(user, "membership"))
        assert first.value["member"] is True
        assert len(calls) == 1
        second = asyncio.run(sdk.get_dynamic_config_async(user, "membership"))
        assert second.value["member"] is True
        assert len(calls) == 1


@pytest.mark.parametrize("route", ["async", "sync", "context"])
@pytest.mark.parametrize("revision_kind", ["matching", "mismatched", "missing_file_id"])
def test_remote_membership_answer_survives_lazy_delegate_hydration(httpserver, route, revision_kind):
    specs = id_list_specs(("members",))
    specs["dynamic_configs"]["membership"]["rules"][0]["configDelegate"] = "cold_delegate"
    body = b'{"member":true,"source":"delegate"}'
    sha = hashlib.sha256(body).hexdigest()
    path = f"/v1/dynamic_config_value/{sha}"
    specs["dynamic_configs"]["cold_delegate"] = {
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": True,
        "salt": "delegate", "idType": "userID", "version": 1, "rules": [],
        "loadMode": "lazy", "defaultValue": {"value": path},
        "remoteConfigMetadata": {"sha256": sha, "byteLength": len(body),
                                 "contentType": "application/json", "compression": "none"},
    }
    httpserver.expect_request(path).respond_with_data(body, content_type="application/json")
    replies = iter([True])
    with _membership_sdk(
        httpserver, specs=specs, lazy_dc=True,
        file_id=None if revision_kind == "missing_file_id" else "initial",
        reply_revision=base64.b64encode(bytes(32)).decode() if revision_kind == "mismatched" else None,
        lookup=lambda _: next(replies, Response("unavailable", status=503)),
    ) as (sdk, calls):
        user = StatsigUser("member")
        context = StatsigUserContext()

        def read():
            if route == "context":
                return sdk.get_dynamic_config_with_context(context, "membership", "member")
            if route == "sync":
                return sdk.get_dynamic_config(user, "membership")
            return asyncio.run(sdk.get_dynamic_config_async(user, "membership"))

        result = read()
        assert result.value == {"member": True, "source": "delegate"}
        assert "PartialEvaluation" not in result.details.reason
        assert len(calls) == 1
        # Unversioned/mismatched answers survive hydration only within this
        # getter. A later getter must make a fresh request and observe the 503.
        if revision_kind != "matching":
            later = read()
            assert later.value == {"member": False}
            assert "PartialEvaluation" in later.details.reason
            assert len(calls) == 2


def test_async_membership_budget_starts_after_lazy_blob_downloads(httpserver):
    specs = id_list_specs(("members",))
    config = specs["dynamic_configs"]["membership"]
    config["loadMode"] = "lazy"
    for owner, field in [(config, "defaultValue"), (config["rules"][0], "returnValue")]:
        body = json.dumps(owner[field], separators=(",", ":")).encode()
        sha = hashlib.sha256(body).hexdigest()
        path = f"/v1/dynamic_config_value/{sha}"
        owner[field] = {"value": path}
        owner["remoteConfigMetadata"] = {
            "sha256": sha, "byteLength": len(body),
            "contentType": "application/json", "compression": "none",
        }

        def slow_blob(_request, body=body):
            sleep(0.15)  # Longer than the membership wait budget.
            return Response(body, mimetype="application/json")

        httpserver.expect_request(path).respond_with_handler(slow_blob)
    with _membership_sdk(httpserver, specs=specs, lazy_dc=True, lookup=lambda _: True) as (sdk, calls):
        assert not any(r.path.startswith("/v1/dynamic_config_value/") for r, _ in httpserver.log)
        result = asyncio.run(sdk.get_dynamic_config_async(StatsigUser("lazy-member"), "membership"))
        assert result.value["member"] is True
        assert "PartialEvaluation" not in result.details.reason
        assert len(calls) == 1


def test_async_membership_retains_the_bounded_wait():
    release = Event()

    def slow_lookup(_request):
        release.wait(5)
        return True

    with HTTPServer() as httpserver, _membership_sdk(httpserver, lookup=slow_lookup) as (sdk, calls):
        async def read():
            return await asyncio.wait_for(sdk.get_dynamic_config_async(StatsigUser("slow"), "membership"), 1)

        try:
            result = asyncio.run(read())
        finally:
            release.set()
        assert result.value["member"] is False
        assert "PartialEvaluation" in result.details.reason
        assert len(calls) == 1


def test_remote_serves_but_does_not_cache_a_different_revision(httpserver):
    user = StatsigUser("remote-only")

    def lookup(_request):
        # This handler must acquire the GIL while the SDK waits for SFP.
        with pytest.raises(RuntimeError, match="borrow"):
            user.user_id = "replacement"
        return True

    with _membership_sdk(
        httpserver,
        lookup=lookup,
        reply_revision=base64.b64encode(bytes(32)).decode(),
    ) as (sdk, calls):
        assert sdk.get_dynamic_config(user, "membership").value["member"]
        assert sdk.check_gate(user, "membership")
        assert len(calls) == 2


def test_missing_list_recovery_reuses_and_resolves_remote_answers(httpserver):
    # eligible AND (not blocked OR included). The blocked list has no manifest entry.
    names = ("eligible", "included")
    specs = id_list_specs((*names, "blocked"))
    gates, conditions = specs["feature_gates"], specs["condition_map"]
    conditions["member-2"]["operator"] = "not_in_segment_list"
    conditions["allowed"] = {"type": "pass_gate", "targetValue": "segment:allowed"}
    gates["eligible"]["rules"][0]["conditions"].append("allowed")
    gates["segment:allowed"] = {
        **gates["blocked"],
        "entity": "segment",
        "rules": gates["blocked"]["rules"] + gates["included"]["rules"],
    }
    with _membership_sdk(
        httpserver,
        names=names,
        specs=specs,
        reply_revision=base64.b64encode(bytes(32)).decode(),
    ) as (sdk, calls):
        assert sdk.check_gate(StatsigUser("local-member"), "eligible")
        assert [request["list_id"] for request in calls] == list(names)


def test_direct_and_typed_evaluations_share_the_users_first_lookup(httpserver):
    with _membership_sdk(httpserver, id_type="stableID", lazy=True) as (sdk, calls):
        user = StatsigUser("account", custom_ids={"stableid": "local-member"})
        for _ in range(2):
            assert sdk.check_gate(user, "membership")
        assert sdk.get_dynamic_config(user, "membership").value["member"]
        assert len(calls) == 1

        user.custom_ids = {"stableid": "second"}
        assert not sdk.check_gate(user, "membership")
        assert calls == [
            {"list_id": "members", "id_type": "stableID", "id": "local-member"},
            {"list_id": "members", "id_type": "stableID", "id": "second"},
        ]

        # A typed context can clone a fresh user before its first direct check.
        other = StatsigUser("another-account", custom_ids={"stableid": "local-member"})
        context = sdk._INTERNAL_typed_config_context(other, "membership")
        assert sdk.check_gate(other, "membership")
        assert context.get_evaluation()["value"]["member"]
        assert len(calls) == 3


def test_bulk_call_has_one_wait_budget_across_cold_gates():
    gates = [f"bulk_{i}" for i in range(10)]
    release = Event()

    def slow_lookup(_request):
        release.wait(5)
        return False

    # Late replies from this timeout test must stay on its own server.
    with (
        HTTPServer() as httpserver,
        _membership_sdk(
            httpserver,
            names=gates,
            lookup=slow_lookup,
        ) as (sdk, calls),
    ):
        options = BulkEvaluationOptions(
            feature_gate_filter=gates,
            dynamic_config_filter=[],
            experiment_filter=[],
            layer_filter=[],
        )
        try:
            start = monotonic()
            result = sdk.bulk_evaluate(StatsigUser("local-member"), options)
            elapsed = monotonic() - start
        finally:
            release.set()
        assert calls
        assert set(result["feature_gates"]) == set(gates)
        assert all(not gate["value"] for gate in result["feature_gates"].values())
        # One 100 ms budget with scheduling headroom. Ten waits would take 1 s.
        assert elapsed < 0.65


def test_unsupported_empty_id_is_unavailable_without_sending_it(httpserver):
    with _membership_sdk(httpserver) as (sdk, calls):
        result = sdk.get_feature_gate(StatsigUser(""), "membership")
        assert not result.value
        assert result.details.reason.endswith(":PartialEvaluation:IdListUnavailable")
        assert not calls


@pytest.mark.parametrize("remote", [False, True])
@pytest.mark.parametrize("cold_default,blob_delay", [(False, 0), (True, 0), (True, 0.15)])
def test_list_timeout_survives_default_hydration(remote, cold_default, blob_delay):
    # A mapping lookup precedes the cold default. Late replies warm only the next getter.
    with HTTPServer(threaded=True) as server:
        specs = id_list_specs(("members",))
        original = specs["dynamic_configs"]["membership"]
        original["rules"] = []
        specs["dynamic_configs"]["mapped"] = {**original, "defaultValue": {"member": True}}
        specs["overrides"] = {"membership": [{
            "new_config_name": "mapped", "rules": [{"rule_name": "mapping"}],
        }]}
        specs["override_rules"] = {"mapping": {
            "name": "mapping", "id": "mapping", "idType": "userID",
            "passPercentage": 100, "conditions": ["member-0"], "returnValue": {},
        }}
        if cold_default:
            body = b'{"member":false}'
            sha = hashlib.sha256(body).hexdigest()
            path = f"/v1/dynamic_config_value/{sha}"
            original.update({"loadMode": "lazy", "defaultValue": {"value": path},
                             "remoteConfigMetadata": {"sha256": sha, "byteLength": len(body),
                                                      "contentType": "application/json", "compression": "none"}})

            def blob(_request):
                sleep(blob_delay)  # Cover replies arriving during and after blob hydration.
                return Response(body, mimetype="application/json")

            server.expect_request(path).respond_with_handler(blob)
        completed = Event()
        calls = []
        data = changeset(["local-member"]).encode()
        row = {"name": "members", "fileID": "initial", "creationTime": 1,
               "size": len(data), "url": server.url_for("/file"),
               "lookupMode": "remote" if remote else "local"}
        cursor = b"statsig-id-list-v1" + (1).to_bytes(8, "big") + len(data).to_bytes(8, "big") + b"initial"
        revision = base64.b64encode(hashlib.sha256(cursor).digest()).decode()

        def list_reply(request):
            calls.append(request.path)
            # Exceed the 100 ms remote or 120 ms local wait budget.
            sleep(0.16 if remote else 0.20)
            completed.set()
            if remote:
                return Response(json.dumps({"is_member": True, "revision": revision}), mimetype="application/json")
            return Response(data, status=206, headers={"Content-Range": f"bytes 0-{len(data)-1}/{len(data)}"})

        server.expect_request("/v2/download_config_specs").respond_with_json(specs)
        server.expect_request("/v1/get_id_lists").respond_with_json({"members": row})
        server.expect_request("/v1/id_list_membership" if remote else "/file").respond_with_handler(list_reply)
        server.expect_request("/v1/log_event").respond_with_json({"success": True})
        sdk = Statsig("secret-list-timeout-hydration", StatsigOptions(
            specs_url=server.url_for("/v2/download_config_specs"),
            id_lists_url=server.url_for("/v1/get_id_lists"),
            log_event_url=server.url_for("/v1/log_event"),
            experimental_flags={"remote_id_lists"} if remote else set(),
            lazy_load_id_lists=True, enable_lazy_load_dc_to_lazy_load=True,
            disable_disk_access=True, disable_remote_telemetry=True,
            disable_country_lookup=True, output_log_level="none",
        ))
        try:
            assert sdk.initialize().wait(5)
            user = StatsigUser("local-member")
            first = asyncio.run(sdk.get_dynamic_config_async(user, "membership"))
            assert first.value == {"member": False}
            assert "PartialEvaluation" in first.details.reason
            assert completed.wait(3)
            sleep(0.05)  # Allow publication of the response already sent by the server.
            second = asyncio.run(sdk.get_dynamic_config_async(user, "membership"))
            assert second.value == {"member": True}
            assert "PartialEvaluation" not in second.details.reason
            assert len(calls) == 1
        finally:
            assert sdk.shutdown().wait(10)


def test_eager_selection_does_not_download_remote_list(httpserver):
    with _membership_sdk(httpserver, lazy=True, selected=["members"], lookup=lambda _: True) as (sdk, calls):
        assert not any(r.path == "/file" for r, _ in httpserver.log)
        assert sdk.check_gate(StatsigUser("remote-only"), "membership")
        assert len(calls) == 1
        assert not any(r.path == "/file" for r, _ in httpserver.log)
