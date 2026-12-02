"""Tests for cmpnd.cli.commands.valsets."""

from __future__ import annotations

import argparse
import json
from unittest import mock

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient, CliError
from cmpnd.cli.commands import valsets
from cmpnd.cli.commands.valsets import (
    handle_create,
    handle_entries_create,
    handle_entries_delete,
    handle_entries_list,
    handle_list,
    handle_show,
)


class TestValsetsCreate:
    def test_sends_program_and_name(self, mock_client):
        mock_client.post.return_value = {"id": "vs_1"}
        args = argparse.Namespace(program="p_0123456789Ab", name="gold")
        handle_create(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/valsets", json={"program": "p_0123456789Ab", "name": "gold"})


class TestValsetsList:
    def test_passes_program_and_default_page(self, mock_client):
        mock_client.get.return_value = {"valsets": [], "total": 0}
        handle_list(mock_client, argparse.Namespace(program="p_0123456789Ab", limit=50, offset=0))
        mock_client.get.assert_called_once_with(
            "/api/v1/valsets", params={"program": "p_0123456789Ab", "limit": "50", "offset": "0"}
        )

    def test_passes_limit_and_offset(self, mock_client):
        mock_client.get.return_value = {"valsets": [], "total": 0}
        handle_list(mock_client, argparse.Namespace(program="p_0123456789Ab", limit=7, offset=14))
        mock_client.get.assert_called_once_with(
            "/api/v1/valsets", params={"program": "p_0123456789Ab", "limit": "7", "offset": "14"}
        )


class TestValsetsShow:
    def test_show_by_id(self, mock_client):
        mock_client.get.return_value = {"id": "vs_9"}
        handle_show(mock_client, argparse.Namespace(id="vs_9"))
        mock_client.get.assert_called_once_with("/api/v1/valsets/vs_9")


class TestValsetsEntries:
    def test_entries_list(self, mock_client):
        mock_client.get.return_value = {"entries": [], "total": 0}
        handle_entries_list(mock_client, argparse.Namespace(valset_id="vs_1", limit=50, offset=0))
        mock_client.get.assert_called_once_with("/api/v1/valsets/vs_1/entries", params={"limit": "50", "offset": "0"})

    def test_entries_list_passes_limit_and_offset(self, mock_client):
        mock_client.get.return_value = {"entries": [], "total": 0}
        handle_entries_list(mock_client, argparse.Namespace(valset_id="vs_1", limit=3, offset=6))
        mock_client.get.assert_called_once_with("/api/v1/valsets/vs_1/entries", params={"limit": "3", "offset": "6"})

    def test_entries_create_parses_json_and_omits_absent_source(self, mock_client):
        mock_client.post.return_value = {"id": "ve_1"}
        args = argparse.Namespace(
            valset_id="vs_1",
            inputs='{"question": "who?"}',
            expected_outputs='{"answer": "them"}',
            from_assessment=None,
        )
        handle_entries_create(mock_client, args)
        mock_client.post.assert_called_once_with(
            "/api/v1/valsets/vs_1/entries",
            json={"inputs": {"question": "who?"}, "expected_outputs": {"answer": "them"}},
        )

    def test_entries_create_from_assessment_omits_inputs(self, mock_client):
        # With a source assessment the server derives the inputs from its trace,
        # so the CLI sends from_assessment + expected_outputs and no inputs.
        mock_client.post.return_value = {"id": "ve_1"}
        args = argparse.Namespace(
            valset_id="vs_1",
            inputs=None,
            expected_outputs='{"answer": "them"}',
            from_assessment="as_9",
        )
        handle_entries_create(mock_client, args)
        mock_client.post.assert_called_once_with(
            "/api/v1/valsets/vs_1/entries",
            json={"expected_outputs": {"answer": "them"}, "from_assessment": "as_9"},
        )

    def test_entries_create_inputs_and_from_assessment_are_mutually_exclusive(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        valsets.register(sub)
        import contextlib
        import io

        with contextlib.redirect_stderr(io.StringIO()):
            # Neither source → exit 2 (the group is required).
            with pytest.raises(SystemExit):
                parser.parse_args(["valsets", "entries", "create", "vs_1", "--expected-outputs", "{}"])
            # Both sources → exit 2 (mutually exclusive).
            with pytest.raises(SystemExit):
                parser.parse_args(
                    [
                        "valsets",
                        "entries",
                        "create",
                        "vs_1",
                        "--inputs",
                        "{}",
                        "--from-assessment",
                        "as_9",
                        "--expected-outputs",
                        "{}",
                    ]
                )

    def test_entries_create_rejects_bad_json(self, mock_client):
        args = argparse.Namespace(valset_id="vs_1", inputs="{not json", expected_outputs="{}", from_assessment=None)
        with pytest.raises(CliError, match="--inputs JSON is invalid"):
            handle_entries_create(mock_client, args)
        mock_client.post.assert_not_called()

    @pytest.mark.parametrize("value", ["[]", "42", "null", '"text"'])
    def test_entries_create_rejects_non_object_json(self, mock_client, value):
        args = argparse.Namespace(
            valset_id="vs_1", inputs=value, expected_outputs='{"answer": "them"}', from_assessment=None
        )
        with pytest.raises(CliError, match="--inputs JSON must be an object"):
            handle_entries_create(mock_client, args)
        mock_client.post.assert_not_called()

    def test_entries_create_rejects_non_object_expected_outputs(self, mock_client):
        args = argparse.Namespace(
            valset_id="vs_1", inputs='{"question": "who?"}', expected_outputs="[]", from_assessment=None
        )
        with pytest.raises(CliError, match="--expected-outputs JSON must be an object"):
            handle_entries_create(mock_client, args)
        mock_client.post.assert_not_called()

    def test_entries_delete_confirms(self, mock_client):
        mock_client.delete.return_value = None
        result = handle_entries_delete(mock_client, argparse.Namespace(entry_id="ve_1"))
        mock_client.delete.assert_called_once_with("/api/v1/valsets/entries/ve_1")
        assert result == {"deleted": "ve_1"}


class TestValsetsByProgramId:
    def test_create_and_list_pass_a_program_id_unchanged(self, mock_client):
        mock_client.post.return_value = {}
        mock_client.get.return_value = {}
        parser = argparse.ArgumentParser()
        valsets.register(parser.add_subparsers(dest="resource"))
        create = parser.parse_args(["valsets", "create", "p_0123456789Ab", "--name", "gold"])
        create.func(mock_client, create)
        assert mock_client.post.call_args.kwargs["json"]["program"] == "p_0123456789Ab"
        listing = parser.parse_args(["valsets", "list", "p_0123456789Ab"])
        listing.func(mock_client, listing)
        assert mock_client.get.call_args.kwargs["params"]["program"] == "p_0123456789Ab"


class TestValsetsByProgramName:
    """A name resolves to its p_ id over the wire. A p_ id passes unchanged. A hash is only a name."""

    NAMED = {"program_id": "p_0123456789Ab", "name": "triage", "created": False, "trashed": False}

    def _serve(self, answers):
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return answers[f"{request.method} {request.url.path}"]

        real = httpx.Client
        transport = httpx.MockTransport(handle)
        return sent, mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=transport))

    def _run(self, patch, *argv: str):
        parser = argparse.ArgumentParser()
        valsets.register(parser.add_subparsers(dest="resource"))
        args = parser.parse_args(["valsets", *argv])
        with patch:
            return args.func(ApiClient(api_key="k", endpoint="http://serve.test"), args)

    def test_create_and_list_resolve_a_name_to_its_id(self):
        sent, patch = self._serve(
            {
                "GET /api/v1/programs/by-name/triage": httpx.Response(200, json=self.NAMED),
                "POST /api/v1/valsets": httpx.Response(200, json={"id": "vs_1"}),
                "GET /api/v1/valsets": httpx.Response(200, json={"valsets": []}),
            }
        )
        self._run(patch, "create", "triage", "--name", "gold")
        self._run(patch, "list", "triage")
        assert [f"{r.method} {r.url.path}" for r in sent] == [
            "GET /api/v1/programs/by-name/triage",
            "POST /api/v1/valsets",
            "GET /api/v1/programs/by-name/triage",
            "GET /api/v1/valsets",
        ]
        assert json.loads(sent[1].content) == {"program": "p_0123456789Ab", "name": "gold"}
        assert sent[3].url.params["program"] == "p_0123456789Ab"

    @pytest.mark.parametrize("verb", ["create", "list"])
    def test_a_hash_is_looked_up_as_a_name(self, verb):
        sent, patch = self._serve(
            {
                "GET /api/v1/programs/by-name/08729442d1b3a3bf": httpx.Response(404, json={"error": "no program"}),
                "GET /api/v1/programs/trash": httpx.Response(200, json={"programs": []}),
            }
        )
        with pytest.raises(CliError, match="no program in your organization is named '08729442d1b3a3bf'"):
            self._run(patch, verb, "08729442d1b3a3bf")
        assert all(r.url.path != "/api/v1/valsets" for r in sent)

    def test_an_unknown_name_fails_and_creates_nothing(self):
        sent, patch = self._serve(
            {
                "GET /api/v1/programs/by-name/nobody": httpx.Response(404, json={"error": "no program"}),
                "GET /api/v1/programs/trash": httpx.Response(200, json={"programs": []}),
            }
        )
        with pytest.raises(CliError, match="no program in your organization is named 'nobody'"):
            self._run(patch, "create", "nobody")
        assert all(r.method == "GET" for r in sent)


class TestValsetsRegistration:
    def test_subcommands_register(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        valsets.register(sub)
        group = sub.choices["valsets"]
        actions = group._subparsers._group_actions[0].choices  # type: ignore[union-attr]
        assert set(actions) == {"create", "list", "show", "entries"}
        entries = actions["entries"]._subparsers._group_actions[0].choices  # type: ignore[union-attr]
        assert set(entries) == {"list", "create", "delete"}
