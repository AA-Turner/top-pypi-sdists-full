from __future__ import annotations

import json
import subprocess
import zipfile
from io import BytesIO
from unittest import mock

import pytest

from cmpnd import authored


def _manifest(bundle: bytes) -> dict[str, object]:
    with zipfile.ZipFile(BytesIO(bundle)) as archive:
        return json.loads(archive.read("manifest.json"))


def test_file_bundle_preserves_authored_bytes_and_names_every_member(tmp_path, monkeypatch):
    source = tmp_path / "program.py"
    helper = tmp_path / "support" / "prompt.txt"
    helper.parent.mkdir()
    source_bytes = b"import dspy\r\nprogram = dspy.Predict('question -> answer')\r\n"
    source.write_bytes(source_bytes)
    helper.write_bytes(b"keep these bytes\n")
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    prepared = authored.prepare_file(source, includes=[helper.parent], entrypoint="program")

    with zipfile.ZipFile(BytesIO(prepared.bundle)) as archive:
        assert archive.read("program.py") == source_bytes
        assert archive.read("support/prompt.txt") == b"keep these bytes\n"
        assert sorted(archive.namelist()) == ["manifest.json", "program.py", "support/prompt.txt"]
    assert _manifest(prepared.bundle) == {
        "authored": True,
        "dependency_versions": prepared.dependency_versions,
        "entrypoint": "program",
        "members": ["manifest.json", "program.py", "support/prompt.txt"],
        "program": "program.py",
        "source_format": "authored",
    }


def test_source_root_makes_the_program_path_archive_relative(tmp_path, monkeypatch):
    root = tmp_path / "project"
    source = root / "pkg" / "program.py"
    source.parent.mkdir(parents=True)
    source.write_text("program = object()\n")
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    prepared = authored.prepare_file(source, source_root=root)

    assert _manifest(prepared.bundle)["program"] == "pkg/program.py"


@pytest.mark.parametrize("kind", ["outside", "symlink"])
def test_bundle_refuses_members_that_do_not_belong_to_the_authored_tree(tmp_path, monkeypatch, kind):
    root = tmp_path / "project"
    root.mkdir()
    source = root / "program.py"
    source.write_text("program = object()\n")
    outside = tmp_path / "outside.py"
    outside.write_text("secret = True\n")
    include = outside
    if kind == "symlink":
        include = root / "linked.py"
        include.symlink_to(outside)
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    with pytest.raises(ValueError, match="outside|symbolic link"):
        authored.prepare_file(source, source_root=root, includes=[include])


def test_stdin_is_one_authored_program_member(monkeypatch):
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    prepared = authored.prepare_stdin(b"program = object()\n")

    with zipfile.ZipFile(BytesIO(prepared.bundle)) as archive:
        assert archive.namelist() == ["manifest.json", "program.py"]
        assert archive.read("program.py") == b"program = object()\n"


def test_wasm_optimize_fixture_declares_its_outer_interface():
    """The hosted worker fixture's explicit outer signature, rather than its
    internal child predictor, states the inputs its deployment accepts."""
    pytest.importorskip("dspy")
    from tests.real_models.test_optimize_loop_wasm import STUDENT, _authored_program_source

    prepared = authored.prepare_stdin(_authored_program_source())

    assert prepared.facts.signature_name == "email_body -> committee"
    assert prepared.facts.input_fields == ["email_body"]
    assert prepared.facts.output_fields == ["committee"]
    assert prepared.facts.model == STUDENT


def test_bundle_pins_tools_without_importing_the_program_twice(monkeypatch):
    facts = authored.ProgramFacts(
        tool_declarations=[
            {
                "server_url": "https://mcp.example.test/mcp",
                "name": "search",
                "schema_hash": "sha256:first",
                "input_schema": {"type": "object"},
                "description": "Search.",
                "parameters": [],
            }
        ]
    )
    check = mock.Mock(return_value=facts)
    monkeypatch.setattr(authored, "_check_bundle", check)

    prepared = authored.prepare_stdin(b"program = object()\n")

    assert prepared.facts is facts
    assert _manifest(prepared.bundle)["tools"] == facts.tool_declarations
    check.assert_called_once()


