"""The skill bundle that ships in the wheel: its version, its frontmatter and its commands.

The bundle is agent-facing text, so nothing compiles it. These tests hold it to
the package: the version placeholder the installer fills, the licence it
declares, the public-content rule every shipped file follows, and the CLI
commands it tells agents to run.
"""

from __future__ import annotations

import argparse
import re
import shlex
from pathlib import Path

import pytest

from cmpnd import cli
from cmpnd.cli.skill import bundle, install

SDK_ROOT = Path(__file__).resolve().parents[1]
BUNDLE = SDK_ROOT / "cmpnd" / "skill_bundle"


def bundle_text_files() -> list[Path]:
    return sorted(p for p in BUNDLE.rglob("*") if p.is_file() and p.suffix in {".md", ".py"})


def frontmatter(text: str) -> str:
    assert text.startswith("---\n"), "SKILL.md has no frontmatter"
    return text[4 : text.index("\n---\n", 4)]


def stated_versions(text: str) -> tuple[str | None, str | None]:
    """The versions a SKILL.md states in its frontmatter and in its body."""
    head = frontmatter(text)
    body = text[len(head) + 9 :]
    meta = re.search(r'^  version: "([^"\n]*)"$', head, re.MULTILINE)
    line = re.search(r"^Version: (\S+)$", body, re.MULTILINE)
    return (meta.group(1) if meta else None, line.group(1) if line else None)


class TestVersion:
    def test_the_source_holds_a_placeholder_in_both_places(self):
        # The installer writes the package version, so no release edits SKILL.md.
        source = (BUNDLE / "SKILL.md").read_text(encoding="utf-8")
        placeholder = bundle.VERSION_PLACEHOLDER
        assert stated_versions(source) == (placeholder, placeholder)
        assert source.count(placeholder) == 2

    def test_an_install_states_the_package_version_in_both_places(self):
        rendered = bundle.render(bundle.source_files(), "1.2.3")["SKILL.md"].decode("utf-8")
        assert stated_versions(rendered) == ("1.2.3", "1.2.3")
        assert bundle.VERSION_PLACEHOLDER not in rendered

    def test_only_skill_md_carries_the_placeholder(self):
        others = [
            p.relative_to(BUNDLE).as_posix()
            for p in bundle_text_files()
            if p.name != "SKILL.md" and bundle.VERSION_PLACEHOLDER in p.read_text("utf-8")
        ]
        assert not others


class TestFrontmatter:
    def test_names_the_skill_and_its_licence(self):
        head = frontmatter((BUNDLE / "SKILL.md").read_text(encoding="utf-8"))
        assert re.search(r"^name: cmpnd$", head, re.MULTILINE)
        assert re.search(r"^license: MIT$", head, re.MULTILINE)
        assert re.search(r"^description: \S", head, re.MULTILINE)

    def test_skill_md_sits_at_the_top_of_the_bundle(self):
        # Gemini CLI and Cline do not search skills folders recursively, so
        # SKILL.md must sit directly in the installed cmpnd/ folder.
        assert (BUNDLE / "SKILL.md").is_file()
        assert [p for p in BUNDLE.rglob("SKILL.md")] == [BUNDLE / "SKILL.md"]


class TestPublicContent:
    @pytest.mark.parametrize("path", bundle_text_files(), ids=lambda p: p.relative_to(BUNDLE).as_posix())
    def test_holds_no_private_references(self, path: Path):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\bCMP-\d+", text), "internal ticket id"
        assert "serve/internal" not in text, "internal source path"

    def test_runs_the_cli_from_the_path(self):
        offenders = [
            p.relative_to(BUNDLE).as_posix() for p in bundle_text_files() if "uv run cmpnd" in p.read_text("utf-8")
        ]
        assert not offenders, f"run the CLI as a bare `cmpnd`: {offenders}"


