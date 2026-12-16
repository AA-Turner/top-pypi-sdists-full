"""Tests for the trace-read HTTP impl (cmpnd._traces) + the deprecated cmpnd.traces shim."""

from __future__ import annotations

import warnings
from unittest import mock

import pytest

import cmpnd
from cmpnd import _account, _http, _traces, configuration


@pytest.fixture(autouse=True)
def _reset_config_and_env(monkeypatch):
    """Isolate each test from ambient config and CMPND_* environment."""
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    monkeypatch.delenv("CMPND_ENDPOINT", raising=False)
    saved = configuration.get_config()
    configuration._config = None
    try:
        yield
    finally:
        configuration._config = saved


@pytest.fixture
def fake_http(monkeypatch):
    """Replace the transport builder so calls hit a mock, not the network."""
    fake = mock.Mock()
    monkeypatch.setattr(_traces, "_client", lambda api_key, endpoint: fake)
    return fake


class TestCredentialResolution:
    def test_explicit_args_win(self):
        c = _traces._client("ct_explicit", "https://explicit.test")
        assert c._api_key == "ct_explicit"
        assert c._endpoint == "https://explicit.test"

    def test_falls_back_to_configure(self):
        configuration.configure(api_key="ct_configured", endpoint="https://configured.test")
        c = _traces._client(None, None)
        assert c._api_key == "ct_configured"
        assert c._endpoint == "https://configured.test"

    def test_falls_back_to_environment(self, monkeypatch):
        monkeypatch.setenv("CMPND_API_KEY", "ct_env")
        monkeypatch.setenv("CMPND_ENDPOINT", "https://env.test")
        c = _traces._client(None, None)
        assert c._api_key == "ct_env"
        assert c._endpoint == "https://env.test"

    def test_endpoint_defaults_when_unset(self):
        assert _traces._client("ct_test", None)._endpoint == _account.DEFAULT_ENDPOINT

    def test_missing_api_key_raises(self):
        with pytest.raises(_http.ApiError, match="API key required.*cmpnd login"):
            _traces._client(None, None)

    def test_configured_key_beats_environment(self, monkeypatch):
        monkeypatch.setenv("CMPND_API_KEY", "ct_env")
        configuration.configure(api_key="ct_configured")
        assert _traces._client(None, None)._api_key == "ct_configured"


class TestList:
    def test_minimal_list_sends_the_page_size_only(self, fake_http):
        fake_http.post.return_value = {"traces": [], "total": 0}
        cmpnd._traces.list()
        fake_http.post.assert_called_once_with("/api/v1/traces/search", json={"page_size": 50})

    def test_a_cursor_continues_after_the_page_before(self, fake_http):
        fake_http.post.return_value = {"traces": [], "next_cursor": None}
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            cmpnd._traces.list(limit=25, cursor="2026-08-01T00:00:00Z~00000000-0000-4000-8000-000000000001")
        fake_http.post.assert_called_once_with(
            "/api/v1/traces/search",
            json={"page_size": 25, "cursor": "2026-08-01T00:00:00Z~00000000-0000-4000-8000-000000000001"},
        )

    def test_a_cursor_beside_an_offset_is_refused(self, fake_http):
        with pytest.raises(ValueError, match="cursor or offset"):
            cmpnd._traces.list(limit=50, offset=50, cursor="c")
        fake_http.post.assert_not_called()

    def test_cli_vocabulary_filters_fold_into_the_wire_body(self, fake_http):
        # The argument names match the `cmpnd traces list` flags; each maps to the
        # searchPayload wire field the route reads.
        fake_http.post.return_value = {"traces": []}
        cmpnd._traces.list(
            status="error",
            query="timeout",
            model="openai/gpt-4o",
            program="rag",
            module="ReAct",
            deployment="d-1",
            tags=["prod", "canary"],
            labels={"run": "42"},
            since="2026-08-01T00:00:00Z",
            until="2026-08-31T23:59:59Z",
            limit=25,
        )
        fake_http.post.assert_called_once_with(
            "/api/v1/traces/search",
            json={
                "page_size": 25,
                "status": "error",
                "q": "timeout",
                "model": "openai/gpt-4o",
                "program_name": "rag",
                "deployment_id": "d-1",
                # module and tags are label filters on the class and the projects.
                "labels": {"run": "42", "dspy.module_class": "ReAct", "project": ["prod", "canary"]},
                "start_time_from": "2026-08-01T00:00:00Z",
                "start_time_to": "2026-08-31T23:59:59Z",
            },
        )

    @pytest.mark.parametrize(
        ("kwargs", "key"),
        [
            ({"module": "ReAct", "labels": {"dspy.module_class": "Predict"}}, "dspy.module_class"),
            ({"tags": ["prod"], "labels": {"project": "canary"}}, "project"),
        ],
    )
    def test_a_shorthand_and_a_label_of_the_same_key_are_refused(self, fake_http, kwargs, key):
        with pytest.raises(ValueError, match=f"'{key}' is filtered twice"):
            cmpnd._traces.list(**kwargs)
        fake_http.post.assert_not_called()

    @pytest.mark.parametrize("kwargs", [{"labels": {}}, {"tags": []}, {"module": ""}])
    def test_an_empty_label_filter_stays_off_the_wire(self, fake_http, kwargs):
        fake_http.post.return_value = {"traces": []}
        cmpnd._traces.list(**kwargs)
        assert "labels" not in fake_http.post.call_args.kwargs["json"]

    def test_labels_filter_by_value_or_any_of_values(self, fake_http):
        fake_http.post.return_value = {"traces": []}
        cmpnd._traces.list(labels={"env": ["prod", "staging"], "cmpnd.optimization.phase": "rollout"})
        assert fake_http.post.call_args.kwargs["json"]["labels"] == {
            "env": ["prod", "staging"],
            "cmpnd.optimization.phase": "rollout",
        }

    @pytest.mark.parametrize(
        ("labels", "message"),
        [
            ({"a=b": "x"}, "'='"),
            ({"env": 1}, "string or a list of strings"),
            ({"env": []}, "at least one value"),
            (["env"], "dict"),
            # The caps serve's search holds a filter to: the keys a trace holds,
            # the values a list holds and the bytes a value holds.
            ({f"k{i:03d}": "v" for i in range(129)}, "at most 128 keys"),
            ({"env": [f"v{i:03d}" for i in range(33)]}, "32 values"),
            ({"env": "v" * 257}, "256 bytes"),
            ({"env": ["ok", "v" * 257]}, "256 bytes"),
        ],
    )
    def test_a_malformed_label_filter_is_refused_before_sending(self, fake_http, labels, message):
        with pytest.raises(ValueError, match=message):
            cmpnd._traces.list(labels=labels)
        fake_http.post.assert_not_called()

    def test_bare_date_bounds_resolve_to_whole_day(self, fake_http):
        # since/until share the CLI's time sugar: a bare date is the whole UTC day.
        fake_http.post.return_value = {}
        cmpnd._traces.list(since="2026-07-15", until="2026-07-15")
        body = fake_http.post.call_args.kwargs["json"]
        assert body["start_time_from"] == "2026-07-15T00:00:00Z"
        assert body["start_time_to"] == "2026-07-15T23:59:59Z"

    def test_offset_is_deprecated_and_maps_to_page(self, fake_http):
        fake_http.post.return_value = {}
        with pytest.warns(DeprecationWarning, match="offset is deprecated.*cursor"):
            cmpnd._traces.list(limit=50, offset=100)
        body = fake_http.post.call_args.kwargs["json"]
        assert body["page"] == 3
        assert body["page_size"] == 50

    def test_all_history_widens_the_window(self, fake_http):
        fake_http.post.return_value = {}
        cmpnd._traces.list(all_history=True)
        assert fake_http.post.call_args.kwargs["json"]["max_window"] is True

    def test_offset_not_multiple_of_limit_raises(self):
        with pytest.warns(DeprecationWarning), pytest.raises(_http.ApiError, match="multiple of limit"):
            cmpnd._traces.list(limit=50, offset=10, api_key="ct_test")

    def test_non_positive_limit_raises(self):
        with pytest.raises(_http.ApiError, match="limit must be positive"):
            cmpnd._traces.list(limit=0, api_key="ct_test")