def test_deploy_body_omits_trace_limits_and_sends_no_hash():
    assert authored.ProgramFacts.minimal().deploy_body() == {}
    assert "program_signature_hash" not in authored.ProgramFacts(module_class="Predict").deploy_body()


def test_deploy_body_preserves_empty_signature_field_lists():
    body = authored.ProgramFacts(
        signature_name="question -> answer",
        input_fields=[],
        output_fields=[],
        input_field_types=[],
        output_field_types=[],
    ).deploy_body()

    assert body["input_fields"] == []
    assert body["output_fields"] == []
    assert body["input_field_types"] == []
    assert body["output_field_types"] == []


def test_import_timeout_can_be_raised_and_names_its_setting(monkeypatch):
    monkeypatch.setenv("CMPND_AUTHORED_IMPORT_TIMEOUT_SECONDS", "75")

    def timeout(*_args, **kwargs):
        assert kwargs["timeout"] == 75
        raise subprocess.TimeoutExpired("checker", kwargs["timeout"])

    monkeypatch.setattr(authored.subprocess, "run", timeout)

    with pytest.raises(
        authored.SourceCheckError,
        match=r"75s.*CMPND_AUTHORED_IMPORT_TIMEOUT_SECONDS",
    ):
        authored.prepare_stdin(b"program = object()\n")


def test_bundle_limit_counts_the_manifest_and_authored_members(monkeypatch):
    monkeypatch.setattr(authored, "_MAX_BUNDLE_BYTES", 128)
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    with pytest.raises(ValueError, match=r"\d+ bytes uncompressed; the limit is 128 bytes"):
        authored.prepare_stdin(b"program = object()\n")


def test_import_check_reports_an_actionable_entrypoint_failure(tmp_path):
    pytest.importorskip("dspy")
    source = tmp_path / "program.py"
    source.write_text("import dspy\nother = dspy.Predict('question -> answer')\n")

    with pytest.raises(authored.SourceCheckError, match="entrypoint.*program"):
        authored.prepare_file(source, api_key="test-key", endpoint="https://example.test")


def test_import_check_names_include_for_a_missing_sibling(tmp_path):
    pytest.importorskip("dspy")
    source = tmp_path / "program.py"
    source.write_text("from sibling import program\n")

    with pytest.raises(authored.SourceCheckError, match=r"sibling.*--include"):
        authored.prepare_file(source, api_key="test-key", endpoint="https://example.test")


def test_import_check_explains_why_module_scope_environment_reads_fail():
    pytest.importorskip("dspy")

    with pytest.raises(authored.SourceCheckError, match=r"without your environment.*module scope"):
        authored.prepare_stdin(
            "import os\nos.environ['AUTHOR_ONLY_SECRET']\n",
            api_key="test-key",
            endpoint="https://example.test",
        )


def test_import_check_honors_authored_trace_limits_without_an_environment_key():
    pytest.importorskip("dspy")

    prepared = authored.prepare_stdin(
        """
import cmpnd
import dspy

cmpnd.configure(max_input_size=123, max_output_size=456)
program = dspy.Predict("question -> answer")
""",
        api_key="test-key",
        endpoint="https://example.test",
    )

    assert prepared.facts.max_input_size == 123
    assert prepared.facts.max_output_size == 456


def test_import_check_leaves_unconfigured_trace_limits_unknown():
    pytest.importorskip("dspy")

    prepared = authored.prepare_stdin(
        "import dspy\nprogram = dspy.Predict('question -> answer')\n",
        api_key="test-key",
        endpoint="https://example.test",
    )

    assert prepared.facts.max_input_size is None
    assert prepared.facts.max_output_size is None
