"""Tests for cmpnd.cli main dispatch."""

from __future__ import annotations

import json
import os
from unittest import mock

import pytest

from cmpnd.cli import main
from cmpnd.cli.api_client import CliError


class TestMainDispatch:
    def test_no_args_launches_shell(self):
        with mock.patch("sys.argv", ["cmpnd"]):
            with mock.patch("cmpnd.cli.shell.launch") as launch:
                main()
        launch.assert_called_once()
        kwargs = launch.call_args.kwargs
        assert kwargs == {"api_key": None, "endpoint": None}

    def test_the_shell_prints_caller_notices_as_the_commands_do(self):
        from cmpnd import caller_notices

        try:
            with mock.patch("sys.argv", ["cmpnd"]):
                with mock.patch("cmpnd.cli.shell.launch", autospec=True):
                    main()
            assert caller_notices._reporter is caller_notices.print_to_stderr
        finally:
            caller_notices.report_with(caller_notices.warn)

    def test_auth_me_dispatch(self, capsys):
        mock_response = {"user": {"email": "test@example.com"}}
        with mock.patch("sys.argv", ["cmpnd", "auth", "me"]):
            with mock.patch.dict(os.environ, {"CMPND_API_KEY": "test-key"}):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", return_value=mock_response):
                    main()
        captured = capsys.readouterr()
        output = json.loads(captured.out)
        assert output["user"]["email"] == "test@example.com"

    def test_deprecated_spelling_warns_once_and_still_runs(self, capsys):
        """A command reached by a retired name says so, and does the work anyway.

        The announcement lives here rather than in each handler so that adding
        an alias costs nothing at the handler — which is what keeps aliasing a
        cheap enough answer that nobody reaches for a hard rename instead. The
        CLI ships to users we do not control, so a hard rename breaks scripts
        nobody here can see.
        """
        with mock.patch("sys.argv", ["cmpnd", "traces", "search", "--limit", "1"]):
            with mock.patch.dict(os.environ, {"CMPND_API_KEY": "test-key"}):
                with mock.patch("cmpnd.cli.api_client.ApiClient.post", return_value={"traces": []}) as post:
                    main()
        captured = capsys.readouterr()
        assert "'search' is deprecated; use 'list' instead." in captured.err
        assert captured.err.count("deprecated") == 1
        post.assert_called_once()
        assert post.call_args.args[0] == "/api/v1/traces/search"

    def test_canonical_spelling_warns_about_nothing(self, capsys):
        with mock.patch("sys.argv", ["cmpnd", "traces", "list", "--limit", "1"]):
            with mock.patch.dict(os.environ, {"CMPND_API_KEY": "test-key"}):
                with mock.patch("cmpnd.cli.api_client.ApiClient.post", return_value={"traces": []}):
                    main()
        assert "deprecated" not in capsys.readouterr().err

    def test_root_help_says_the_top_level_commands_are_the_deploy_and_run_loop(self, capsys):
        with mock.patch("sys.argv", ["cmpnd", "-h"]):
            with pytest.raises(SystemExit) as exc_info:
                main()
        assert exc_info.value.code == 0
        out = capsys.readouterr().out
        assert "The top-level commands are the Docker-style deploy-and-run loop." in out
        assert "Shortcut for `cmpnd deployments list`" in out

    def test_missing_api_key_exits_1(self, capsys, tmp_path):
        with mock.patch("sys.argv", ["cmpnd", "auth", "me"]):
            with mock.patch.dict(os.environ, {"CMPND_CONFIG_DIR": str(tmp_path)}, clear=True):
                with pytest.raises(SystemExit) as exc_info:
                    main()
                assert exc_info.value.code == 1

    def test_a_printed_error_is_also_a_failed_exit(self, capsys):
        # The whole point of an exit code: a script that runs `cmpnd schema` and
        # reads stdout has to be able to tell "the program takes no fields" from
        # "the command failed". Printing the error on stderr while exiting 0 says
        # the second is the first.
        with mock.patch("sys.argv", ["cmpnd", "schema", "d_" + "a" * 30]):
            with mock.patch.dict(os.environ, {"CMPND_API_KEY": "test-key"}, clear=True):
                with mock.patch(
                    "cmpnd.cli.api_client.ApiClient.get",
                    side_effect=CliError("signature not found", status_code=404),
                ):
                    with pytest.raises(SystemExit) as exc_info:
                        main()
        assert exc_info.value.code != 0
        assert "signature not found" in capsys.readouterr().err

    def test_version_flag(self, capsys):
        with mock.patch("sys.argv", ["cmpnd", "--version"]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "cmpnd" in captured.out


class TestDevGate:
    """Every verb is registered without an env flag, and the server gates each
    one by scope — so a caller without scope gets a 403 rather than a command
    that does not exist. `CMPND_CLI_ADMIN` still hides the operator group; there
    is no longer any `CMPND_CLI_DEV`."""

    def test_review_verb_available_without_flag(self, capsys):
        # `programs` used to be dev-gated; it is now always registered. The
        # server gates the read by scope, so this is discovery, not exposure.
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_DEV"}
        env["CMPND_API_KEY"] = "test-key"
        mock_response = {"programs": [], "total": 0}
        with mock.patch("sys.argv", ["cmpnd", "programs", "list"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with mock.patch(
                    "cmpnd.cli.api_client.ApiClient.get_text", autospec=True, return_value=json.dumps(mock_response)
                ):
                    main()
        captured = capsys.readouterr()
        output = json.loads(captured.out)
        assert "programs" in output

    def test_optimize_action_is_registered_without_a_flag(self):
        # The verb exists, so argparse gets past subcommand resolution and the
        # run stops on the missing budget instead — the refusal that replaced the
        # gate. Exit 1 (a CliError), not 2 (an unknown subcommand).
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_DEV"}
        env["CMPND_API_KEY"] = "test-key"
        argv = ["cmpnd", "optimize", "gepa", "task.py", "--reflection-model", "openai/gpt-4o"]
        with mock.patch("sys.argv", argv):
            with mock.patch.dict(os.environ, env, clear=True):
                with pytest.raises(SystemExit) as exc_info:
                    main()
                assert exc_info.value.code == 1

    def test_auth_works_without_flag(self, capsys):
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_DEV"}
        env["CMPND_API_KEY"] = "test-key"
        mock_response = {"user": {"email": "test@example.com"}}
        with mock.patch("sys.argv", ["cmpnd", "auth", "me"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", return_value=mock_response):
                    main()
        captured = capsys.readouterr()
        output = json.loads(captured.out)
        assert output["user"]["email"] == "test@example.com"

    def test_deploy_flow_works_without_flag(self, capsys):
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_DEV"}
        env["CMPND_API_KEY"] = "test-key"
        mock_response = {"deployments": [], "has_more": False}
        with mock.patch("sys.argv", ["cmpnd", "ps"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", return_value=mock_response):
                    main()
        captured = capsys.readouterr()
        assert "(no deployments)" in captured.out

    def test_optimizations_works_without_flag(self, capsys):
        # optimizations is productized — available without CMPND_CLI_DEV.
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_DEV"}
        env["CMPND_API_KEY"] = "test-key"
        mock_response = {"families": [], "total": 0}
        with mock.patch("sys.argv", ["cmpnd", "optimizations", "failing-examples", "--program", "RAG"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", return_value=mock_response):
                    main()
        captured = capsys.readouterr()
        output = json.loads(captured.out)
        assert "families" in output

    def test_assessments_works_without_flag(self, capsys):
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_DEV"}
        env["CMPND_API_KEY"] = "test-key"
        mock_response = {"assessments": [], "total": 0}
        with mock.patch("sys.argv", ["cmpnd", "assessments", "list", "--trace", "t_1"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", autospec=True, return_value=mock_response) as get:
                    main()
        assert get.call_args.args[1] == "/api/v1/assessments"
        assert json.loads(capsys.readouterr().out) == mock_response

    def test_valsets_works_without_flag(self, capsys):
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_DEV"}
        env["CMPND_API_KEY"] = "test-key"
        mock_response = {"id": "v_1", "name": "valset-2026-11-02"}
        with mock.patch("sys.argv", ["cmpnd", "valsets", "show", "v_1"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", autospec=True, return_value=mock_response) as get:
                    main()
        assert get.call_args.args[1] == "/api/v1/valsets/v_1"
        assert json.loads(capsys.readouterr().out) == mock_response


class TestAdminGate:
    """CMP-126: `admin` commands gated behind CMPND_CLI_ADMIN=1; the
    customer-facing `org members` surface is always available."""

    def test_admin_command_rejected_without_flag(self):
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_ADMIN"}
        with mock.patch("sys.argv", ["cmpnd", "admin", "org", "list"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with pytest.raises(SystemExit) as exc_info:
                    main()
                # Unknown subcommand → argparse error exit 2.
                assert exc_info.value.code == 2

    def test_admin_command_works_with_flag(self, capsys):
        mock_response = {"organizations": []}
        with mock.patch("sys.argv", ["cmpnd", "admin", "org", "list"]):
            with mock.patch.dict(os.environ, {"CMPND_API_KEY": "test-key", "CMPND_CLI_ADMIN": "1"}):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", return_value=mock_response):
                    main()
        captured = capsys.readouterr()
        output = json.loads(captured.out)
        assert "organizations" in output

    def test_org_members_available_without_admin_flag(self, capsys):
        env = {k: v for k, v in os.environ.items() if k != "CMPND_CLI_ADMIN"}
        env["CMPND_API_KEY"] = "test-key"
        mock_response = {"pending_members": [], "total": 0}
        with mock.patch("sys.argv", ["cmpnd", "org", "members", "pending"]):
            with mock.patch.dict(os.environ, env, clear=True):
                with mock.patch("cmpnd.cli.api_client.ApiClient.get", return_value=mock_response):
                    main()
        captured = capsys.readouterr()
        output = json.loads(captured.out)
        assert output["total"] == 0


def test_a_command_that_lives_in_a_group_names_where(capsys):
    """`cmpnd tags` is no command, but `cmpnd programs tags` is, and the refusal says so."""
    with mock.patch("sys.argv", ["cmpnd", "tags", "list", "trend"]), pytest.raises(SystemExit):
        main()
    assert "cmpnd programs tags" in capsys.readouterr().err
