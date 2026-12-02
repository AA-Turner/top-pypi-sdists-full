"""Tests for the interactive `cmpnd` shell entry point."""

from __future__ import annotations

from unittest import mock

import pytest

from cmpnd.cli import shell
from cmpnd.cli.commands import top
from cmpnd.cli.shell import Deployment, Entity, Registry, Trace
from tests._deployment_signature_helpers import available_signature, known_metadata


@pytest.fixture(autouse=True)
def _reset_shell_mode():
    """`launch()` flips top._SHELL_MODE; isolate it from CLI-form tests."""
    original = top._SHELL_MODE
    yield
    top._SHELL_MODE = original


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
    return tmp_path


# --------------------------------------------------------------------------
# Tips marker
# --------------------------------------------------------------------------


class TestTipsMarker:
    def test_default_undismissed(self, config_dir):
        assert not shell._tips_dismissed()

    def test_dismiss_then_restore(self, config_dir):
        shell._dismiss_tips()
        assert shell._tips_dismissed()
        shell._restore_tips()
        assert not shell._tips_dismissed()

    def test_dismiss_is_idempotent(self, config_dir):
        shell._dismiss_tips()
        shell._dismiss_tips()
        assert shell._tips_dismissed()


# --------------------------------------------------------------------------
# Launch + banner branching
# --------------------------------------------------------------------------


class TestLaunch:
    def test_logged_out_uses_loggedout_banner(self, config_dir, monkeypatch):
        monkeypatch.delenv("CMPND_API_KEY", raising=False)
        with mock.patch.object(shell, "_launch_repl") as repl:
            shell.launch()
        ns, banner = repl.call_args.args
        assert "not signed in" in banner
        # Logged-out shell deliberately keeps the namespace empty so the
        # builtin `help()` (Python's interactive doc explorer) stays
        # available. See `launch()` for the rationale.
        assert ns == {}

    def test_logged_in_full_namespace_with_tips_banner(self, config_dir, monkeypatch):
        monkeypatch.setenv("CMPND_API_KEY", "k")
        monkeypatch.setenv("CMPND_ENDPOINT", "https://example.test")
        with mock.patch.object(shell, "_launch_repl") as repl:
            shell.launch()
        ns, banner = repl.call_args.args
        # Entity registries + free functions
        for name in ("deps", "ps", "deploy", "whoami", "client"):
            assert name in ns, f"missing {name} in shell namespace"
        assert isinstance(ns["deps"], Registry)
        assert "https://example.test" in banner
        assert "Tab-completable" in banner

    def test_dismissed_tips_uses_short_banner(self, config_dir, monkeypatch):
        monkeypatch.setenv("CMPND_API_KEY", "k")
        shell._dismiss_tips()
        with mock.patch.object(shell, "_launch_repl") as repl:
            shell.launch()
        _ns, banner = repl.call_args.args
        assert "Tab-completable" not in banner
        assert "tips()" in banner

    def test_explicit_args_override_env(self, config_dir, monkeypatch):
        monkeypatch.setenv("CMPND_API_KEY", "env-key")
        monkeypatch.setenv("CMPND_ENDPOINT", "https://from-env.test")
        with mock.patch.object(shell, "_launch_repl") as repl:
            shell.launch(api_key="arg-key", endpoint="https://from-arg.test")
        ns, banner = repl.call_args.args
        assert "https://from-arg.test" in banner
        assert ns["client"]._api_key == "arg-key"


# --------------------------------------------------------------------------
# Registry (reusable primitive)
# --------------------------------------------------------------------------


class _Toy(Entity):
    _id_field = "id"
    _label_field = "name"


def _toy_key(rec):
    return rec["slug"]


