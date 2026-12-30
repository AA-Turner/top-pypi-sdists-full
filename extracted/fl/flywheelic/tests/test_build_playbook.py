"""Unit tests for build_playbook.py."""

from __future__ import annotations

import re
import sys
import textwrap
from pathlib import Path

import pytest

from methodology_framework import build_playbook

# ---------------------------------------------------------------------------
# 1. Variables-required section preservation
# ---------------------------------------------------------------------------


def test_variables_required_section_preserved() -> None:
    """{{PLACEHOLDER}} tokens inside ## Variables required must survive."""
    body = textwrap.dedent("""\
        ---
        playbook_id: test
        version: 0.1.0
        ---

        ## Variables required

        | Placeholder | Description |
        |---|---|
        | `{{PROJECT_KEY}}` | The project key. |
        | `{{REPO}}` | The repo. |

        ## Overview

        Welcome to {{PROJECT_KEY}} in {{REPO}}.
    """)
    bindings = {"PROJECT_KEY": "ACME", "REPO": "acme/app", "VERSION": "0.1.0"}
    result = build_playbook.substitute(body, bindings)

    # Inside Variables-required: placeholders must remain
    assert "{{PROJECT_KEY}}" in result
    assert "{{REPO}}" in result

    # Outside Variables-required: placeholders must be substituted
    assert "Welcome to ACME in acme/app." in result


def test_variables_required_unreplaced_check_ignores_preserved() -> None:
    """find_unreplaced must not flag tokens inside the preserved section."""
    rendered = textwrap.dedent("""\
        ## Variables required

        | `{{FOO}}` | desc |

        ## Next section

        All clean here.
    """)
    unreplaced = build_playbook.find_unreplaced(rendered)
    assert unreplaced == []


def test_variables_required_section_stops_before_next_h1() -> None:
    body = textwrap.dedent("""\
        ## Variables required
        | `{{PROJECT_KEY}}` | docs |
        # {{PROJECT_KEY}} ticket pickup (router)
        ## Overview
        Project {{PROJECT_KEY}}
    """)

    result = build_playbook.substitute(body, {"PROJECT_KEY": "REPOF"})

    assert "| `{{PROJECT_KEY}}` | docs |" in result
    assert "# REPOF ticket pickup (router)" in result
    assert "Project REPOF" in result
    assert build_playbook.find_unreplaced(result) == []


def test_check_fails_for_unresolved_token_in_heading_after_variables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    body_path = tmp_path / "router-base.body.md"
    body_path.write_text(
        textwrap.dedent("""\
            ---
            playbook_id: test
            version: 1.0.0
            ---

            ## Variables required
            | `{{PROJECT_KEY}}` | docs |
            # {{UNBOUND_TOKEN}} ticket pickup (router)
        """),
        encoding="utf-8",
    )
    bindings_path = tmp_path / "playbook-bindings.yml"
    bindings_path.write_text(
        textwrap.dedent("""\
            playbook_bindings:
              PROJECT_KEY: "REPOF"
        """),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_playbook",
            "--body",
            str(body_path),
            "--bindings",
            str(bindings_path),
            "--check",
        ],
    )

    assert build_playbook.main() == 1
    assert "UNBOUND_TOKEN" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# 2. Version substitution
# ---------------------------------------------------------------------------


def test_version_substituted_from_frontmatter() -> None:
    """{{VERSION}} must be replaced with the frontmatter version value."""
    body = textwrap.dedent("""\
        ---
        playbook_id: demo
        version: 2.3.4
        ---

        ## Variables required

        | `{{VERSION}}` | auto-injected | `2.3.4` |

        ## Procedure

        Output: `demo@{{VERSION}} (binding: {{PROJECT_KEY}})`.
    """)
    bindings = {"PROJECT_KEY": "TST", "VERSION": "2.3.4"}
    result = build_playbook.substitute(body, bindings)

    assert "demo@2.3.4 (binding: TST)" in result
    # The version placeholder in the Variables-required table must remain
    assert "{{VERSION}}" in result


