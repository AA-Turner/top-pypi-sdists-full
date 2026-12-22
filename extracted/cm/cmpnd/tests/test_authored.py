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


def test_asset_requires_an_explicit_exact_member(tmp_path):
    source = tmp_path / "program.py"
    source.write_text("""import cmpnd, dspy
def ask(q: str) -> str:
    return q
program = cmpnd.Program("report", module=dspy.Predict("q -> answer"), lm=dspy.LM("openai/stub"),
                        routes=[cmpnd.preview.Route.get("/", cmpnd.preview.asset("index.html")),
                                cmpnd.preview.Route.post("/ask", ask)])
""")
    page = tmp_path / "index.html"
    page.write_text("<p>one</p>")
    with pytest.raises(ValueError, match="--include index.html"):
        authored.prepare_file(source)
    with pytest.raises(ValueError, match="more than once"):
        authored.prepare_file(source, includes=[page, page])
    prepared = authored.prepare_file(source, includes=[page])
    assert _manifest(prepared.bundle)["routes"] == [
        {"method": "GET", "path": "/", "asset": "index.html"},
        {"method": "POST", "path": "/ask", "callable": True, "inputs": ["q"], "required": ["q"], "durable": []},
    ]
    with zipfile.ZipFile(BytesIO(prepared.bundle)) as archive:
        assert archive.read("index.html") == page.read_bytes()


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
        "imports_cmpnd": False,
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


@pytest.mark.parametrize(
    ("source", "imports"),
    [
        (b"import dspy\nprogram = dspy.Predict('q -> a')\n", False),
        (b"import cmpnd\n", True),
        (b"import cmpnd.mcp_servers\n", True),
        (b"import cmpnd as c\n", True),
        (b"import os, cmpnd\n", True),
        (b"from cmpnd import mcp_tools\n", True),
        (b"from cmpnd.mcp_servers import credential_variable\n", True),
        (b"def build():\n    import cmpnd\n    return cmpnd\n", True),
        (b"import cmpnd_ingest\n", False),
        (b"import cmpndx\n", False),
        (b"from . import cmpnd\n", False),
        (b"# import cmpnd\ntext = 'from cmpnd import x'\n", False),
        # A file that does not parse may hold an import nobody can see, so it counts.
        (b"def broken(:\n", True),
    ],
)
def test_the_manifest_records_whether_a_python_member_imports_cmpnd(tmp_path, monkeypatch, source, imports):
    entry = tmp_path / "program.py"
    entry.write_text("import dspy\nprogram = dspy.Predict('q -> a')\n")
    helper = tmp_path / "helper.py"
    helper.write_bytes(source)
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    prepared = authored.prepare_file(entry, includes=[helper])

    assert _manifest(prepared.bundle)["imports_cmpnd"] is imports


def test_a_data_member_that_mentions_cmpnd_is_not_an_import(tmp_path, monkeypatch):
    entry = tmp_path / "program.py"
    entry.write_text("program = object()\n")
    notes = tmp_path / "notes.txt"
    notes.write_text("import cmpnd\n")
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    prepared = authored.prepare_file(entry, includes=[notes])

    assert _manifest(prepared.bundle)["imports_cmpnd"] is False


def test_a_file_deploy_states_no_state_member_even_beside_a_program_json(tmp_path, monkeypatch):
    entry = tmp_path / "program.py"
    entry.write_text("import dspy\nprogram = dspy.Predict('q -> a')\n")
    data = tmp_path / "program.json"
    data.write_text('{"a user file": true}')
    monkeypatch.setattr(authored, "_check_bundle", lambda *_args, **_kwargs: authored.ProgramFacts.minimal())

    prepared = authored.prepare_file(entry, includes=[data])

    assert "state" not in _manifest(prepared.bundle)


# ---------------------------------------------------------------------------
# One process checks the same bundle once
# ---------------------------------------------------------------------------


@pytest.fixture
def counted_checks(monkeypatch):
    """Count the import checks that would run a child, starting from an empty memo.

    These tests are about which answers the memo keeps, so the child stands in: it
    answers a program's facts, refuses a bundle whose program is not a module, and
    names a tool for one that says so. Tests elsewhere run the real child.
    """
    monkeypatch.setattr(authored, "_CHECKED", {})
    calls: list[bytes] = []

    def counting(bundle, **kwargs):
        calls.append(bundle)
        with zipfile.ZipFile(BytesIO(bundle)) as archive:
            source = archive.read("program.py")
        if b"object()" in source:
            raise authored.SourceCheckError("entrypoint 'program' must be a dspy.Module instance")
        facts = {"module_class": "Predict", "signature_name": "question -> answer"}
        if b"# names a tool" in source:
            facts["tool_references"] = [{"server_url": "https://mcp.example.test/mcp", "tool": "search"}]
        return {"facts": facts}, {}

    monkeypatch.setattr(authored, "_run_check", counting)
    return calls


def test_the_same_bundle_is_checked_once_per_process(counted_checks):
    source = b"import dspy\nprogram = dspy.Predict('question -> answer')\n"

    first = authored.prepare_stdin(source)
    second = authored.prepare_stdin(source)

    assert len(counted_checks) == 1
    assert second.bundle == first.bundle
    assert second.facts == first.facts
    assert second.facts is not first.facts


def test_the_memo_answers_only_for_the_same_bytes_endpoint_and_key(counted_checks):
    source = b"import dspy\nprogram = dspy.Predict('question -> answer')\n"

    authored.prepare_stdin(source)
    authored.prepare_stdin(source + b"# another line\n")
    authored.prepare_stdin(source, endpoint="http://127.0.0.1:9")
    authored.prepare_stdin(source, api_key="ct_key", endpoint="http://127.0.0.1:9")

    assert len(counted_checks) == 4


def test_a_bundle_that_imports_cmpnd_is_checked_every_time(counted_checks):
    """Code that imports cmpnd can read the platform, such as the tool registry, and
    what the platform answers can change between two deploys."""
    source = b"import cmpnd\nimport dspy\nprogram = dspy.Predict('question -> answer')\n"

    authored.prepare_stdin(source)
    authored.prepare_stdin(source)

    assert len(counted_checks) == 2


def test_an_answer_that_names_tools_is_checked_every_time(counted_checks):
    """The registry answered for those tools, and it can answer differently next time."""
    source = b"import dspy\nprogram = dspy.Predict('question -> answer')  # names a tool\n"

    authored.prepare_stdin(source)
    authored.prepare_stdin(source)

    assert len(counted_checks) == 2


def test_a_refused_bundle_is_checked_again(counted_checks):
    with pytest.raises(authored.SourceCheckError):
        authored.prepare_stdin(b"program = object()\n")
    with pytest.raises(authored.SourceCheckError):
        authored.prepare_stdin(b"program = object()\n")

    assert len(counted_checks) == 2