class TestRegistry:
    def _build(self, records):
        client = shell.api_client.ApiClient("k", "https://example.test")
        return Registry(client, fetch=lambda _c: records, key=_toy_key, wrap=_Toy)

    def test_dir_includes_keys_and_helpers(self):
        r = self._build([{"id": "1", "slug": "alpha", "name": "A"}])
        d = dir(r)
        assert "alpha" in d
        for helper in ("refresh", "all", "ids"):
            assert helper in d

    def test_attribute_access_returns_entity(self):
        r = self._build([{"id": "1", "slug": "alpha", "name": "A"}])
        assert isinstance(r.alpha, _Toy)
        assert r.alpha.id == "1"
        assert r.alpha.label == "A"

    def test_unknown_attribute_raises_attribute_error(self):
        r = self._build([{"id": "1", "slug": "alpha", "name": "A"}])
        with pytest.raises(AttributeError):
            r.nope

    def test_underscore_attr_does_not_trigger_fetch(self):
        calls = []
        client = shell.api_client.ApiClient("k", "https://example.test")

        def fetch(_c):
            calls.append(1)
            return []

        r = Registry(client, fetch=fetch, key=_toy_key, wrap=_Toy)
        with pytest.raises(AttributeError):
            r._secret_thing
        assert calls == []  # never hit the API

    def test_caches_until_refresh(self):
        calls = []
        client = shell.api_client.ApiClient("k", "https://example.test")

        def fetch(_c):
            calls.append(1)
            return [{"id": "1", "slug": "alpha", "name": "A"}]

        r = Registry(client, fetch=fetch, key=_toy_key, wrap=_Toy)
        r.alpha
        r.alpha
        assert len(calls) == 1
        r.refresh()
        r.alpha
        assert len(calls) == 2

    def test_iteration_and_len_and_indexing(self):
        records = [
            {"id": "1", "slug": "alpha", "name": "A"},
            {"id": "2", "slug": "beta", "name": "B"},
        ]
        r = self._build(records)
        assert len(r) == 2
        assert [e.id for e in r] == ["1", "2"]
        assert r[0].id == "1"
        assert r["beta"].id == "2"

    def test_collision_suffix(self):
        # Two records that produce the same key should be addressable
        # as `<key>` and `<key>_2` deterministically.
        records = [
            {"id": "1", "slug": "alpha", "name": "first"},
            {"id": "2", "slug": "alpha", "name": "second"},
        ]
        r = self._build(records)
        assert r.alpha.id == "1"
        assert r.alpha_2.id == "2"


# --------------------------------------------------------------------------
# Deployment entity wiring
# --------------------------------------------------------------------------


def _dep_record(**overrides):
    rec = {
        "deployment_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        "program_name": "qa_bot",
        "status": "ready",
        "litellm_model": "openai/gpt-4o",
    }
    rec.update(overrides)
    return rec


