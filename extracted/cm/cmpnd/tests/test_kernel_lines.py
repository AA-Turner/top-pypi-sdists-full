"""Kernel lines: choosing a DSPy minor at deploy, redeploying onto one, and the deprecation warning."""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import threading
import time
import warnings
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd import _http, configuration, deployment, execution, kernel_lines
from cmpnd.cli.commands import deployments as deployments_cmd
from cmpnd.cli.commands import kernel_lines as kernel_lines_cmd
from cmpnd.cli.commands import top
from tests.test_deploy import _CREATE_BODY, _platform, _Script

LISTING = {
    "manifest_generation": 7,
    "lines": [
        {"id": "dspy-3.3", "dspy_minor": "3.3", "state": "retired", "retired_on": "2026-10-01", "selectable": False},
        {
            "id": "dspy-3.4",
            "dspy_minor": "3.4",
            "state": "deprecated",
            "retires_on": "2027-03-01",
            "selectable": False,
            "dspy_version": "3.4.1",
        },
        {"id": "dspy-3.5", "dspy_minor": "3.5", "state": "supported", "default": True, "selectable": True},
    ],
}


def _lines() -> list[kernel_lines.KernelLine]:
    return [kernel_lines.KernelLine.from_listing(item) for item in LISTING["lines"]]


def _line(line_id: str) -> kernel_lines.KernelLine:
    return next(line for line in _lines() if line.id == line_id)


@pytest.fixture(autouse=True)
def _configure_sdk():
    configuration._configure("ct_test_key", "http://localhost:3000", None, None)
    yield
    configuration._config = None


@pytest.fixture
def mock_client():
    return mock.create_autospec(_http.ApiClient, instance=True)


@pytest.fixture
def fresh_warnings(monkeypatch):
    monkeypatch.setattr(kernel_lines, "_warned", set())
    monkeypatch.delenv(kernel_lines.SILENCE_ENV, raising=False)


class TestForDSPy:
    def test_a_minor_maps_to_its_selectable_line(self):
        assert kernel_lines.for_dspy(_lines(), "3.5").id == "dspy-3.5"

    def test_a_patch_release_is_refused_and_names_its_minor(self):
        with pytest.raises(ValueError, match=r"minor such as 3\.5"):
            kernel_lines.for_dspy(_lines(), "3.5.1")

    def test_an_unknown_minor_names_the_offered_ones(self):
        with pytest.raises(kernel_lines.KernelLineNotOffered, match=r"no DSPy 3\.9; it offers 3\.5"):
            kernel_lines.for_dspy(_lines(), "3.9")

    def test_a_deprecated_line_says_when_it_retires_and_where_to_go(self):
        with pytest.raises(kernel_lines.KernelLineNotOffered, match=r"retires on 2027-03-01.*DSPy 3\.5"):
            kernel_lines.for_dspy(_lines(), "3.4")

    def test_a_retired_line_says_so(self):
        with pytest.raises(kernel_lines.KernelLineNotOffered, match=r"retired on 2026-10-01"):
            kernel_lines.for_dspy(_lines(), "3.3")

    def test_a_listing_without_selectable_offers_supported_lines(self):
        line = kernel_lines.KernelLine.from_listing({"id": "dspy-3.5", "state": "supported"})
        assert line.selectable and line.dspy_minor == "3.5"


class TestReportChosenLine:
    ANSWER = {
        "kernel_line": {
            "id": "dspy-3.5",
            "dspy_minor": "3.5",
            "dspy_version": "3.5.0",
            "chosen_by": "bundle_dspy",
            "reason": "the program was written against DSPy 3.5.0",
        }
    }

    def test_names_the_line_and_why(self, capsys):
        kernel_lines.report_chosen_line(self.ANSWER, "deploy", local_dspy="3.5.0")
        err = capsys.readouterr().err
        assert "deploy: kernel line dspy-3.5 (DSPy 3.5.0): the program was written against DSPy 3.5.0" in err
        assert "--dspy" not in err

    def test_an_older_local_dspy_is_noted_without_a_warning(self, capsys):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            kernel_lines.report_chosen_line(self.ANSWER, "deploy", local_dspy="3.4.1")
        assert "Deploy with --dspy 3.4" in capsys.readouterr().err

    def test_a_newer_local_dspy_warns(self, capsys):
        with pytest.warns(RuntimeWarning, match=r"local DSPy 3\.6\.0 is newer"):
            kernel_lines.report_chosen_line(self.ANSWER, "deploy", local_dspy="3.6.0")

    def test_a_server_that_answers_no_line_says_nothing(self, capsys):
        kernel_lines.report_chosen_line({"deployment_id": "d_1"}, "deploy", local_dspy="3.6.0")
        assert capsys.readouterr().err == ""


