"""Tests for cmpnd.cli.commands.datasets."""

from __future__ import annotations

import argparse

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