def test_extract_version() -> None:
    """extract_version must read the version: field from frontmatter."""
    body = textwrap.dedent("""\
        ---
        playbook_id: x
        version: 1.2.3
        changelog:
          - "1.2.3: stuff"
        ---

        body
    """)
    assert build_playbook.extract_version(body) == "1.2.3"


def test_extract_version_missing() -> None:
    """extract_version returns empty string when there is no frontmatter."""
    assert build_playbook.extract_version("no frontmatter here") == ""


# ---------------------------------------------------------------------------
# 3. Structured bindings file parsing
# ---------------------------------------------------------------------------


def test_extract_bindings_reads_structured_yaml() -> None:
    config = textwrap.dedent("""\
        playbook_bindings:
          PROJECT_KEY: "METH"
          REPO: "invoice-cloud/TestFlywheel"
          REQ_DOC_PATH: "docs/stories"
          CONFIG_DOC_PATH: ".flywheel/playbook-bindings.yml"
          STORY_PATH_PATTERN: "docs/stories/"
          PLAYBOOK_ID: "testflywheel-router"
    """)

    assert build_playbook.extract_bindings(config) == {
        "PROJECT_KEY": "METH",
        "REPO": "invoice-cloud/TestFlywheel",
        "REQ_DOC_PATH": "docs/stories",
        "CONFIG_DOC_PATH": ".flywheel/playbook-bindings.yml",
        "STORY_PATH_PATTERN": "docs/stories/",
        "PLAYBOOK_ID": "testflywheel-router",
    }


def test_extract_bindings_does_not_scrape_markdown_yaml_blocks() -> None:
    config = textwrap.dedent("""\
        # Jira pickup config

        ```yaml
        playbook_bindings:
          PROJECT_KEY: "METH"
        ```
    """)

    with pytest.raises(build_playbook.BindingConfigError, match="Invalid YAML bindings file"):
        build_playbook.extract_bindings(config)


def test_extract_bindings_requires_top_level_mapping() -> None:
    with pytest.raises(
        build_playbook.BindingConfigError,
        match="Invalid YAML bindings file: expected top-level mapping",
    ):
        build_playbook.extract_bindings("- not\n- a\n- mapping\n")


def test_extract_bindings_requires_playbook_bindings_key() -> None:
    with pytest.raises(
        build_playbook.BindingConfigError,
        match="Missing required top-level key: playbook_bindings",
    ):
        build_playbook.extract_bindings("other: value\n")


def test_extract_bindings_requires_playbook_bindings_mapping() -> None:
    with pytest.raises(
        build_playbook.BindingConfigError,
        match="playbook_bindings must be a mapping",
    ):
        build_playbook.extract_bindings("playbook_bindings: wrong\n")


def test_extract_bindings_requires_string_values() -> None:
    config = textwrap.dedent("""\
        playbook_bindings:
          PROJECT_KEY: "METH"
          PLAYBOOK_ID: 123
    """)

    with pytest.raises(
        build_playbook.BindingConfigError,
        match=r"playbook_bindings\.PLAYBOOK_ID must be a string",
    ):
        build_playbook.extract_bindings(config)


SUITE_LANE = "owner/repo/.github/workflows/test-suite.yml@refs/tags/v1.2.3"


