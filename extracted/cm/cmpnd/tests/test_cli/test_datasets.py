"""Tests for cmpnd.cli.commands.datasets."""

from __future__ import annotations

import argparse
from unittest import mock

import httpx
import pytest

from cmpnd.cli.api_client import ApiClient, CliError
from cmpnd.cli.commands import datasets
from cmpnd.cli.commands.datasets import (
    handle_create,
    handle_delete,
    handle_examples_list,
    handle_list,
    handle_show,
)


class TestDatasetsList:
    def test_default_params(self, mock_client):
        mock_client.get.return_value = {"datasets": []}
        args = argparse.Namespace(limit=50, offset=0)
        handle_list(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets", params={"limit": "50", "offset": "0"})

    def test_offset_passthrough(self, mock_client):
        mock_client.get.return_value = {"datasets": []}
        args = argparse.Namespace(limit=25, offset=7)
        handle_list(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets", params={"limit": "25", "offset": "7"})


class TestDatasetsShow:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"id": 1, "name": "test"}
        args = argparse.Namespace(id="1")
        handle_show(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets/1")

    def test_include_passes_the_named_sections(self, mock_client):
        mock_client.get.return_value = {"id": "d1"}
        args = _parse(["datasets", "show", "d1", "--include", "usages", "--include", "compatible_datasets"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets/d1", params={"include": "usages,compatible_datasets"})

    def test_include_takes_a_comma_separated_list(self, mock_client):
        mock_client.get.return_value = {"id": "d1"}
        args = _parse(["datasets", "show", "d1", "--include", "usages,compatible_datasets"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets/d1", params={"include": "usages,compatible_datasets"})

    def test_include_refuses_an_unknown_section_before_the_request(self, mock_client):
        with pytest.raises(SystemExit):
            _parse(["datasets", "show", "d1", "--include", "examples"])
        mock_client.get.assert_not_called()

    def test_the_help_names_the_sections(self, capsys):
        with pytest.raises(SystemExit):
            _parse(["datasets", "show", "--help"])
        out = capsys.readouterr().out
        assert "usages" in out and "compatible_datasets" in out


class TestDatasetsCreate:
    def test_name_only_sends_just_the_name(self, mock_client):
        mock_client.post.return_value = {"id": "d1"}
        args = argparse.Namespace(name="qa", description=None, inputs=None, outputs=None, dataset_hash=None)
        handle_create(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/datasets", json={"name": "qa"})

    def test_full_payload_uses_the_wire_field_names(self, mock_client):
        mock_client.post.return_value = {"id": "d1"}
        args = argparse.Namespace(
            name="qa",
            description="questions",
            inputs=["question"],
            outputs=["answer", "reasoning"],
            dataset_hash="abc123",
        )
        handle_create(mock_client, args)
        mock_client.post.assert_called_once_with(
            "/api/v1/datasets",
            json={
                "name": "qa",
                "description": "questions",
                "input_fields": ["question"],
                "output_fields": ["answer", "reasoning"],
                "dataset_hash": "abc123",
            },
        )


class TestDatasetsDelete:
    def test_calls_delete_and_confirms(self, mock_client):
        # The route answers 204, so the client returns None; a bare `null` is
        # not a useful thing to print at someone who just deleted a dataset.
        mock_client.delete.return_value = None
        args = argparse.Namespace(id="d1")
        assert handle_delete(mock_client, args) == {"deleted": "d1"}
        mock_client.delete.assert_called_once_with("/api/v1/datasets/d1")


class TestDatasetsExamplesList:
    def test_default_params(self, mock_client):
        mock_client.get.return_value = {"examples": []}
        args = argparse.Namespace(id="d1", limit=100, offset=0, version=None)
        handle_examples_list(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets/d1/examples", params={"limit": "100", "offset": "0"})

    def test_version_is_passed_through(self, mock_client):
        mock_client.get.return_value = {"examples": []}
        args = argparse.Namespace(id="d1", limit=10, offset=20, version=3)
        handle_examples_list(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/datasets/d1/examples", params={"limit": "10", "offset": "20", "version": "3"}
        )


class TestDatasetAppendWaitsForVersioning:
    """Appending examples stays out of the CLI until versioning is settled.

    The route lands new rows inside the dataset's CURRENT version rather than
    bumping it, so the content changes while the recorded hash — the key eval
    runs are grouped and compared by — keeps describing what used to be there.
    A caller cannot see the hash go stale, and the loader the SDK uses serves
    the changed set under it.

    Pinned because the route is an ordinary-looking POST beside a read that
    does ship, which is exactly what invites someone to add the other half.
    """

    def test_append_is_not_registered(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers()
        datasets.register(sub)
        group = sub.choices["datasets"]._subparsers._group_actions[0]  # pyright: ignore[reportOptionalMemberAccess]
        examples = group.choices["examples"]._subparsers._group_actions[0]  # pyright: ignore[reportOptionalMemberAccess]
        assert "list" in examples.choices
        assert "create" not in examples.choices, (
            "`cmpnd datasets examples create` was added. Appending invalidates the "
            "dataset's hash without bumping its version — settle that before reversing this."
        )


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers()
    datasets.register(sub)
    return parser.parse_args(argv)


class TestDatasetSuggestions:
    """An agent reviews and settles merge suggestions without a browser."""

    def test_the_bare_group_lists_the_pending_suggestions(self, mock_client):
        mock_client.get.return_value = {"suggestions": []}
        args = _parse(["datasets", "suggestions"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets/suggestions")

    def test_list_lists_the_pending_suggestions(self, mock_client):
        mock_client.get.return_value = {"suggestions": []}
        args = _parse(["datasets", "suggestions", "list"])
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/datasets/suggestions")

    def test_accept_posts_to_the_suggestions_accept_route(self, mock_client):
        mock_client.post.return_value = {"suggestion_id": "dls_1", "status": "accepted", "target_dataset_id": "ds_2"}
        args = _parse(["datasets", "suggestions", "accept", "dls_1"])
        assert args.func(mock_client, args)["target_dataset_id"] == "ds_2"
        mock_client.post.assert_called_once_with("/api/v1/datasets/suggestions/dls_1/accept")

    def test_dismiss_posts_to_the_suggestions_dismiss_route(self, mock_client):
        mock_client.post.return_value = {"suggestion_id": "dls_1", "status": "dismissed"}
        args = _parse(["datasets", "suggestions", "dismiss", "dls_1"])
        args.func(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/datasets/suggestions/dls_1/dismiss")


class TestDatasetSuggestionsOnTheWire:
    """What `accept` sends, and how a refusal reaches the agent, over a real client."""

    def _over_the_wire(self, answer: httpx.Response):
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return answer

        real = httpx.Client
        return sent, mock.patch(
            "httpx.Client",
            lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)),
        )

    def test_accept_sends_a_bodyless_post(self):
        client = ApiClient(api_key="test-key", endpoint="http://localhost:3000")
        sent, transport = self._over_the_wire(
            httpx.Response(200, json={"suggestion_id": "dls_1", "status": "accepted", "target_dataset_id": "ds_2"})
        )
        args = _parse(["datasets", "suggestions", "accept", "dls_1"])
        with transport:
            outcome = args.func(client, args)
        assert outcome == {"suggestion_id": "dls_1", "status": "accepted", "target_dataset_id": "ds_2"}
        assert sent[0].method == "POST"
        assert sent[0].url.path == "/api/v1/datasets/suggestions/dls_1/accept"
        assert sent[0].content == b""

    def test_an_unknown_suggestion_names_the_list_command(self):
        client = ApiClient(api_key="test-key", endpoint="http://localhost:3000")
        _, transport = self._over_the_wire(
            httpx.Response(
                404,
                json={
                    "error": "No pending dataset suggestion dls_gone. It may be settled already; "
                    "list the pending ones with `cmpnd datasets suggestions`.",
                    "error_code": "dataset_suggestion_not_found",
                    "suggestion_id": "dls_gone",
                    "remedy": {"steps": [{"kind": "command", "command": "cmpnd datasets suggestions"}]},
                },
            )
        )
        args = _parse(["datasets", "suggestions", "dismiss", "dls_gone"])
        with transport, pytest.raises(CliError, match="cmpnd datasets suggestions"):
            args.func(client, args)