class TestDeprecationHeader:
    HEADER = "dspy-3.4; retires_on=2027-03-01; move_to=dspy-3.5; move_to_dspy=3.5"

    def _get(self, n: int = 1) -> None:
        def answer(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={}, headers={kernel_lines.HEADER_DEPRECATED: self.HEADER})

        with _http.new_client(transport=httpx.MockTransport(answer)) as client:
            for _ in range(n):
                client.get("http://localhost:3000/api/v1/deployments/d_1")

    def test_every_sdk_client_warns_once_per_line(self, fresh_warnings):
        with pytest.warns(kernel_lines.KernelLineDeprecatedWarning) as caught:
            self._get(3)
        assert len(caught) == 1
        message = str(caught[0].message)
        assert "retires on 2027-03-01" in message
        assert "cmpnd deployments redeploy <version> --dspy 3.5" in message

    def test_the_warning_names_the_callers_line(self, fresh_warnings):
        def answer(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={}, headers={kernel_lines.HEADER_DEPRECATED: self.HEADER})

        with _http.new_client(transport=httpx.MockTransport(answer)) as client:
            with pytest.warns(kernel_lines.KernelLineDeprecatedWarning) as caught:
                call_line = sys._getframe().f_lineno + 1
                client.get("http://localhost:3000/api/v1/deployments/d_1")
        assert (caught[0].filename, caught[0].lineno) == (__file__, call_line)

    def test_the_switch_silences_it(self, fresh_warnings, monkeypatch):
        monkeypatch.setenv(kernel_lines.SILENCE_ENV, "1")
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self._get()

    @pytest.mark.skipif(not hasattr(os, "fork"), reason="needs os.fork")
    def test_a_child_forked_while_another_thread_holds_the_lock_still_warns(self, fresh_warnings):
        """A fork copies a held lock, and the thread holding it does not survive into the
        child. Without a lock of the child's own, its first answer naming a deprecated
        line would block forever, hanging the call that made it."""
        held, release = threading.Event(), threading.Event()

        def hold_the_lock() -> None:
            with kernel_lines._lock():
                held.set()
                release.wait()

        holder = threading.Thread(target=hold_the_lock)
        holder.start()
        assert held.wait(timeout=5)
        try:
            with warnings.catch_warnings():
                # The fork itself warns that the process has threads; that is the point.
                warnings.simplefilter("ignore", DeprecationWarning)
                pid = os.fork()
            if pid == 0:  # the child
                code = 1
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", kernel_lines.KernelLineDeprecatedWarning)
                        kernel_lines.check_deprecated_line(
                            httpx.Response(200, headers={kernel_lines.HEADER_DEPRECATED: self.HEADER})
                        )
                    code = 0
                finally:
                    os._exit(code)
            deadline = time.monotonic() + 5
            while True:
                done, status = os.waitpid(pid, os.WNOHANG)
                if done:
                    break
                if time.monotonic() > deadline:
                    os.kill(pid, signal.SIGKILL)
                    os.waitpid(pid, 0)
                    pytest.fail("the forked child blocked on the lock it inherited held")
                time.sleep(0.01)
            assert os.waitstatus_to_exitcode(status) == 0
        finally:
            release.set()
            holder.join(timeout=5)


