"""Tests for the skill's tools_block.py against a fake `cmpnd` that answers from canned JSON.

The script ships in the skill bundle as a standalone PEP 723 script, so the test loads it from its path.
"""

import importlib.util
import json
import pathlib
import sys
import textwrap

import pytest

SCRIPT = pathlib.Path(__file__).parents[1] / "cmpnd" / "skill_bundle" / "scripts" / "tools_block.py"
_spec = importlib.util.spec_from_file_location("skill_tools_block", SCRIPT)
assert _spec is not None and _spec.loader is not None
tools_block = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tools_block)

DESCRIPTION = "Routes a ticket to a team."

DEPLOYMENTS = [
    # newest first, as `cmpnd ps` answers
    {
        "deployment_id": "d_new",
        "program_id": "p_triage",
        "created_at": "2026-10-28T10:00:00Z",
        "litellm_model": "openai/gpt-5-mini",
        "metadata": {"description": DESCRIPTION, "note": "v3"},
    },
    {
        # a result of an older release, which made each result a program of its own
        "deployment_id": "d_result",
        "program_id": "p_result",
        "created_at": "2026-10-27T10:00:00Z",
        "litellm_model": "openai/gpt-5-mini",
        "metadata": {},
    },
    {
        # a hosted optimization's result: a version of support-triage with no metadata
        "deployment_id": "d_opt",
        "program_id": "p_triage",
        "created_at": "2026-10-25T10:00:00Z",
        "litellm_model": "openai/gpt-5-mini",
        "metadata": {},
    },
    {
        "deployment_id": "d_old",
        "program_id": "p_triage",
        "created_at": "2026-10-20T10:00:00Z",
        "litellm_model": "openai/gpt-5-mini",
        "metadata": {"program_name": "support-triage", "description": "Routes a ticket (old wording).", "note": "v1"},
    },
    {
        "deployment_id": "d_quiet",
        "created_at": "2026-10-19T10:00:00Z",
        "litellm_model": "openai/gpt-4o-mini",
        "metadata": {"program_name": "draft-thing"},
    },
    {
        "deployment_id": "d_bare",
        "created_at": "2026-10-18T10:00:00Z",
        "litellm_model": "openai/gpt-4o-mini",
        "metadata": {},
    },
]
PROGRAMS = [
    {"program_id": "p_triage", "name": "support-triage"},
    {"program_id": "p_result", "name": "Predict-17e1f4089a24"},
    {"program_id": "p_unnamed", "name": None},
]
TAGS = {
    "p_triage": [
        {"name": "main", "deployment_id": "d_new", "is_default": True},
        {"name": "canary", "deployment_id": "d_opt", "is_default": False},
    ],
    "p_result": [{"name": "main", "deployment_id": "d_result", "is_default": True}],
}
SCHEMAS = {
    d["deployment_id"]: {"module_class": "Triage", "input_fields": ["ticket"], "output_fields": ["team", "summary"]}
    for d in DEPLOYMENTS
}

FAKE = textwrap.dedent("""
    import json, sys
    data = json.load(open(sys.argv[1]))
    args = sys.argv[2:]
    if args[0] == "ps":
        offset = int(args[args.index("--offset") + 1]); limit = int(args[args.index("--limit") + 1])
        rows = data["deployments"][offset:offset + limit]
        print(json.dumps({"deployments": rows, "has_more": offset + limit < len(data["deployments"])}))
    elif args[:2] == ["programs", "list"]:
        if data.get("programs_fail"):
            sys.exit("not found")
        offset = int(args[args.index("--offset") + 1]); limit = int(args[args.index("--limit") + 1])
        rows = data["programs"][offset:offset + limit]
        print(json.dumps({"programs": rows, "total": len(data["programs"]), "limit": limit, "offset": offset}))
    elif args[:2] == ["programs", "tags"]:
        if data.get("tags_fail"):
            sys.exit("this server predates versions")
        print(json.dumps({"program_id": args[2], "tags": data["tags"].get(args[2], [])}))
    elif args[0] == "schema":
        print(json.dumps(data["schemas"][args[1]]))
    else:
        sys.exit(2)
""")