@pytest.mark.parametrize(
    ("mode", "folder", "lane", "expected_mode"),
    [
        ("", "", "", "off"),
        ("", "TEST_FOLDER: specs/features\n", "", "off"),
        ("", "", f"RUNWAY_SUITE_LANE: {SUITE_LANE}\n", "off"),
        ('TEST_STORY_MODE: "off"\n', "", "", "off"),
        (
            'TEST_STORY_MODE: "off"\n',
            "TEST_FOLDER: specs/features\n",
            f"RUNWAY_SUITE_LANE: {SUITE_LANE}\n",
            "off",
        ),
        ("TEST_STORY_MODE: rules\n", "TEST_FOLDER: specs/features\n", "", "rules"),
        (
            "TEST_STORY_MODE: run\n",
            "TEST_FOLDER: specs/features\n",
            f"RUNWAY_SUITE_LANE: {SUITE_LANE}\n",
            "run",
        ),
    ],
)
def test_extract_test_story_config(mode: str, folder: str, lane: str, expected_mode: str) -> None:
    config = f"playbook_bindings:\n  PROJECT_KEY: METH\n{mode}{folder}{lane}"

    settings = build_playbook.extract_test_story_config(config)

    assert settings.mode == expected_mode
    assert settings.test_folder == ("specs/features" if folder else None)
    assert settings.runway_suite_lane == (SUITE_LANE if lane else None)
    assert build_playbook.extract_bindings(config) == {"PROJECT_KEY": "METH"}


@pytest.mark.parametrize("mode", ["off", "unknown", "null", "[]"])
def test_extract_test_story_config_rejects_invalid_mode(mode: str) -> None:
    with pytest.raises(build_playbook.BindingConfigError, match='TEST_STORY_MODE.*quote "off"'):
        build_playbook.extract_test_story_config(f"TEST_STORY_MODE: {mode}\n")


@pytest.mark.parametrize(
    "folder",
    [
        "null",
        "123",
        '""',
        '"  "',
        "/specs",
        r"'\specs'",
        "C:specs",
        r"'C:\specs'",
        "specs/../outside",
        r"'specs\..\outside'",
    ],
)
def test_extract_test_story_config_rejects_invalid_folder(folder: str) -> None:
    with pytest.raises(build_playbook.BindingConfigError, match="TEST_FOLDER"):
        build_playbook.extract_test_story_config(f"TEST_FOLDER: {folder}\n")


@pytest.mark.parametrize("mode", ["rules", "run"])
def test_extract_test_story_config_requires_folder_when_enabled(mode: str) -> None:
    with pytest.raises(build_playbook.BindingConfigError, match="TEST_FOLDER"):
        build_playbook.extract_test_story_config(f"TEST_STORY_MODE: {mode}\n")


def test_extract_test_story_config_requires_lane_for_run() -> None:
    with pytest.raises(build_playbook.BindingConfigError, match="RUNWAY_SUITE_LANE"):
        build_playbook.extract_test_story_config("TEST_STORY_MODE: run\nTEST_FOLDER: tests\n")


@pytest.mark.parametrize(
    "mode", ["", 'TEST_STORY_MODE: "off"\n', "TEST_STORY_MODE: rules\n", "TEST_STORY_MODE: run\n"]
)
@pytest.mark.parametrize(
    "lane",
    [
        "null",
        '""',
        f"[{SUITE_LANE}]",
        "owner/repo/.github/workflows/test-suite.yml",
        "owner/repo/.github/workflows/test-suite.yml@",
        "owner/repo/.github/workflows/nested/test-suite.yml@v1",
        "owner/repo/workflows/test-suite.yml@v1",
        f"'{SUITE_LANE} {SUITE_LANE}'",
        f"'{SUITE_LANE},{SUITE_LANE}'",
        "owner/repo/.github/workflows/test-suite.yml@refs//v1",
    ],
)
def test_extract_test_story_config_rejects_invalid_supplied_lane(mode: str, lane: str) -> None:
    with pytest.raises(build_playbook.BindingConfigError, match="RUNWAY_SUITE_LANE"):
        build_playbook.extract_test_story_config(
            f"{mode}TEST_FOLDER: tests\nRUNWAY_SUITE_LANE: {lane}\n"
        )


