"""The skill offer after `cmpnd login`, and the stale line in `cmpnd --version`."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pytest

from cmpnd.cli.skill import agents, bundle, install, offer

BUNDLE = {"SKILL.md": b"# Cmpnd\n"}


class _Stream(io.StringIO):
    def __init__(self, tty: bool):
        super().__init__()
        self._tty = tty

    def isatty(self) -> bool:
        return self._tty


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(home / ".config" / "cmpnd"))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(bundle, "files", lambda: dict(BUNDLE))
    monkeypatch.setattr(bundle, "cli_version", lambda: "0.91.0")
    return home


class Session:
    """One login's offer, with scripted answers, recording questions and output."""

    def __init__(self, answers: list[str], *, tty: bool = True, environ: dict[str, str] | None = None):
        self.answers = list(answers)
        self.questions: list[str] = []
        self.lines: list[str] = []
        self.tty = tty
        self.environ = environ or {}

    def ask(self, question: str) -> str:
        self.questions.append(question)
        return self.answers.pop(0)

    def run(self, *, no_skill: bool = False) -> None:
        offer.offer_after_login(
            no_skill=no_skill,
            stdin=_Stream(self.tty),
            stdout=_Stream(self.tty),
            environ=self.environ,
            ask=self.ask,
            emit=self.lines.append,
        )


def copy_path(home: Path) -> Path:
    return home / ".agents" / "skills" / "cmpnd"