class TestShow:
    def test_show_gets_by_id(self, fake_http):
        fake_http.get.return_value = {"trace": {"trace_id": "t-1"}, "spans": []}
        result = cmpnd._traces.show("t-1")
        fake_http.get.assert_called_once_with("/api/v1/traces/t-1")
        assert result["trace"]["trace_id"] == "t-1"


class TestPublicSurface:
    def test_deprecated_traces_shim_stays_exported(self):
        # cmpnd.traces stays on bare cmpnd — deprecated, not deleted — with its
        # list/show verbs. It is the shim, not the private implementation.
        assert hasattr(cmpnd, "traces")
        assert callable(cmpnd.traces.list) and callable(cmpnd.traces.show)
        assert cmpnd.traces is not cmpnd._traces
        assert cmpnd.ApiError is _http.ApiError

    def test_no_deprecated_search_verb_ships(self):
        # `traces search` is a deprecated CLI alias; the library ships only `list`.
        assert not hasattr(cmpnd.traces, "search")

    def test_the_read_surface_is_the_client(self):
        # The implementation is the private cmpnd._traces; the blessed public
        # surface is cmpnd.Client.list_traces / get_trace, which call it directly.
        assert callable(cmpnd._traces.list)
        assert callable(cmpnd._traces.show)
        assert callable(cmpnd.Client.list_traces)
        assert callable(cmpnd.Client.get_trace)

    def test_cli_shares_the_transport(self):
        from cmpnd.cli import api_client

        assert api_client.CliError is _http.ApiError
        assert api_client.ApiClient is _http.ApiClient


class TestDeprecatedModuleShim:
    """cmpnd.traces still exists and works — deprecated, not deleted — and warns."""

    def test_list_warns_and_delegates(self, monkeypatch):
        monkeypatch.setattr(cmpnd._traces, "list", lambda **kw: {"traces": [], "delegated": True})
        with pytest.warns(DeprecationWarning, match="list_traces"):
            out = cmpnd.traces.list(status="error")
        assert out["delegated"]

    def test_show_warns_and_delegates(self, monkeypatch):
        monkeypatch.setattr(cmpnd._traces, "show", lambda tid, **kw: {"trace": tid})
        with pytest.warns(DeprecationWarning, match="get_trace"):
            out = cmpnd.traces.show("t-1")
        assert out == {"trace": "t-1"}