def test_main_uses_default_structured_bindings_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    body_path = tmp_path / "methodology" / "playbooks" / "router-base.body.md"
    body_path.parent.mkdir(parents=True)
    body_path.write_text(
        textwrap.dedent("""\
            ---
            playbook_id: {{PLAYBOOK_ID}}
            version: 1.0.0
            ---

            ## Procedure

            Work on {{PROJECT_KEY}} in {{REPO}} with {{PLAYBOOK_ID}}@{{VERSION}}.
        """),
        encoding="utf-8",
    )
    bindings_path = tmp_path / ".flywheel" / "playbook-bindings.yml"
    bindings_path.parent.mkdir()
    bindings_path.write_text(
        textwrap.dedent("""\
            playbook_bindings:
              PROJECT_KEY: "METH"
              REPO: "invoice-cloud/TestFlywheel"
              PLAYBOOK_ID: "testflywheel-router"
        """),
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["build_playbook", "--check"])

    assert build_playbook.main() == 0
    assert "OK: All tokens substituted." in capsys.readouterr().err


# ---------------------------------------------------------------------------
# 4. Default path contract
# ---------------------------------------------------------------------------


def test_default_paths_are_relative_to_current_working_directory() -> None:
    """Default playbook paths are adopter-repo relative, not package-install relative."""
    assert build_playbook.BODY_PATH == Path("methodology") / "playbooks" / "router-base.body.md"
    assert build_playbook.CONFIG_PATH == Path(".flywheel") / "playbook-bindings.yml"
    assert not build_playbook.BODY_PATH.is_absolute()
    assert not build_playbook.CONFIG_PATH.is_absolute()


# ---------------------------------------------------------------------------
# 5. Router body content contract
# ---------------------------------------------------------------------------

ROUTER_BODY_PATH = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "methodology_framework"
    / "playbooks"
    / "router-base.body.md"
)

# The changelog records historical `main`-era behavior verbatim; the two Forbidden
# Actions name the default branch as the generic illustration of the target.
ALLOWED_MAIN_LINE_PREFIXES = (
    "- Do NOT merge to the target branch",
    "- Do NOT push directly to the target branch",
)


@pytest.fixture(scope="module")
def router_body() -> str:
    return ROUTER_BODY_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def router_body_after_frontmatter(router_body: str) -> str:
    return router_body.split("\n---\n", 2)[-1]


def test_router_body_version_is_current(router_body: str) -> None:
    assert build_playbook.extract_version(router_body) == "1.26.1"
    assert '- "1.26.1 (' in router_body


def test_router_body_makes_transitions_by_name(router_body_after_frontmatter: str) -> None:
    assert "**Transitions — by name, never by number.**" in router_body_after_frontmatter
    assert router_body_after_frontmatter.count('(by name — step 14, "Transitions")') == 2
    assert "transition id" not in router_body_after_frontmatter
    assert "10137" not in router_body_after_frontmatter


def test_router_body_carries_the_pr_description_shape(router_body_after_frontmatter: str) -> None:
    lines = router_body_after_frontmatter.splitlines()
    start = next(
        i
        for i, line in enumerate(lines)
        if "**PR description — this shape, and no other.**" in line
    )
    positions = [
        lines.index(heading, start)
        for heading in (
            "    ## What this PR does",
            "    ## Why",
            "    ## Approach",
            "    ## Validation",
        )
    ]
    assert positions == sorted(positions)
    assert ".flywheel/pull-request-extras.md" in router_body_after_frontmatter
    assert "following the repo's PR template" not in router_body_after_frontmatter


def test_router_body_takes_the_session_url_from_the_session(
    router_body_after_frontmatter: str,
) -> None:
    assert "app.devin.ai" not in router_body_after_frontmatter


def test_router_body_self_check_never_transitions_to_blocked(
    router_body_after_frontmatter: str,
) -> None:
    lines = router_body_after_frontmatter.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("4. **Routing self-check"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("5. "))
    step_4 = "\n".join(lines[start:end])
    assert "**Do not transition the ticket and do not reassign it — in either case.**" in step_4
    assert "transition the ticket to **Blocked**" not in step_4
    assert "**Sole session:**" not in step_4