class TestDeployWire:
    def test_deploy_sends_the_line_and_the_bundle_dspy(self, capsys):
        answer = {**_CREATE_BODY, "source_format": "authored", "kernel_line": {"id": "dspy-3.5", "reason": "asked"}}
        script = _Script(post=[httpx.Response(201, json=answer)])
        with _platform(script):
            deployment.deploy_bundle_under(
                b"zip",
                deployment.authored.ProgramFacts.minimal(),
                "p_1",
                config=configuration.require_config(),
                kernel_line=_line("dspy-3.5"),
                dependency_versions={"dspy": "3.5.0", "python": "3.13.1"},
            )
        body = json.loads(script.sent("POST")[0].read())
        assert body["kernel_line"] == "dspy-3.5"
        assert body["dependency_versions"] == {"dspy": "3.5.0", "python": "3.13.1"}
        assert "kernel line dspy-3.5" in capsys.readouterr().err

    def test_deploy_states_the_dspy_the_bundles_manifest_names_when_the_caller_passes_none(self, tmp_path):
        """The bundle's manifest states the DSPy it was written against, so a caller that
        hands over only the bundle still lets the platform choose the matching line."""
        source = tmp_path / "program.py"
        source.write_text('import dspy\nprogram = dspy.Predict("question -> answer")\n')
        prepared = deployment.authored.prepare_file(source)
        script = _Script(post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})])
        with _platform(script):
            deployment.deploy_bundle_under(
                prepared.bundle, prepared.facts, "p_1", config=configuration.require_config()
            )
        body = json.loads(script.sent("POST")[0].read())
        assert body["dependency_versions"] == prepared.dependency_versions
        assert body["dependency_versions"]["dspy"]

    def test_a_deploy_that_starts_a_run_says_so_and_a_plain_deploy_states_no_cause(self):
        sent = {}
        for starts_run in (True, False):
            script = _Script(post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})])
            with _platform(script):
                deployment.deploy_bundle_under(
                    b"zip",
                    deployment.authored.ProgramFacts.minimal(),
                    "p_1",
                    config=configuration.require_config(),
                    starts_run=starts_run,
                )
            sent[starts_run] = json.loads(script.sent("POST")[0].read())
        assert sent[True]["cause"] == "run_start"
        assert "cause" not in sent[False]

    def test_deploy_of_a_bundle_stating_no_versions_sends_none(self):
        script = _Script(post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})])
        with _platform(script):
            deployment.deploy_bundle_under(
                b"zip", deployment.authored.ProgramFacts.minimal(), "p_1", config=configuration.require_config()
            )
        assert "dependency_versions" not in json.loads(script.sent("POST")[0].read())

    def test_deploy_without_a_line_sends_none(self):
        script = _Script(post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})])
        with _platform(script):
            deployment.deploy_bundle_under(
                b"zip", deployment.authored.ProgramFacts.minimal(), "p_1", config=configuration.require_config()
            )
        assert "kernel_line" not in json.loads(script.sent("POST")[0].read())

    def test_a_line_must_be_a_kernel_line(self):
        with pytest.raises(TypeError, match="get_kernel_line"):
            deployment.deploy_bundle_under(
                b"zip",
                deployment.authored.ProgramFacts.minimal(),
                "p_1",
                config=configuration.require_config(),
                kernel_line="dspy-3.5",  # pyright: ignore[reportArgumentType]
            )

    def test_redeploy_posts_the_line_and_waits_for_the_new_version(self):
        answer = {
            "deployment_id": "dep-123",
            "status": "parsing",
            "derived_from_deployment_id": "d_old",
            "derived_overrides": {"kernel_line": "dspy-3.5"},
        }
        script = _Script(post=[httpx.Response(201, json=answer)])
        with _platform(script):
            deployed = deployment.redeploy("d_old", _line("dspy-3.5"), configuration.require_config())
        (post,) = script.sent("POST")
        assert str(post.url) == "http://localhost:3000/api/v1/deployments/d_old/redeploy"
        assert json.loads(post.read()) == {"kernel_line": "dspy-3.5"}
        assert str(deployed) == "dep-123"
        assert script.count("PUT") == 0

    def test_a_refused_redeploy_raises_the_platform_message(self):
        refusal = {"error": "already runs on dspy-3.5", "error_code": "kernel_line_unchanged"}
        script = _Script(post=[httpx.Response(409, json=refusal)])
        with _platform(script), pytest.raises(Exception, match="already runs on dspy-3.5"):
            deployment.redeploy("d_old", _line("dspy-3.5"), configuration.require_config())

    def test_a_redeploy_whose_source_fails_names_the_new_version(self, capsys):
        failed = {
            "error": "the worker's answer could not be read",
            "error_code": "source_rejected",
            "deployment_id": "d_new",
            "status": "failed",
            "derived_from_deployment_id": "d_old",
            "program_id": "p_1",
        }
        script = _Script(post=[httpx.Response(502, json=failed)])
        with _platform(script), pytest.raises(deployment.DeployFailed) as raised:
            deployment.redeploy("d_old", _line("dspy-3.5"), configuration.require_config())
        assert raised.value.deployment_id == "d_new"
        assert raised.value.failure_reason == "the worker's answer could not be read"
        assert capsys.readouterr().err == ""


class TestClient:
    @pytest.mark.parametrize("line", [None, "dspy-3.4"])
    def test_deploy_program_sends_the_line_it_was_given(self, line):
        import dspy

        client = cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")
        program = cmpnd.Program("capital-qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-x"))
        resolved = {"program_id": "p_1", "name": "capital-qa", "created": False}
        script = _Script(put=[httpx.Response(200, json=resolved), httpx.Response(200)])
        with _platform(script):
            client.deploy_program(program, kernel_line=_line(line) if line else None)
        (create,) = [r for r in script.sent("POST") if r.url.path == "/api/v1/deployments"]
        body = json.loads(create.read())
        assert body.get("kernel_line") == line
        assert body["program_id"] == "p_1"

    def test_deploy_program_refuses_a_line_that_is_not_a_kernel_line_before_sending(self):
        import dspy

        client = cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")
        program = cmpnd.Program("capital-qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-x"))
        script = _Script()
        with _platform(script), pytest.raises(TypeError, match="get_kernel_line"):
            client.deploy_program(program, kernel_line="3.4")  # pyright: ignore[reportArgumentType]
        assert script.requests == []

    def test_get_kernel_line_looks_the_minor_up(self):
        client = cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")
        with mock.patch.object(kernel_lines, "list_lines", autospec=True, return_value=_lines()):
            assert client.get_kernel_line(dspy="3.5").id == "dspy-3.5"
            with pytest.raises(kernel_lines.KernelLineNotOffered):
                client.get_kernel_line(dspy="3.4")


