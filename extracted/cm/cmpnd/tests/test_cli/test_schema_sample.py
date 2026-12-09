"""Tests for `cmpnd schema` and `cmpnd sample` — the discovery verbs that tell
an agent what a program takes and give it one valid example input."""

from __future__ import annotations

import argparse
import json
from typing import Any

import pytest

from cmpnd.cli.api_client import CliError
from cmpnd.cli.commands import top
from tests._deployment_signature_helpers import available_signature, forward_derived_metadata, known_metadata

# A full-length id so _resolve_id passes it through without hitting the network.
DID = "d_0123456789abcdef0123456789abcdef"

# A deployment belongs to a program, and its record names the program by id.
PROGRAM_ID = "p_0123456789Ab"


def _args(**over):
    base = dict(id=DID, json=False)
    base.update(over)
    return argparse.Namespace(**base)


class TestSchema:
    def test_unknown_interface_gives_the_same_remedy_as_inspect(self, mock_client):
        metadata = known_metadata()
        metadata["interface"] = {
            "status": "unknown",
            "provenance": "inspected",
            "reason": "public_interface_not_declared",
        }
        detail = "Deploy the program again with named forward() parameters"
        mock_client.get.side_effect = [
            available_signature(DID, metadata=metadata),
            {"interface": {"status": "unknown", "reason": "public_interface_not_declared", "detail": detail}},
        ]
        with pytest.raises(CliError, match="Deploy the program again"):
            top.cmd_schema(mock_client, _args())

    def test_json_lists_fields(self, mock_client, capsys):
        metadata = known_metadata(
            inputs=[
                {"name": "question", "annotation": "str", "schema": {"type": "string"}},
                {
                    "name": "context",
                    "annotation": "list[Passage]",
                    "schema": {"type": "array", "items": {"$ref": "#/$defs/Passage"}},
                },
            ]
        )
        passage = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}
        metadata["interface"]["definitions"] = {"Passage": passage}
        mock_client.get.return_value = available_signature(DID, metadata=metadata)
        top.cmd_schema(mock_client, _args(json=True))
        out = json.loads(capsys.readouterr().out)
        assert out["input_fields"] == ["question", "context"]
        assert out["output_fields"] == ["answer"]
        assert out["input_field_details"][1]["annotation"] == "list[Passage]"
        assert out["input_field_details"][1]["schema"] == {"type": "array", "items": {"$ref": "#/$defs/Passage"}}
        assert out["definitions"] == {"Passage": passage}
        assert out["metadata"]["artifact"]["source_digest"] == "a" * 64
        mock_client.get.assert_called_once_with(f"/api/v1/deployments/{DID}/signature")

    def test_human_shows_fields_and_run_hint(self, mock_client, capsys):
        metadata = known_metadata(
            inputs=[
                {"name": "question", "annotation": "str", "schema": {"type": "string"}},
                {"name": "context", "annotation": "list[Passage]", "schema": {}, "required": False},
            ]
        )
        mock_client.get.return_value = available_signature(DID, metadata=metadata)
        top.cmd_schema(mock_client, _args())
        out = capsys.readouterr().out
        assert "Inputs:   question: str, context: list[Passage] (optional)" in out
        assert "Outputs:  answer: str" in out
        assert "cmpnd run" in out  # invocation hint

    def test_unavailable_metadata_errors_with_the_server_reason(self, mock_client):
        mock_client.get.return_value = {
            "status": "unavailable",
            "deployment_id": DID,
            "litellm_model": None,
            "reason": "artifact_unavailable",
        }
        with pytest.raises(CliError, match="artifact unavailable"):
            top.cmd_schema(mock_client, _args())

    def test_unknown_interface_errors_instead_of_rendering_known_empty(self, mock_client):
        metadata = known_metadata()
        metadata["interface"] = {
            "status": "unknown",
            "provenance": "preserved",
            "reason": "code_changed",
        }
        mock_client.get.return_value = available_signature(DID, metadata=metadata)
        with pytest.raises(CliError, match="code changed") as exc_info:
            top.cmd_schema(mock_client, _args())
        assert exc_info.value.exit_code != 0

    def test_known_empty_interface_keeps_empty_names_lists(self, mock_client, capsys):
        metadata = known_metadata(inputs=[])
        metadata["interface"]["outputs"] = []
        mock_client.get.return_value = available_signature(DID, metadata=metadata)

        top.cmd_schema(mock_client, _args(json=True))

        out = json.loads(capsys.readouterr().out)
        assert out["interface_status"] == "known"
        assert out["input_fields"] == []
        assert out["output_fields"] == []

    def test_open_outputs_and_optional_inputs_are_shown_as_such(self, mock_client, capsys):
        """A composed module's interface read from forward(): optional inputs and open outputs."""
        mock_client.get.return_value = available_signature(DID, metadata=forward_derived_metadata())

        top.cmd_schema(mock_client, _args(json=True))
        out = json.loads(capsys.readouterr().out)
        assert out["input_fields"] == ["mode", "today", "message", "customer_email", "order_id"]
        assert out["optional_input_fields"] == ["customer_email", "order_id"]
        assert out["outputs_open"] is True
        assert out["output_fields"] is None

        top.cmd_schema(mock_client, _args())
        human = capsys.readouterr().out
        assert "customer_email: Any (optional)" in human
        assert "Outputs:  open" in human
        # The invocation hint sends only what a caller must.
        assert '"order_id"' not in human
        assert '"message"' in human

    def test_old_server_404_stays_an_explicit_unsupported_read(self, mock_client):
        mock_client.get.side_effect = CliError("route not found", status_code=404)

        with pytest.raises(CliError, match="route not found"):
            top.cmd_schema(mock_client, _args())

        mock_client.get.assert_called_once_with(f"/api/v1/deployments/{DID}/signature")