def test_router_body_names_skip_ci_only_to_forbid_it(router_body: str) -> None:
    allowed_prefixes = ("11. ", "- Do NOT put `[skip ci]`", '  - "1.13.0 (')
    lines = [line for line in router_body.splitlines() if "[skip ci]" in line]
    assert len(lines) == 3, lines
    for line in lines:
        assert line.startswith(allowed_prefixes), line


DRIFT_EVENT_TYPES = (
    "file_scope_drift",
    "estimate_overrun",
    "ambiguity_escalation",
    "ci_repeat_fail",
    "ac_verification_fail",
)


def test_router_body_names_the_312_bootstrap_once(
    router_body: str, router_body_after_frontmatter: str
) -> None:
    literal = "uv venv --seed -p 3.12"
    lines = router_body_after_frontmatter.splitlines()
    hits = [i for i, line in enumerate(lines) if literal in line]
    assert len(hits) == 1, [lines[i] for i in hits]

    start = lines.index("**Required reading before you start, in order:**")
    last_item = start
    for i in range(start + 1, len(lines)):
        if re.match(r"\d+\. ", lines[i]):
            last_item = i
        elif lines[i].strip():
            break
    assert last_item > start
    following = next(i for i in range(last_item + 1, len(lines)) if lines[i].strip())
    assert hits[0] == following, lines[following]
    assert "python3 -m pip install --user uv" in lines[hits[0]]
    assert ".[dev]" not in lines[hits[0]]
    assert "uv venv -p 3.12" not in router_body_after_frontmatter

    frontmatter = router_body.split("\n---\n", 1)[0]
    changelog = frontmatter.split("\nchangelog:\n", 1)[1]
    assert changelog.count(literal) == 1


def test_router_body_bootstrap_names_its_hosts_and_a_non_blocking_fallback(
    router_body_after_frontmatter: str,
) -> None:
    lines = router_body_after_frontmatter.splitlines()
    bootstrap = [line for line in lines if line.startswith("**Python bootstrap.**")]
    assert len(bootstrap) == 1, bootstrap
    paragraph = bootstrap[0]
    for host in ("`pypi.org`", "`files.pythonhosted.org`", "`releases.astral.sh`"):
        assert paragraph.count(host) == 1, host
        assert router_body_after_frontmatter.count(host) == 1, host
    assert "**If a bootstrap host is unreachable, do not block:**" in paragraph
    fallback = paragraph.split("**If a bootstrap host is unreachable, do not block:**", 1)[1]
    for clause in (
        "record a `surprises` entry naming the host",
        "run every command in the story's `## Validation` block that needs no install",
        "name each command you skipped under the pull request's `## Validation` heading",
        "leave those commands' first actual run to CI",
    ):
        assert clause in fallback, clause


def test_router_body_checks_implementation_pr_after_pr_open(
    router_body_after_frontmatter: str,
) -> None:
    lines = router_body_after_frontmatter.splitlines()
    start_24 = next(i for i, line in enumerate(lines) if line.startswith("24. "))
    end_24 = next(i for i in range(start_24 + 1, len(lines)) if lines[i].startswith("## "))
    step_24 = "\n".join(lines[start_24:end_24])
    assert "`implementation_pr` is a PR URL" not in step_24

    start_22 = next(i for i, line in enumerate(lines) if line.startswith("22. "))
    end_22 = next(i for i in range(start_22 + 1, len(lines)) if lines[i].startswith("23. "))
    step_22 = "\n".join(lines[start_22:end_22])
    assert "**Then the `implementation_pr` gate.**" in step_22