class TestDeploymentRegistry:
    def _registry(self, records):
        client = shell.api_client.ApiClient("k", "https://example.test")
        with mock.patch.object(shell.api_client.ApiClient, "get", return_value={"deployments": records}):
            r = Registry(
                client,
                fetch=shell._deployment_fetch,
                key=shell._deployment_key,
                wrap=Deployment,
            )
            r._load()  # force fetch under the mock
        return r, client

    def test_attribute_name_is_safe_identifier_with_d_prefix(self):
        r, _ = self._registry([_dep_record(deployment_id="a1b2c3d4-aaaa-aaaa-aaaa-aaaaaaaaaaaa")])
        # d_ prefix + first 8 hex chars of the dash-stripped UUID
        assert "d_a1b2c3d4" in dir(r)
        d = r.d_a1b2c3d4
        assert isinstance(d, Deployment)
        assert d.label == "qa_bot"
        assert d.status_str == "ready"

    def test_a_prefixed_deployment_id_is_its_own_attribute_name(self):
        # A `d_` id is a Python identifier already, so the shell names the deployment by
        # its id whole, with no second `d_` and no cut that could name another deployment.
        r, _ = self._registry([_dep_record(deployment_id="d_4DXD794zNvJTab")])
        assert "d_4DXD794zNvJTab" in dir(r)
        assert "d_d_4DXD7" not in " ".join(dir(r))
        assert r.d_4DXD794zNvJTab.id == "d_4DXD794zNvJTab"

    def test_status_routes_to_handler(self):
        r, client = self._registry([_dep_record()])
        d = r.all()[0]
        with mock.patch("cmpnd.cli.commands.top.cmd_status") as cmd:
            d.status(follow=True, timeout=42)
        args = cmd.call_args.args
        assert args[0] is client
        assert args[1].id == d.id
        assert args[1].follow is True
        assert args[1].timeout == 42
        assert args[1].json is False

    def test_run_serializes_dict_body(self):
        r, _ = self._registry([_dep_record()])
        d = r.all()[0]
        with mock.patch("cmpnd.cli.commands.top.cmd_run") as cmd:
            d.run({"question": "hi"})
        assert cmd.call_args.args[1].body == '{"question": "hi"}'

    def test_run_passes_string_body_through(self):
        r, _ = self._registry([_dep_record()])
        d = r.all()[0]
        with mock.patch("cmpnd.cli.commands.top.cmd_run") as cmd:
            d.run('{"x":1}')
        assert cmd.call_args.args[1].body == '{"x":1}'

    def test_run_accepts_kwargs(self):
        r, _ = self._registry([_dep_record()])
        d = r.all()[0]
        with mock.patch("cmpnd.cli.commands.top.cmd_run") as cmd:
            d.run(question="what is 2+2?")
        assert cmd.call_args.args[1].body == '{"question": "what is 2+2?"}'

    def test_run_rejects_mixing_body_and_kwargs(self):
        r, _ = self._registry([_dep_record()])
        d = r.all()[0]
        with pytest.raises(TypeError, match="not both"):
            d.run({"x": 1}, y=2)

    def test_inspect_returns_fresh_record(self):
        r, client = self._registry([_dep_record()])
        d = r.all()[0]
        fresh = _dep_record(status="failed")
        with mock.patch.object(shell.api_client.ApiClient, "get", return_value=fresh) as get:
            out = d.inspect()
        get.assert_called_with(f"/api/v1/deployments/{d.id}")
        assert out["status"] == "failed"

    def test_inspect_source_preserves_exact_bytes(self):
        r, client = self._registry([_dep_record()])
        d = r.all()[0]
        source = b"\xffprogram = build_program()\r\n"
        with (
            mock.patch.object(client, "get", return_value={"program": "program.py"}),
            mock.patch.object(client, "get_bytes", return_value=source) as get_bytes,
        ):
            out = d.inspect(source=True)

        get_bytes.assert_called_once_with(
            f"/api/v1/deployments/{d.id}/source",
            params={"path": "program.py"},
        )
        assert out == source

    def test_logs_routes_to_handler(self):
        r, _ = self._registry([_dep_record()])
        d = r.all()[0]
        with mock.patch("cmpnd.cli.commands.top.cmd_logs") as cmd:
            d.logs()
        assert cmd.call_args.args[1].id == d.id

    def test_deps_repr_renders_ps_table_when_loaded(self, monkeypatch):
        # No color in output keeps the assertion robust across TTY states.
        monkeypatch.setenv("NO_COLOR", "1")
        # _USE_COLOR was captured at module import; rebind to honor NO_COLOR.
        monkeypatch.setattr(top, "_USE_COLOR", False)
        monkeypatch.setattr(shell, "_USE_COLOR", False)
        r, _ = self._registry(
            [
                _dep_record(deployment_id="a1b2c3d4-aaaa-aaaa-aaaa-aaaaaaaaaaaa", program_name="qa_bot"),
                _dep_record(deployment_id="99999999-bbbb-bbbb-bbbb-bbbbbbbbbbbb", program_name="sentiment"),
            ]
        )
        out = repr(r)
        # Header
        assert "DEPLOYMENT" in out and "PROGRAM" in out and "STATUS" in out
        # Rows
        assert "qa_bot" in out
        assert "sentiment" in out
        # Short-id form, not the raw UUID
        assert "a1b2c3d4aaaa" in out

    def test_deps_repr_uses_attribute_form_in_shell_mode(self, monkeypatch):
        """Table column matches the attribute the user tab-completes."""
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setattr(top, "_USE_COLOR", False)
        monkeypatch.setattr(shell, "_USE_COLOR", False)
        top._SHELL_MODE = True
        r, _ = self._registry(
            [
                _dep_record(deployment_id="a1b2c3d4-aaaa-aaaa-aaaa-aaaaaaaaaaaa", program_name="qa_bot"),
            ]
        )
        out = repr(r)
        assert "d_a1b2c3d4" in out
        # CLI-form short id must NOT appear (otherwise mismatch is back).
        assert "a1b2c3d4aaaa" not in out

    def test_deps_repr_is_unloaded_notice_before_fetch(self):
        client = shell.api_client.ApiClient("k", "https://example.test")
        r = Registry(
            client,
            fetch=shell._deployment_fetch,
            key=shell._deployment_key,
            wrap=Deployment,
        )
        out = repr(r)
        assert "unloaded" in out
        assert "tab-complete" in out

    def test_deps_repr_empty_when_loaded_empty(self, monkeypatch):
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setattr(top, "_USE_COLOR", False)
        monkeypatch.setattr(shell, "_USE_COLOR", False)
        r, _ = self._registry([])
        assert "no deployments" in repr(r)