class TestSample:
    def _resp(self, inputs: Any = None):
        return [
            {"program_name": "RAG", "program_id": PROGRAM_ID, "program_signature_hash": "ffffffffffffcfc7"},
            {"program_id": PROGRAM_ID, "trace_id": "t_1", "inputs": inputs or {"question": "hi"}},
        ]

    def test_json_envelope(self, mock_client, capsys):
        mock_client.get.side_effect = self._resp()
        top.cmd_sample(mock_client, _args(json=True))
        out = json.loads(capsys.readouterr().out)
        assert out["input"] == {"question": "hi"}
        assert out["source_trace_id"] == "t_1"
        assert mock_client.get.call_args_list[1].args[0] == f"/api/v1/signatures/{PROGRAM_ID}/sample"

    def test_an_input_past_64_kib_comes_back_whole(self, mock_client, capsys):
        # The examples list cuts a value past 64 KiB to a preview; the sample
        # route answers it whole, so `cmpnd run` gets every field.
        large = {"question": "x" * (40 << 10), "context": "y" * (40 << 10)}
        mock_client.get.side_effect = self._resp(large)
        top.cmd_sample(mock_client, _args())
        assert json.loads(capsys.readouterr().out) == large

    def test_a_deployment_without_a_program_id_is_refused_without_a_hash_read(self, mock_client):
        mock_client.get.return_value = {"program_name": "RAG", "program_signature_hash": "ffffffffffffcfc7"}
        with pytest.raises(CliError, match="sends no program id.*Upgrade the server"):
            top.cmd_sample(mock_client, _args())
        # The CLI never reads examples by signature hash.
        assert mock_client.get.call_count == 1

    def test_default_prints_input_on_stdout_source_on_stderr(self, mock_client, capsys):
        mock_client.get.side_effect = self._resp()
        top.cmd_sample(mock_client, _args())
        cap = capsys.readouterr()
        # stdout is exactly the input object, so it pipes into `cmpnd run`.
        assert json.loads(cap.out) == {"question": "hi"}
        assert "t_1" in cap.err

    def test_empty_teaches_on_stderr_not_stdout(self, mock_client, capsys):
        mock_client.get.side_effect = [
            {"program_name": "RAG", "program_id": PROGRAM_ID},
            {"program_id": PROGRAM_ID, "trace_id": None, "inputs": None},
        ]
        top.cmd_sample(mock_client, _args())
        cap = capsys.readouterr()
        assert cap.out.strip() == ""
        assert "no recorded inputs" in cap.err