def test_router_body_requires_typed_drift_events(router_body_after_frontmatter: str) -> None:
    lines = router_body_after_frontmatter.splitlines()
    step23 = lines.index(next(line for line in lines if line.startswith("23. ")))
    step24 = lines.index(next(line for line in lines if line.startswith("24. ")))
    drift_line = next(
        line for line in lines[step23:step24] if line.startswith("    - `drift_events` — ")
    )
    for kind in DRIFT_EVENT_TYPES:
        assert f"`{kind}`" in drift_line, kind
    assert "followed by `: `" in drift_line
    assert "never a drift event with an invented type" in drift_line

    gate = next(line for line in lines[step24:] if "every `drift_events` entry" in line)
    for kind in DRIFT_EVENT_TYPES:
        assert f"`{kind}: `" in gate, kind


def test_router_body_writeback_pr_conventions(router_body: str) -> None:
    assert router_body.count("notes writeback") == 2
    assert "title is exactly `notes writeback: <slug>`" in router_body
    assert "no Jira key appears anywhere in its title, body or branch name" in router_body
    assert "<KEY> notes writeback" not in router_body
    assert "path filter excludes a docs-only PR" not in router_body
    assert "label `writeback`" in router_body
    assert "Implementation PR:" in router_body
    assert "Writeback PR:" in router_body
    assert (
        "Once the implementation PR has merged, **stop** — the skeleton's `writeback-merge` "
        "workflow merges the writeback PR as the loop app when its required checks are green"
    ) in router_body
    assert "--auto" not in router_body
    assert "Do NOT merge, approve or arm auto-merge on the writeback PR" in router_body


def test_router_body_banner_echoes_session_mode(router_body_after_frontmatter: str) -> None:
    banner = (
        "`Playbook: {{PLAYBOOK_ID}}@{{VERSION}} (binding: {{PROJECT_KEY}}) "
        "mode: <direct|scoping-only|unresolved>`"
    )
    assert banner in router_body_after_frontmatter
    assert "**If the mode cannot be determined**" in router_body_after_frontmatter


def test_router_body_has_no_stale_main_references(router_body_after_frontmatter: str) -> None:
    offenders = [
        line
        for line in router_body_after_frontmatter.splitlines()
        if "`main`" in line and not line.startswith(ALLOWED_MAIN_LINE_PREFIXES)
    ]
    assert offenders == []


def test_router_body_drift_trigger_is_target_aware(router_body_after_frontmatter: str) -> None:
    assert "`pr_conflicts_with_target`" in router_body_after_frontmatter
    assert "pr_conflicts_with_main" not in router_body_after_frontmatter


def test_router_body_resolves_the_target_branch(router_body_after_frontmatter: str) -> None:
    assert "**Target-branch resolution (fail-loud).**" in router_body_after_frontmatter
    assert "`fb/<epic-slug>`" in router_body_after_frontmatter
    assert "`origin/<target>`" in router_body_after_frontmatter


def test_router_body_writes_audit_fields(router_body_after_frontmatter: str) -> None:
    assert 'playbook_version: "{{PLAYBOOK_ID}}@{{VERSION}}"' in router_body_after_frontmatter
    assert "`implementation_pr`" in router_body_after_frontmatter


def test_router_body_states_session_end_contract(router_body_after_frontmatter: str) -> None:
    assert (
        "- Do NOT end a session with an unanswered decision unless the ticket is in Blocked"
        in router_body_after_frontmatter
    )


def test_router_body_states_bug_fix_ordering_advice(router_body_after_frontmatter: str) -> None:
    assert "**Bug-fix ordering.**" in router_body_after_frontmatter
    assert '§ "Bug-fix stories: red at base"' in router_body_after_frontmatter


def test_router_body_pr_title_rule_is_whole_word(router_body_after_frontmatter: str) -> None:
    assert "matches the ticket key as a whole word" in router_body_after_frontmatter


BINDINGS_DIR = ROUTER_BODY_PATH.parent / "bindings"


def _rendered_step_22(rendered: str) -> str:
    body = rendered.split("\n---\n", 2)[-1]
    start = body.index("\n22. ")
    return body[start : body.index("\n23. ", start)]