class TestCLI:
    def test_deploy_dspy_flag_parses(self):
        from cmpnd.cli import build_parser

        args = build_parser().parse_args(["deploy", "program.py", "qa", "--dspy", "3.5"])
        assert args.dspy == "3.5"

    def test_an_unoffered_minor_fails_before_staging(self, mock_client):
        mock_client._api_key, mock_client._endpoint = "k", "http://localhost:3000"
        with mock.patch.object(kernel_lines, "list_lines", autospec=True, return_value=_lines()):
            with pytest.raises(top.api_client.CliError, match=r"--dspy 3\.4: .*deprecated"):
                top.kernel_line_for_dspy(mock_client, "3.4")

    def test_redeploy_resolves_the_address_and_names_the_line(self, mock_client, capsys):
        from cmpnd.cli import build_parser

        mock_client._api_key, mock_client._endpoint = "k", "http://localhost:3000"
        args = build_parser().parse_args(["deployments", "redeploy", "d_old", "--dspy", "3.5"])
        with (
            mock.patch.object(kernel_lines, "list_lines", autospec=True, return_value=_lines()),
            mock.patch.object(
                deployment, "redeploy", autospec=True, return_value=execution.DeployedProgram("d_new")
            ) as redeploy,
        ):
            deployments_cmd.handle_redeploy(mock_client, args)
        source, line, _config = redeploy.call_args.args
        assert source == "d_old" and line.id == "dspy-3.5"
        out = capsys.readouterr()
        assert out.out.strip() == "d_new"
        assert "No tag moved" in out.err

    @pytest.mark.parametrize(
        ("address", "hint"),
        [
            (
                "TrendSpotter:luna",
                "TrendSpotter:luna still names d_luna. Point it at this version with "
                "`cmpnd programs tag TrendSpotter luna d_new --expect d_luna`.",
            ),
            (
                "TrendSpotter:LuNa",
                "TrendSpotter:luna still names d_luna. Point it at this version with "
                "`cmpnd programs tag TrendSpotter luna d_new --expect d_luna`.",
            ),
            (
                "TrendSpotter",
                "TrendSpotter:main still names d_main. Promote this version with "
                "`cmpnd programs tag TrendSpotter main d_new --expect d_main`.",
            ),
        ],
    )
    def test_redeploy_hint_names_the_tag_the_version_came_from(self, mock_client, capsys, address, hint):
        from cmpnd import versions
        from cmpnd.cli import build_parser

        mock_client._api_key, mock_client._endpoint = "k", "http://localhost:3000"
        args = build_parser().parse_args(["deployments", "redeploy", address, "--dspy", "3.5"])
        tags = [
            {"name": "main", "deployment_id": "d_main", "is_default": True},
            {"name": "luna", "deployment_id": "d_luna", "is_default": False},
        ]
        with (
            mock.patch.object(kernel_lines, "list_lines", autospec=True, return_value=_lines()),
            mock.patch.object(versions, "resolve_version", autospec=True, return_value="d_luna"),
            mock.patch.object(versions, "program_id", autospec=True, return_value="p_trend"),
            mock.patch.object(versions, "tags", autospec=True, return_value=tags),
            mock.patch.object(deployment, "redeploy", autospec=True, return_value=execution.DeployedProgram("d_new")),
        ):
            deployments_cmd.handle_redeploy(mock_client, args)
        out = capsys.readouterr()
        assert out.out.strip() == "d_new"
        assert out.err.strip() == hint

    def test_kernel_lines_list_text(self, mock_client, capsys):
        mock_client.get.return_value = LISTING
        args = argparse.Namespace(text=True)
        assert kernel_lines_cmd.handle_list(mock_client, args) is None
        out = capsys.readouterr().out
        assert "dspy-3.4" in out and "retires 2027-03-01" in out and "default" in out
        mock_client.get.assert_called_once_with(kernel_lines.ROUTE)

    def test_kernel_lines_list_json_is_the_listing(self, mock_client):
        mock_client.get.return_value = LISTING
        assert kernel_lines_cmd.handle_list(mock_client, argparse.Namespace(text=False)) == LISTING