# --------------------------------------------------------------------------
# Deployment.run signature binding
# --------------------------------------------------------------------------


class TestDeploymentSignatureBinding:
    """Deployment.run advertises the program's input fields for Jedi."""

    def _deployment(self, signature=None, **overrides):
        rec = _dep_record(**overrides)
        client = mock.create_autospec(shell.api_client.ApiClient, instance=True)
        if signature is None:
            signature = available_signature(rec["deployment_id"])
        else:
            signature = {**signature, "deployment_id": rec["deployment_id"]}
        client.get.return_value = signature
        return Deployment(client, rec), client

    def test_run_signature_advertises_inputs(self):
        import inspect

        d, client = self._deployment(program_name="a misleading local name")
        sig = inspect.signature(d.run)
        params = list(sig.parameters.values())
        assert params[0].name == "body"
        assert params[0].default is None
        assert params[1].name == "question"
        assert params[1].kind is inspect.Parameter.KEYWORD_ONLY
        client.get.assert_called_once_with(f"/api/v1/deployments/{d.id}/signature")

    def test_unknown_interface_keeps_generic_run_signature(self):
        import inspect

        metadata = known_metadata()
        metadata["interface"] = {
            "status": "unknown",
            "provenance": "preserved",
            "reason": "code_changed",
        }
        d, _ = self._deployment(signature=available_signature(metadata=metadata))
        sig = inspect.signature(d.run)
        kinds = {p.kind for p in sig.parameters.values()}
        assert inspect.Parameter.VAR_KEYWORD in kinds

    def test_known_empty_interface_binds_no_keyword_parameters(self):
        import inspect

        metadata = known_metadata(inputs=[])
        metadata["interface"]["outputs"] = []
        d, _ = self._deployment(signature=available_signature(metadata=metadata))

        assert list(inspect.signature(d.run).parameters) == ["body"]

    def test_old_server_404_keeps_generic_signature_without_hash_fallback(self):
        import inspect

        d, client = self._deployment()
        client.get.side_effect = shell.api_client.CliError("route not found", status_code=404)

        sig = inspect.signature(d.run)

        assert inspect.Parameter.VAR_KEYWORD in {p.kind for p in sig.parameters.values()}
        assert client.get.call_args.args[0].endswith("/signature")

    def test_run_with_advertised_kwarg_still_dispatches(self):
        d, _ = self._deployment()
        with mock.patch("cmpnd.cli.commands.top.cmd_run") as cmd:
            d.run(question="what is 2+2?")
        assert cmd.call_args.args[1].body == '{"question": "what is 2+2?"}'

    def test_run_body_form_still_works_with_bound_signature(self):
        d, _ = self._deployment()
        with mock.patch("cmpnd.cli.commands.top.cmd_run") as cmd:
            d.run({"question": "x"})
        assert cmd.call_args.args[1].body == '{"question": "x"}'

    def test_input_named_body_keeps_generic_signature_and_executes_as_a_body(self):
        import inspect

        metadata = known_metadata(inputs=[{"name": "body", "annotation": "str", "schema": {"type": "string"}}])
        d, _ = self._deployment(signature=available_signature(metadata=metadata))

        assert inspect.Parameter.VAR_KEYWORD in {p.kind for p in inspect.signature(d.run).parameters.values()}
        with mock.patch("cmpnd.cli.commands.top.cmd_run") as cmd:
            d.run({"body": "value"})
        assert cmd.call_args.args[1].body == '{"body": "value"}'