@pytest.mark.parametrize(
    "bindings_path", sorted(BINDINGS_DIR.glob("*.yaml")), ids=lambda path: path.stem
)
def test_rendered_step_22_names_the_branch_keyed_closer(
    router_body: str, bindings_path: Path
) -> None:
    bindings = build_playbook.extract_bindings(bindings_path.read_text(encoding="utf-8"))
    bindings["VERSION"] = build_playbook.extract_version(router_body)
    rendered = build_playbook.substitute(router_body, bindings)
    assert build_playbook.find_unreplaced(rendered) == []
    step_22 = _rendered_step_22(rendered)
    assert "jira-close-on-merge" in step_22
    assert f"`{bindings['PROJECT_KEY']}-<n>/<slug>`" in step_22
    assert "Jira automation rule for" not in step_22


@pytest.mark.parametrize(
    "bindings_path", sorted(BINDINGS_DIR.glob("*.yaml")), ids=lambda path: path.stem
)
def test_rendered_body_drops_the_retired_title_rule_phrases(
    router_body: str, bindings_path: Path
) -> None:
    bindings = build_playbook.extract_bindings(bindings_path.read_text(encoding="utf-8"))
    bindings["VERSION"] = build_playbook.extract_version(router_body)
    rendered = build_playbook.substitute(router_body, bindings)
    for phrase in (
        "reserved for the auto-transition trigger",
        "arming the auto-transition rule",
        "`pullRequest.title contains issue.key`",
    ):
        assert phrase not in rendered, phrase
    assert "the title is reserved for the gate, the watcher and the sync" in rendered
    assert "without re-mapping the PR to a second story" in rendered
    assert "takes the first whole-word key, so a second key silently re-maps" in rendered


def test_router_body_names_the_implementation_branch(router_body_after_frontmatter: str) -> None:
    for phrase in (
        "**Implementation branch name — exactly `{{PROJECT_KEY}}-<n>/<story-slug>`.**",
        "Do not accept the agent's default branch name",
        "**from the implementation branch named at step 16**",
    ):
        assert phrase in router_body_after_frontmatter, phrase


def test_router_body_reads_itself_current(router_body_after_frontmatter: str) -> None:
    assert "git pull --ff-only origin <default-branch>" in router_body_after_frontmatter
    banner = "Router read at: <default-branch>@<short commit>"
    assert router_body_after_frontmatter.count(banner) == 3
    step_1 = next(
        line
        for line in router_body_after_frontmatter.splitlines()
        if line.startswith("1. **Read this router current, then announce it.**")
    )
    assert "transition the ticket to **Blocked** and stop" in step_1


def test_router_body_takes_the_mode_from_what_started_the_session(
    router_body_after_frontmatter: str,
) -> None:
    assert (
        "**The mode comes from what started the session — read it in this order.**"
        in router_body_after_frontmatter
    )
    source = "**Source of truth for the mode is what started the session"
    assert source in router_body_after_frontmatter
    assert "Automation triggers" not in router_body_after_frontmatter


def test_router_body_says_its_ticket_steps_are_the_only_ones(
    router_body_after_frontmatter: str,
) -> None:
    precedence = "**This router's ticket steps are the only ones that apply.**"
    assert precedence in router_body_after_frontmatter


def test_router_body_says_where_the_methodology_docs_are(
    router_body_after_frontmatter: str,
) -> None:
    lines = router_body_after_frontmatter.splitlines()
    where = next(
        i for i, line in enumerate(lines) if line.startswith("**Where the methodology docs are.**")
    )
    required = lines.index("**Required reading before you start, in order:**")
    assert where < required
    assert ".flywheel/version" in lines[where]


def _step_slice(body: str, start_prefix: str, end_prefix: str) -> str:
    procedure = body.split("## Procedure", 1)[1]
    lines = procedure.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(start_prefix))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(end_prefix))
    return "\n".join(lines[start:end])