class TestOffer:
    def test_asks_before_it_checks_for_agents(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        checked: list[str] = []

        def spy(path: Path):
            checked.append("checked")
            return agents.Detection((), (), ())

        monkeypatch.setattr(agents, "detect", spy)
        session = Session(["n"])
        session.run()
        assert session.questions == [offer.INSTALL_QUESTION]
        assert "home folder" in offer.INSTALL_QUESTION
        assert checked == []

    def test_yes_installs_for_the_detected_agents(self, home: Path):
        (home / ".claude").mkdir()
        session = Session(["y"])
        session.run()
        assert (copy_path(home) / "SKILL.md").is_file()
        assert (home / ".claude" / "skills" / "cmpnd").is_symlink()
        assert any("Installed the Cmpnd skill 0.91.0" in line for line in session.lines)

    def test_yes_with_no_agent_found_keeps_the_login(self, home: Path):
        session = Session(["y"])
        session.run()
        assert not copy_path(home).exists()
        assert any("was not installed" in line for line in session.lines)
        assert any("cmpnd skill install" in line for line in session.lines)

    def test_explains_the_skill_and_how_to_get_it_later_before_asking(self, home: Path):
        session = Session(["n"])
        session.run()
        assert session.lines == [offer.INTRO]
        assert "cmpnd skill --help" in offer.INTRO
        assert "any time" in offer.INTRO

    def test_no_is_remembered(self, home: Path):
        first = Session(["n"])
        first.run()
        second = Session([])
        second.run()
        assert second.questions == []

    def test_a_current_install_gets_no_question(self, home: Path):
        (home / ".claude").mkdir()
        Session(["y"]).run()
        session = Session([])
        session.run()
        assert session.questions == []

    def test_a_stale_install_gets_an_update_offer_even_after_a_no(self, home: Path, monkeypatch: pytest.MonkeyPatch):
        (home / ".claude").mkdir()
        (home / ".codex").mkdir()
        Session(["y"]).run()
        Session([]).run()
        (Path(home) / ".config" / "cmpnd").mkdir(parents=True, exist_ok=True)
        (Path(home) / ".config" / "cmpnd" / offer.DECLINE_MARKER).touch()
        monkeypatch.setattr(bundle, "cli_version", lambda: "0.92.0")
        (home / ".cursor").mkdir()

        def no_detection(path: Path):
            raise AssertionError("an update must not check for agents")

        monkeypatch.setattr(agents, "detect", no_detection)
        session = Session(["y"])
        session.run()
        assert "from 0.91.0 to 0.92.0" in session.questions[0]
        record = install.read_record(copy_path(home))
        assert record is not None
        assert record["cli_version"] == "0.92.0"
        assert sorted(record["agents"]) == ["claude-code", "codex"]

    def test_end_of_input_counts_as_no(self, home: Path):
        def eof(_question: str) -> str:
            raise EOFError

        lines: list[str] = []
        offer.offer_after_login(
            no_skill=False, stdin=_Stream(True), stdout=_Stream(True), environ={}, ask=eof, emit=lines.append
        )
        assert not copy_path(home).exists()
        assert (home / ".config" / "cmpnd" / offer.DECLINE_MARKER).exists()

    def test_an_update_of_an_install_with_no_agents_checks_for_none(
        self, home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ):
        folder = copy_path(home)
        folder.mkdir(parents=True)
        (folder / install.RECORD_NAME).write_text('{"cli_version": "0.90.0", "agents": [], "files": {}}')
        (home / ".claude").mkdir()

        def no_detection(path: Path):
            raise AssertionError("an update must not check for agents")

        monkeypatch.setattr(agents, "detect", no_detection)
        Session(["y"]).run()
        record = install.read_record(folder)
        assert record is not None
        assert record["cli_version"] == "0.91.0"
        assert record["agents"] == []
        assert not (home / ".claude" / "skills").exists()

    def test_a_linked_clone_counts_as_no_install(self, home: Path, tmp_path: Path):
        clone = tmp_path / "clone"
        clone.mkdir()
        (home / ".claude" / "skills").mkdir(parents=True)
        (home / ".claude" / "skills" / "cmpnd").symlink_to(clone)
        session = Session(["n"])
        session.run()
        assert session.questions == [offer.INSTALL_QUESTION]

    def test_no_terminal_prints_one_line_and_asks_nothing(self, home: Path):
        session = Session([], tty=False)
        session.run()
        assert session.questions == []
        assert session.lines == ["Run `cmpnd skill install` to install the Cmpnd skill for your coding agents."]

    def test_ci_counts_as_no_terminal(self, home: Path):
        session = Session([], environ={"CI": "true"})
        session.run()
        assert session.questions == []

    def test_no_terminal_with_an_install_prints_nothing(self, home: Path):
        (home / ".claude").mkdir()
        Session(["y"]).run()
        session = Session([], tty=False)
        session.run()
        assert session.lines == []

    def test_no_skill_skips_the_offer_and_the_line(self, home: Path):
        session = Session([], tty=False)
        session.run(no_skill=True)
        assert session.questions == [] and session.lines == []


class TestStaleNotice:
    def test_none_without_an_install(self, home: Path):
        assert offer.stale_notice("0.91.0") is None

    def test_none_when_current_or_newer(self, home: Path):
        (home / ".claude").mkdir()
        Session(["y"]).run()
        assert offer.stale_notice("0.91.0") is None
        assert offer.stale_notice("0.90.0") is None

    def test_names_the_install_when_older(self, home: Path):
        (home / ".claude").mkdir()
        Session(["y"]).run()
        notice = offer.stale_notice("0.92.0")
        assert notice == (
            "The Cmpnd skill at ~/.agents/skills/cmpnd is 0.91.0. Run `cmpnd skill install` to update it."
        )

    def test_version_keeps_its_first_line_and_adds_the_notice_on_stderr(self, home: Path):
        folder = copy_path(home)
        folder.mkdir(parents=True)
        (folder / install.RECORD_NAME).write_text('{"cli_version": "0.1.0", "files": {}}')
        # A source checkout reports 0.0.0+source, which no installed skill is older than,
        # so the child reports a released CLI.
        released_cli = (
            "import importlib.metadata as metadata; real = metadata.version; "
            "metadata.version = lambda name: '0.124.1' if name == 'cmpnd' else real(name); "
            "import cmpnd.cli; cmpnd.cli.main()"
        )
        result = subprocess.run(
            [sys.executable, "-c", released_cli, "--version"],
            capture_output=True,
            text=True,
            env={"HOME": str(home), "PATH": "/usr/bin:/bin"},
        )
        assert result.returncode == 0
        assert result.stdout == "cmpnd 0.124.1\n"
        assert len(result.stdout.splitlines()) == 1
        assert "The Cmpnd skill at ~/.agents/skills/cmpnd is 0.1.0." in result.stderr