@pytest.fixture
def project(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    data = {"deployments": DEPLOYMENTS, "schemas": SCHEMAS, "programs": PROGRAMS, "tags": TAGS}
    (tmp_path / "data.json").write_text(json.dumps(data))
    (tmp_path / "fake_cmpnd.py").write_text(FAKE)
    monkeypatch.setenv("CMPND_BIN", f"{sys.executable} {tmp_path / 'fake_cmpnd.py'} {tmp_path / 'data.json'}")
    monkeypatch.setattr(tools_block, "PAGE", 2)  # force paging
    monkeypatch.chdir(tmp_path)
    return tmp_path


def edit_data(project: pathlib.Path, **changes: object) -> None:
    data = json.loads((project / "data.json").read_text())
    data.update(changes)
    (project / "data.json").write_text(json.dumps(data))


def run(*argv: str) -> None:
    assert tools_block.main(list(argv)) == 0


def described_part(project: pathlib.Path) -> str:
    text = (project / "CLAUDE.md").read_text()
    return text[: text.index("### Not described")] if "### Not described" in text else text


def test_default_tag_is_current_and_runs_by_name(project):
    run()
    text = (project / "CLAUDE.md").read_text()
    assert "### support-triage" in text
    assert "- Deployment: `d_new` (default tag `main`)" in text
    assert "d_old" not in text and "d_opt" not in text
    assert DESCRIPTION in text
    assert 'cmpnd run support-triage \'{"ticket": "..."}\' --json' in text
    assert "metadata" not in text and "CMPND_CLI_DEV" not in text


def test_a_promoted_result_takes_the_programs_description(project):
    tags = dict(TAGS, p_triage=[{"name": "main", "deployment_id": "d_opt", "is_default": True}])
    edit_data(project, tags=tags)
    run()
    head = described_part(project)
    assert "- Deployment: `d_opt` (default tag `main`)" in head
    assert DESCRIPTION in head
    assert "cmpnd run support-triage '" in head


def test_undescribed_and_unlabeled_are_listed_separately(project):
    run()
    text = (project / "CLAUDE.md").read_text()
    section = text[text.index("### Not described") :]
    assert "**draft-thing**" in section  # named only in deploy metadata
    assert "**Predict-17e1f4089a24**" in section  # an older release's result, under its generated name
    assert "`d_bare`: Triage" in section  # no program at all
    assert "### draft-thing" not in text


def test_platform_name_wins_over_metadata(project):
    programs = [dict(PROGRAMS[0], name="ticket-router"), *PROGRAMS[1:]]  # renamed on Cmpnd
    edit_data(project, programs=programs)
    run()
    text = (project / "CLAUDE.md").read_text()
    assert "### ticket-router" in text and "### support-triage" not in text
    assert "cmpnd run ticket-router '" in text


def test_no_default_tag_falls_back_to_the_newest_version(project):
    edit_data(project, tags={})
    run()
    head = described_part(project)
    assert "`d_new` (newest ready version; no default tag)" in head
    assert "cmpnd run support-triage@d_new '" in head


def test_a_server_without_tags_runs_by_deployment_id(project):
    edit_data(project, tags_fail=True)
    run()
    head = described_part(project)
    assert "`d_new` (newest ready version)" in head
    assert "cmpnd run d_new '" in head


def test_metadata_fallback_when_programs_list_fails(project):
    edit_data(project, programs_fail=True)
    run()
    text = (project / "CLAUDE.md").read_text()
    assert "### support-triage" in text and "`d_old`" in text  # newest with program_name in metadata
    assert "cmpnd run d_old '" in text


def test_choices_name_another_tag(project):
    (project / "cmpnd-tools.json").write_text(json.dumps({"programs": {"support-triage": {"tag": "canary"}}}))
    run()
    head = described_part(project)
    assert "`d_opt` (tag `canary`, chosen in cmpnd-tools.json)" in head
    assert DESCRIPTION in head
    assert "cmpnd run support-triage:canary '" in head


def test_choices_hold_an_exact_version(project):
    (project / "cmpnd-tools.json").write_text(json.dumps({"programs": {"support-triage": {"deployment": "d_old"}}}))
    run()
    text = (project / "CLAUDE.md").read_text()
    assert "`d_old` (chosen in cmpnd-tools.json)" in text
    assert "Routes a ticket (old wording)." in text
    assert "cmpnd run support-triage@d_old '" in text


def test_choices_adopt_another_programs_deployment_with_a_description(project):
    (project / "cmpnd-tools.json").write_text(
        json.dumps({"programs": {"support-triage": {"deployment": "d_result", "description": "Optimized triage."}}})
    )
    run()
    text = (project / "CLAUDE.md").read_text()
    head = described_part(project)
    assert "`d_result` (chosen in cmpnd-tools.json)" in head and "Optimized triage." in head
    assert "cmpnd run d_result '" in head
    assert "d_result" not in text[text.index("### Not described") :]


def test_unknown_choice_warns_and_is_skipped(project, capsys):
    (project / "cmpnd-tools.json").write_text(
        json.dumps({"programs": {"support-triage": {"deployment": "d_gone"}, "draft-thing": {"tag": "nope"}}})
    )
    run()
    err = capsys.readouterr().err
    assert "d_gone" in err and "tag nope" in err
    assert "`d_new`" in (project / "CLAUDE.md").read_text()


def test_block_is_replaced_and_rest_of_file_kept(project):
    (project / "AGENTS.md").write_text("# Project\n\nKeep me.\n")
    run()
    run()
    text = (project / "AGENTS.md").read_text()
    assert text.startswith("# Project\n\nKeep me.\n")
    assert text.count(tools_block.START_TAG) == 1 and text.count(tools_block.END) == 1
    assert not (project / "CLAUDE.md").exists()


def test_dry_run_writes_nothing(project, capsys):
    run("--dry-run")
    assert "## Cmpnd tools" in capsys.readouterr().out
    assert not (project / "CLAUDE.md").exists()


def test_cli_failure_is_reported(project, monkeypatch, capsys):
    monkeypatch.setenv("CMPND_BIN", f"{sys.executable} -c 'import sys; sys.exit(\"not logged in\")'")
    assert tools_block.main([]) == 1
    assert "not logged in" in capsys.readouterr().err