def test_router_body_reads_test_story_settings_at_session_start(
    router_body: str, router_body_after_frontmatter: str
) -> None:
    for key in ("TEST_STORY_MODE", "TEST_FOLDER", "RUNWAY_SUITE_LANE"):
        assert f"{{{{{key}}}}}" not in router_body

    step_2 = _step_slice(router_body_after_frontmatter, "2. ", "3. ")
    for phrase in (
        "`{{CONFIG_DOC_PATH}}`",
        "`TEST_STORY_MODE`",
        "`TEST_FOLDER`",
        "`RUNWAY_SUITE_LANE`",
        "not render-time substitution tokens",
        "never from Jira labels, the test folder's existence, or any other file",
        "log once that test-story rules are off",
        "only the unit-test case of `regression_test:` discipline",
        "Do not require a managed PR suite result.",
        "Apply the same scenario rules as `rules` and require a passing managed PR suite result",
        "flag any invalid `run` combination by naming the missing or invalid setting",
    ):
        assert phrase in step_2, phrase


def test_router_body_applies_test_story_classification_and_execution(
    router_body_after_frontmatter: str,
) -> None:
    step_16 = _step_slice(router_body_after_frontmatter, "16. ", "17. ")
    for phrase in (
        "whether its `## Files` section names a path under `TEST_FOLDER`",
        "never by Jira label or `type`",
        "`<TEST_FOLDER>/AGENTS.md` and the document it points to",
        "Write or change the scenario first and validate through the suite",
        "record the failing run in the test story's `regression_evidence.base_run`",
        "plain `@blocked` tag alongside `@story:<slug>`",
        "`@REQ-<id>`",
        "cannot install or start the suite",
        "transition the ticket to **Blocked**",
        "Never land an unrun scenario",
    ):
        assert phrase in step_16, phrase


def test_router_body_enforces_pre_pr_test_folder_hard_stops(
    router_body_after_frontmatter: str,
) -> None:
    step_18 = _step_slice(router_body_after_frontmatter, "18. ", "19. ")
    for phrase in (
        "**Pre-PR test-folder hard stop",
        "do **not** open a PR",
        "naming the affected files",
        "transition the ticket to **Blocked**",
        "undeclared in the story's `## Files`",
        "**Exception A**",
        "deleting only the plain `@blocked` tag",
        "`@story:<slug>`",
        "never land an unrun scenario",
    ):
        assert phrase in step_18, phrase
    assert "Do NOT open a PR with an undeclared change under `TEST_FOLDER`" in (
        router_body_after_frontmatter
    )


def test_router_body_keys_regression_ordering_on_frontmatter(
    router_body_after_frontmatter: str,
) -> None:
    assert "For a story labeled `bug-fix`" not in router_body_after_frontmatter
    advice = router_body_after_frontmatter.split("## Advice and Pointers", 1)[1].split(
        "## Forbidden Actions", 1
    )[0]
    for phrase in (
        "keyed on the `regression_test:` frontmatter field, never on the `bug-fix` label",
        "Unit tests (`kind: unit`, active regardless of `TEST_STORY_MODE`)",
        "write the regression test first",
        "record `base_run` in the story",
        "record `passing_run` in the same story",
        "Record `regression_evidence:` in the story's `## Post-execution notes`",
        "the quoted failing assertion or summary",
        "the command from the passing run and its quoted assertion or summary",
        "Empty values count as absent.",
        "Paired scenario (`kind: scenario`",
        "record `base_run` in the test story and `passing_run` in the dependent code story",
        (
            "A code story whose `regression_test:` is `kind: scenario` deletes the plain "
            "`@blocked` tag from that scenario (Exception A), runs that scenario, and records "
            "that passing run."
        ),
        "A run in which the scenario was still excluded is not evidence.",
        "Already-red existing scenario",
        "record both `base_run` and `passing_run` in the code story",
        "without editing anything under `TEST_FOLDER`",
        '§ "Bug-fix stories: red at base"',
        '§ "Test stories"',
    ):
        assert phrase in advice, phrase