# --------------------------------------------------------------------------
# Deployment.traces — nested tab-completable registry
# --------------------------------------------------------------------------


class TestDeploymentTraces:
    def _deployment(self):
        client = shell.api_client.ApiClient("k", "https://example.test")
        return Deployment(client, _dep_record()), client

    def _trace_record(self, **overrides):
        rec = {
            "trace_id": "11111111-1111-1111-1111-111111111111",
            "status": "ok",
            "start_time": "2026-05-19T12:00:00Z",
            "program_name": "qa_bot",
            "labels": {"dspy.module_class": "QABot"},
            "deployment_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        }
        rec.update(overrides)
        return rec

    def test_traces_returns_registry_filtered_by_deployment(self):
        d, client = self._deployment()
        trace = self._trace_record()
        with mock.patch.object(client, "post", return_value={"traces": [trace]}) as post:
            reg = d.traces
            entities = reg.all()  # force fetch
        assert isinstance(reg, Registry)
        assert isinstance(entities[0], Trace)
        # page_size is the API's key for the row cap; max_window widens
        # route's default window, which would otherwise hide the traces of a
        # deployment that hasn't run recently.
        post.assert_called_with(
            "/api/v1/traces/search",
            json={"deployment_id": d.id, "page_size": 200, "max_window": True},
        )

    def test_traces_registry_is_cached_on_the_entity(self):
        d, _ = self._deployment()
        assert d.traces is d.traces  # property returns same Registry instance

    def test_trace_attribute_name_uses_t_prefix(self):
        d, client = self._deployment()
        trace = self._trace_record(trace_id="abc12345-aaaa-bbbb-cccc-dddddddddddd")
        with mock.patch.object(client, "post", return_value={"traces": [trace]}):
            assert "t_abc12345" in dir(d.traces)
            t = d.traces.t_abc12345
        assert isinstance(t, Trace)
        assert t.status_str == "ok"
        assert t.program_name == "qa_bot"
        assert t.module_class == "QABot"

    def test_trace_repr_shows_a_dash_and_no_hash_when_no_name(self):
        d, _ = self._deployment()
        record = self._trace_record(program_name=None, program_signature_hash="-12345")
        text = repr(Trace(d._client, record))
        assert "program='—'" in text
        assert "#" not in text and "cfc7" not in text

    def test_traces_repr_renders_table_when_loaded(self, monkeypatch):
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setattr(top, "_USE_COLOR", False)
        monkeypatch.setattr(shell, "_USE_COLOR", False)
        d, client = self._deployment()
        traces = [
            self._trace_record(trace_id="abc12345-1111-aaaa-aaaa-aaaaaaaaaaaa", status="ok"),
            self._trace_record(trace_id="def67890-2222-aaaa-aaaa-aaaaaaaaaaaa", status="error"),
        ]
        with mock.patch.object(client, "post", return_value={"traces": traces}):
            d.traces.all()  # force fetch
            out = repr(d.traces)
        assert "TRACE" in out and "STATUS" in out and "PROGRAM" in out and "MODULE" in out
        assert "abc123451111" in out
        assert "def678902222" in out
        assert "ok" in out and "error" in out

    def test_traces_repr_uses_attribute_form_in_shell_mode(self, monkeypatch):
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setattr(top, "_USE_COLOR", False)
        monkeypatch.setattr(shell, "_USE_COLOR", False)
        top._SHELL_MODE = True
        d, client = self._deployment()
        traces = [self._trace_record(trace_id="abc12345-1111-aaaa-aaaa-aaaaaaaaaaaa")]
        with mock.patch.object(client, "post", return_value={"traces": traces}):
            d.traces.all()
            out = repr(d.traces)
        assert "t_abc12345" in out
        assert "abc123451111" not in out

    def test_traces_repr_empty_when_loaded_empty(self, monkeypatch):
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setattr(top, "_USE_COLOR", False)
        monkeypatch.setattr(shell, "_USE_COLOR", False)
        d, client = self._deployment()
        with mock.patch.object(client, "post", return_value={"traces": []}):
            d.traces.all()
            out = repr(d.traces)
        assert "no traces" in out

    def test_trace_inspect_hits_trace_endpoint(self):
        d, client = self._deployment()
        trace = self._trace_record()
        with mock.patch.object(client, "post", return_value={"traces": [trace]}):
            t = d.traces.all()[0]
        full = {**trace, "spans": [{"name": "Predict"}]}
        with mock.patch.object(client, "get", return_value=full) as get:
            out = t.inspect()
        get.assert_called_with(f"/api/v1/traces/{trace['trace_id']}")
        assert out["spans"]


# --------------------------------------------------------------------------
# tips_off in the assembled namespace
# --------------------------------------------------------------------------


class TestNamespaceTipsOff:
    def test_tips_off_creates_marker(self, config_dir):
        client = shell.api_client.ApiClient("k", "https://example.test")
        ns = shell._make_namespace(client, "https://example.test")
        ns["tips_off"]()
        assert (config_dir / "shell_tips_dismissed").exists()

    def test_namespace_does_not_shadow_builtin_help(self, config_dir):
        """Regression for greptile P1 on PR #149.

        An earlier draft injected a `help()` function into the REPL globals
        to re-show the tips banner; it shadowed the builtin and broke the
        natural Python idiom `help(some_module)` with an opaque TypeError.
        The fix renamed the function to `tips()` and dropped the shadow —
        this test locks the contract.
        """
        client = shell.api_client.ApiClient("k", "https://example.test")
        ns = shell._make_namespace(client, "https://example.test")
        assert "help" not in ns, (
            "Logged-in REPL namespace must not inject a `help` name — it would "
            "shadow the builtin and break `help(some_module)`."
        )
        assert "tips" in ns and callable(ns["tips"])


# --------------------------------------------------------------------------
# REPL fallback
# --------------------------------------------------------------------------


class TestHintRendering:
    """top._hint_* helpers branch on _SHELL_MODE."""

    DEP_ID = "a1b2c3d4-aaaa-aaaa-aaaa-aaaaaaaaaaaa"

    def test_cli_mode_emits_cmpnd_commands(self):
        top._SHELL_MODE = False
        assert top._hint_ps() == "cmpnd ps"
        assert top._hint_run(self.DEP_ID) == 'cmpnd run a1b2c3d4aaaa \'{"...": "..."}\''
        assert top._hint_status(self.DEP_ID) == "cmpnd status a1b2c3d4aaaa"
        assert top._hint_status(self.DEP_ID, follow=True) == "cmpnd status a1b2c3d4aaaa -f"
        assert top._hint_inspect(self.DEP_ID) == "cmpnd inspect a1b2c3d4aaaa"
        assert "cmpnd traces list" in top._hint_traces_list(self.DEP_ID)

    def test_shell_mode_emits_python_expressions(self):
        top._SHELL_MODE = True
        assert top._hint_ps() == "ps()"
        assert top._hint_run(self.DEP_ID, body="{'q': 'x'}") == "deps.d_a1b2c3d4.run({'q': 'x'})"
        assert top._hint_status(self.DEP_ID) == "deps.d_a1b2c3d4.status()"
        assert top._hint_status(self.DEP_ID, follow=True) == "deps.d_a1b2c3d4.watch()"
        assert top._hint_inspect(self.DEP_ID) == "deps.d_a1b2c3d4.inspect()"
        assert top._hint_traces_list(self.DEP_ID) == "deps.d_a1b2c3d4.traces"

    def test_shell_hints_name_a_prefixed_deployment_by_its_id(self):
        top._SHELL_MODE = True
        assert top._hint_status("d_4DXD794zNvJTab") == "deps.d_4DXD794zNvJTab.status()"

    def test_trace_attribute_names_cover_uuid_and_prefixed_ids(self):
        assert top._trace_attr_name("88990c57-5c8c-4c9f-8eb0-dce9f0f78c90") == "t_88990c57"
        assert top._trace_attr_name("t_88990c575c8c") == "t_88990c575c8c"

    def test_launch_flips_shell_mode(self, config_dir, monkeypatch):
        top._SHELL_MODE = False
        monkeypatch.setenv("CMPND_API_KEY", "k")
        with mock.patch.object(shell, "_launch_repl"):
            shell.launch()
        assert top._SHELL_MODE is True


class TestDeployHelper:
    """Shell-side ``deploy()`` uses the authored-source path too."""

    def _ns(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CMPND_API_KEY", "k")
        with mock.patch.object(shell, "_launch_repl"):
            shell.launch(api_key="k", endpoint="https://example.test")
        # _launch_repl was mocked, so we need to rebuild a namespace manually.
        client = shell.api_client.ApiClient("k", "https://example.test")
        return shell._make_namespace(client, "https://example.test")

    def test_source_is_handed_to_the_isolated_preparer(self, tmp_path, monkeypatch):
        from cmpnd import authored, deployment, execution

        ns = self._ns(tmp_path, monkeypatch)
        bad = tmp_path / "bad.py"
        bad.write_text("import sys\nsys.exit(7)\n")
        prepared = authored.PreparedSource(bundle=b"zip", facts=authored.ProgramFacts.minimal(), dependency_versions={})
        prepare = mock.Mock(return_value=prepared)
        monkeypatch.setattr(authored, "prepare_file", prepare)
        deploy = mock.Mock(return_value=execution.DeployedProgram("dep-1"))
        monkeypatch.setattr(deployment, "deploy_bundle", deploy)
        client = ns["client"]
        monkeypatch.setattr(client, "get", lambda _path: {"deployment_id": "dep-1", "status": "ready"})

        result = ns["deploy"](str(bad), program="capital-qa")

        assert isinstance(result, Deployment)
        prepare.assert_called_once()
        assert deploy.call_args.kwargs["program_name"] == "capital-qa"

    def test_a_deploy_sends_no_program_id(self, tmp_path, monkeypatch):
        from cmpnd import authored, deployment, execution

        monkeypatch.delenv("CMPND_PROGRAM_ID", raising=False)
        ns = self._ns(tmp_path, monkeypatch)
        prepare = mock.create_autospec(authored.prepare_file)
        prepare.return_value = authored.PreparedSource(
            bundle=b"zip", facts=authored.ProgramFacts.minimal(), dependency_versions={}
        )
        monkeypatch.setattr(authored, "prepare_file", prepare)
        deploy = mock.create_autospec(deployment.deploy_bundle)
        deploy.return_value = execution.DeployedProgram("dep-1")
        monkeypatch.setattr(deployment, "deploy_bundle", deploy)
        client = ns["client"]
        monkeypatch.setattr(client, "get", lambda _path: {"deployment_id": "dep-1", "status": "ready"})

        ns["deploy"](str(tmp_path / "program.py"))

        assert "program_id" not in deploy.call_args.kwargs

    def test_a_deploy_sends_the_shells_own_account(self, tmp_path, monkeypatch):
        from cmpnd import authored, configuration, deployment, execution

        ns = self._ns(tmp_path, monkeypatch)
        configuration._config = None
        prepare = mock.create_autospec(authored.prepare_file)
        prepare.return_value = authored.PreparedSource(
            bundle=b"zip", facts=authored.ProgramFacts.minimal(), dependency_versions={}
        )
        monkeypatch.setattr(authored, "prepare_file", prepare)
        deploy = mock.create_autospec(deployment.deploy_bundle)
        deploy.return_value = execution.DeployedProgram("dep-1")
        monkeypatch.setattr(deployment, "deploy_bundle", deploy)
        monkeypatch.setattr(ns["client"], "get", lambda _path: {"deployment_id": "dep-1", "status": "ready"})

        ns["deploy"](str(tmp_path / "program.py"), program="capital-qa")

        sent = deploy.call_args.kwargs["config"]
        assert (sent.api_key, sent.endpoint, sent.program_id) == ("k", "https://example.test", None)
        assert configuration.get_config() is None

    def test_an_optimize_returns_the_best_deployment_as_an_entity(self, tmp_path, monkeypatch):
        from cmpnd import execution

        ns = self._ns(tmp_path, monkeypatch)
        best = execution.DeployedProgram("d_best", score=0.9)
        monkeypatch.setattr(shell.commands.top, "cmd_optimize", lambda *_args: best)
        monkeypatch.setattr(
            ns["client"], "get", lambda path: {"deployment_id": path.rsplit("/", 1)[1], "status": "ready"}
        )

        result = ns["optimize"]("gepa", str(tmp_path / "task.py"), program="capital-qa")

        assert isinstance(result, Deployment)
        assert result.id == "d_best"

    def test_an_optimize_labels_its_run_as_the_flag_does(self, tmp_path, monkeypatch):
        from cmpnd import authored, execution, optimization

        ns = self._ns(tmp_path, monkeypatch)
        prepared = authored.PreparedOptimize(
            optimization_bundle=b"zip+datasets",
            program_bundle=b"zip",
            members={"task.py": b""},
            facts=authored.OptimizeFacts(program_entrypoint="program"),
            dependency_versions={},
        )
        stage = mock.create_autospec(authored.prepare_optimize_file, return_value=prepared)
        monkeypatch.setattr(authored, "prepare_optimize_file", stage)
        run = mock.create_autospec(optimization.optimize_authored, return_value=execution.DeployedProgram("d_best"))
        monkeypatch.setattr(optimization, "optimize_authored", run)
        monkeypatch.setattr(ns["client"], "get", lambda path: {"deployment_id": "d_best", "status": "ready"})

        ns["optimize"]("gepa", str(tmp_path / "task.py"), program="capital-qa", labels={"teams": ["search"]})

        assert run.call_args.kwargs["labels"] == {"teams": ("search",)}

    def test_an_optimize_refuses_a_reserved_label_before_staging(self, tmp_path, monkeypatch):
        from cmpnd import authored

        ns = self._ns(tmp_path, monkeypatch)
        stage = mock.create_autospec(authored.prepare_optimize_file)
        monkeypatch.setattr(authored, "prepare_optimize_file", stage)

        with pytest.raises(shell.api_client.CliError, match="labels: label key 'dspy.x' is in the reserved dspy"):
            ns["optimize"]("gepa", str(tmp_path / "task.py"), program="capital-qa", labels={"dspy.x": "y"})
        stage.assert_not_called()


class TestReplFallback:
    def test_falls_back_when_ipython_missing(self):
        with mock.patch.dict("sys.modules", {"IPython": None}):
            with mock.patch("code.interact", autospec=True) as interact:
                shell._launch_repl({"x": 1}, "BANNER\n")
        interact.assert_called_once()
        assert interact.call_args.kwargs["local"] == {"x": 1}

    def test_fallback_names_the_shell_extra(self, capsys):
        with mock.patch.dict("sys.modules", {"IPython": None}):
            with mock.patch("code.interact", autospec=True):
                shell._launch_repl({}, "BANNER\n")
        err = capsys.readouterr().err
        assert err.count("\n") == 1
        assert "pip install 'cmpnd[shell]'" in err

    def test_ipython_prints_no_fallback_line(self, capsys):
        with mock.patch("IPython.start_ipython", autospec=True) as start:
            shell._launch_repl({}, "BANNER\n")
        start.assert_called_once()
        assert "cmpnd[shell]" not in capsys.readouterr().err
