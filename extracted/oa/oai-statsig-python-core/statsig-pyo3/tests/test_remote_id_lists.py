"""Remote ID-list membership through the Python binding."""

import base64
import hashlib
import json
from contextlib import contextmanager
from threading import Event
from time import monotonic

import pytest
from pytest_httpserver import HTTPServer
from shared_id_lists_http_server import _specs as id_list_specs
from shared_id_lists_http_server import changeset
from statsig_python_core import (
    BulkEvaluationOptions,
    Statsig,
    StatsigOptions,
    StatsigUser,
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
    flag="remote_id_lists",
    broken_local=False,
    lazy=None,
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
        + row["fileID"].encode()
    )
    revision = (
        reply_revision or base64.b64encode(hashlib.sha256(cursor).digest()).decode()
    )
    calls = []

    def membership(request):
        body = request.get_json()
        calls.append(body)
        answer = {"is_member": lookup(body), "revision": revision}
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
            enable_id_lists=True,
            experimental_flags={flag} if flag else None,
            lazy_load_id_lists=lazy,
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