class TestHostedChecks:
    """`hosted-checks.md` names exactly the packages the kernel's inventory lists."""

    KERNEL_MODULES = SDK_ROOT.parent / "worker-wasm" / "docs" / "guest-modules.md"
    # Inventory rows a program does not import as packages: the kernel's own modules,
    # componentize-py's generated ones, a Cython artifact, and `mmap`, a stdlib name
    # whose stand-in raises when constructed.
    NOT_USER_PACKAGES = frozenset({"kernel_app", "wit_world", "cython_runtime", "mmap"})

    def named_packages(self) -> set[str]:
        text = (BUNDLE / "references" / "hosted-checks.md").read_text("utf-8")
        start = text.index("**The sandbox holds a fixed set of packages.**")
        paragraph = text[start : text.index("\n- ", start)]
        return set(re.findall(r"`([a-z0-9_]+)`", paragraph))

    def kernel_packages(self) -> list[set[str]]:
        """One set of import names per row of the kernel's third-party table."""
        text = self.KERNEL_MODULES.read_text("utf-8")
        start = text.index("## Third-party packages")
        table = text[start : text.index("\n#", start + 1)]
        rows = [
            set(re.findall(r"`([A-Za-z0-9_]+)`", line.split("|")[1]))
            for line in table.splitlines()
            if line.startswith("| `")
        ]
        return [row for row in rows if not row & self.NOT_USER_PACKAGES]

    def test_reads_both_lists(self):
        assert "numpy" in self.named_packages()
        assert {"requests"} in self.kernel_packages()

    def test_every_named_package_is_in_the_kernel(self):
        shipped = set().union(*self.kernel_packages())
        extra = sorted(self.named_packages() - shipped)
        assert not extra, f"hosted-checks.md names packages the kernel's inventory lacks: {extra}"

    def test_every_kernel_package_is_named(self):
        named = self.named_packages()
        missing = [sorted(row) for row in self.kernel_packages() if not row & named]
        assert not missing, (
            f"hosted-checks.md leaves out packages the kernel ships, so an agent would flag them: {missing}"
        )


# --------------------------------------------------------------------------
# Commands the skill tells agents to run
# --------------------------------------------------------------------------

_INLINE = re.compile(r"`(cmpnd [^`]+)`")
_PLACEHOLDER = re.compile(r"[<>…]|\.\.\.")


def _commands(text: str) -> list[str]:
    """Every `cmpnd …` command in inline code or at the start of a code-block line."""
    found = [m.group(1) for m in _INLINE.finditer(text)]
    in_block = False
    for raw in re.sub(r"\\\n\s*", " ", text).splitlines():
        line = raw.strip()
        if line.startswith("```"):
            in_block = not in_block
            continue
        if in_block and line.startswith("cmpnd "):
            found.append(line)
    return found


def _subparsers(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    return {}


def _check(root: argparse.ArgumentParser, command: str) -> str | None:
    """None when the command names a real command path and real flags; else why not."""
    try:
        tokens = shlex.split(command.split(" | ")[0], comments=True)
    except ValueError:
        return None  # prose fragment, not a command line
    words = tokens[1:]
    parser = root
    path: list[str] = []
    while words:
        choices = _subparsers(parser)
        if not choices:
            break
        word = words[0]
        if _PLACEHOLDER.search(word):
            return None  # "cmpnd <command> -h": a pattern, not a command
        if word.startswith("-"):
            break
        if word not in choices:
            return f"`cmpnd {' '.join([*path, word])}` is not a command"
        parser = choices[word]
        path.append(word)
        words = words[1:]
    known = {s for a in [*parser._actions, *root._actions] for s in a.option_strings}
    for word in words:
        if word.startswith("--"):
            # `--up|--down|--neutral` offers a choice of flags.
            for option in word.split("|"):
                flag = option.split("=", 1)[0]
                if flag not in known:
                    return f"`cmpnd {' '.join(path)}` has no {flag}"
    return None


def _all_bundle_commands() -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for path in bundle_text_files():
        for command in _commands(path.read_text(encoding="utf-8")):
            out.append((path.relative_to(BUNDLE).as_posix(), command))
    return out


class TestCommands:
    def test_the_bundle_names_commands(self):
        assert len(_all_bundle_commands()) > 20

    def test_every_command_matches_the_cli(self):
        root = cli.build_parser()
        problems = [f"{where}: {why}" for where, command in _all_bundle_commands() if (why := _check(root, command))]
        assert not problems, "skill text names commands the CLI does not have:\n" + "\n".join(problems)

    def test_the_check_catches_a_missing_flag_and_command(self):
        root = cli.build_parser()
        assert _check(root, "cmpnd skill install --agent codex") is None
        assert _check(root, "cmpnd skill install --nope") is not None
        assert _check(root, "cmpnd nonsense list") is not None
        assert _check(root, "cmpnd skill install --project|--nope") is not None


class TestInstalledVersion:
    def test_an_install_writes_the_package_version_and_reads_as_current(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path / "config"))
        monkeypatch.chdir(tmp_path)
        scope = install.scope_for(False, str(tmp_path / "skills"))
        install.execute_install(install.plan_install(scope, install.AgentChoice([], [], []), force=False))
        written = (scope.copy_path / "SKILL.md").read_text(encoding="utf-8")
        version = bundle.cli_version()
        assert stated_versions(written) == (version, version)
        assert [e.state for e in install.status()] == [install.CURRENT]
