"""Tests for cmpnd.cli.commands.assessments."""

from __future__ import annotations

import argparse
from unittest import mock

import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import assessments

PROGRAM_ID = "p_0123456789Ab"


class TestAssessmentsCreate:
    def test_minimal_up_judgement(self, mock_client):
        mock_client.post.return_value = {"id": "as_1"}
        args = argparse.Namespace(trace_id="t-1", conclusion="up", body=None, annotations=None)
        assessments.handle_create(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/assessments", json={"trace_id": "t-1", "conclusion": "up"})

    def test_span_annotations_map_to_the_wire_kind(self, mock_client):
        mock_client.post.return_value = {"id": "as_1"}
        args = argparse.Namespace(
            trace_id="t-1",
            conclusion="down",
            body="the office is wrong",
            annotations=[["span", "span-a", "dropped the district"], ["span", "span-b", "mislabeled it"]],
        )
        assessments.handle_create(mock_client, args)
        mock_client.post.assert_called_once_with(
            "/api/v1/assessments",
            json={
                "trace_id": "t-1",
                "conclusion": "down",
                "body": "the office is wrong",
                "annotations": [
                    {"kind": "span", "ref": "span-a", "note": "dropped the district"},
                    {"kind": "span", "ref": "span-b", "note": "mislabeled it"},
                ],
            },
        )

    def test_output_kind_passes_through_to_the_wire(self, mock_client):
        mock_client.post.return_value = {"id": "as_1"}
        args = argparse.Namespace(
            trace_id="t-1",
            conclusion="up",
            body=None,
            annotations=[["output", "/trends/2", "the third trend"]],
        )
        assessments.handle_create(mock_client, args)
        mock_client.post.assert_called_once_with(
            "/api/v1/assessments",
            json={
                "trace_id": "t-1",
                "conclusion": "up",
                "annotations": [
                    {"kind": "output", "ref": "/trends/2", "note": "the third trend"},
                ],
            },
        )

    def test_interleaved_kinds_keep_author_order(self, mock_client):
        mock_client.post.return_value = {"id": "as_1"}
        args = argparse.Namespace(
            trace_id="t-1",
            conclusion="neutral",
            body=None,
            annotations=[
                ["span", "span-a", "first"],
                ["output", "/trends/2", "second"],
                ["span", "span-b", "third"],
            ],
        )
        assessments.handle_create(mock_client, args)
        posted = mock_client.post.call_args.kwargs["json"]["annotations"]
        assert posted == [
            {"kind": "span", "ref": "span-a", "note": "first"},
            {"kind": "output", "ref": "/trends/2", "note": "second"},
            {"kind": "span", "ref": "span-b", "note": "third"},
        ]

    def test_invalid_kind_token_raises_a_cli_error(self, mock_client):
        args = argparse.Namespace(
            trace_id="t-1",
            conclusion="neutral",
            body=None,
            annotations=[["bogus", "span-a", "note"]],
        )
        with pytest.raises(api_client.CliError):
            assessments.handle_create(mock_client, args)
        mock_client.post.assert_not_called()


class TestAssessmentsList:
    def test_passes_program_and_default_page(self, mock_client):
        mock_client.get.return_value = {"assessments": [], "total": 0}
        args = argparse.Namespace(program=PROGRAM_ID, trace_id=None, limit=50, offset=0)
        assessments.handle_list(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/assessments", params={"program": PROGRAM_ID, "limit": "50", "offset": "0"}
        )

    def test_passes_limit_and_offset(self, mock_client):
        mock_client.get.return_value = {"assessments": [], "total": 0}
        args = argparse.Namespace(program=PROGRAM_ID, trace_id=None, limit=5, offset=10)
        assessments.handle_list(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/assessments", params={"program": PROGRAM_ID, "limit": "5", "offset": "10"}
        )

    def test_a_name_resolves_to_its_id(self, mock_client):
        mock_client.get.side_effect = [
            {"program_id": PROGRAM_ID, "name": "triage", "created": False, "trashed": False},
            {"assessments": [], "total": 0},
        ]
        args = argparse.Namespace(program="triage", trace_id=None, limit=50, offset=0)
        assessments.handle_list(mock_client, args)
        assert mock_client.get.call_args_list == [
            mock.call("/api/v1/programs/by-name/triage"),
            mock.call("/api/v1/assessments", params={"program": PROGRAM_ID, "limit": "50", "offset": "0"}),
        ]

    def test_a_hash_is_looked_up_as_a_name(self, mock_client):
        def answer(path, params=None):
            if path == "/api/v1/programs/trash":
                return {"programs": []}
            raise api_client.CliError("no program", status_code=404)

        mock_client.get.side_effect = answer
        args = argparse.Namespace(program="08729442d1b3a3bf", trace_id=None, limit=50, offset=0)
        with pytest.raises(api_client.CliError, match="no program in your organization is named '08729442d1b3a3bf'"):
            assessments.handle_list(mock_client, args)
        assert all(c.args[0] != "/api/v1/assessments" for c in mock_client.get.call_args_list)

    def test_trace_filter_sends_trace_id_not_program(self, mock_client):
        mock_client.get.return_value = {"assessments": [], "total": 0}
        args = argparse.Namespace(program=None, trace_id="t-42", limit=50, offset=0)
        assessments.handle_list(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/assessments", params={"trace_id": "t-42", "limit": "50", "offset": "0"}
        )


class TestAssessmentsShow:
    def test_show_by_id(self, mock_client):
        mock_client.get.return_value = {"id": "as_9"}
        args = argparse.Namespace(id="as_9")
        assessments.handle_show(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/assessments/as_9")


class TestAssessmentsDelete:
    def test_delete_by_id(self, mock_client):
        mock_client.delete.return_value = None
        args = argparse.Namespace(id="as_9")
        result = assessments.handle_delete(mock_client, args)
        mock_client.delete.assert_called_once_with("/api/v1/assessments/as_9")
        assert result == {"deleted": "as_9"}


class TestAssessmentsRegistration:
    def test_subcommands_register(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        assessments.register(sub)
        group = sub.choices["assessments"]
        actions = group._subparsers._group_actions[0].choices  # type: ignore[union-attr]
        assert set(actions) == {"create", "list", "show", "delete"}

    def test_list_accepts_program_positional_or_trace_flag(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        assessments.register(sub)
        by_program = parser.parse_args(["assessments", "list", "triage"])
        assert by_program.program == "triage" and by_program.trace_id is None
        by_trace = parser.parse_args(["assessments", "list", "--trace", "t-1"])
        assert by_trace.trace_id == "t-1" and by_trace.program is None

    def test_list_passes_a_program_id_unchanged(self, mock_client):
        mock_client.get.return_value = {}
        parser = argparse.ArgumentParser()
        assessments.register(parser.add_subparsers(dest="resource"))
        args = parser.parse_args(["assessments", "list", "p_0123456789Ab"])
        args.func(mock_client, args)
        assert mock_client.get.call_args.kwargs["params"]["program"] == "p_0123456789Ab"

    def test_list_rejects_both_program_and_trace(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        assessments.register(sub)
        with pytest.raises(SystemExit):
            parser.parse_args(["assessments", "list", "triage", "--trace", "t-1"])

    def test_list_requires_a_scope(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        assessments.register(sub)
        with pytest.raises(SystemExit):
            parser.parse_args(["assessments", "list"])

    def test_conclusion_defaults_to_neutral(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        assessments.register(sub)
        # No conclusion flag → neutral, neither affirming nor disputing.
        args = parser.parse_args(["assessments", "create", "t-1"])
        assert args.conclusion == "neutral"

    def test_conclusion_flags_still_win(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        assessments.register(sub)
        assert parser.parse_args(["assessments", "create", "t-1", "--down"]).conclusion == "down"

    def test_annotate_appends_kind_ref_note_triples_in_order(self):
        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="resource")
        assessments.register(sub)
        args = parser.parse_args(
            [
                "assessments",
                "create",
                "t-1",
                "--annotate",
                "span",
                "span-a",
                "note a",
                "--annotate",
                "output",
                "/trends/2",
                "note b",
            ]
        )
        assert args.annotations == [
            ["span", "span-a", "note a"],
            ["output", "/trends/2", "note b"],
        ]
