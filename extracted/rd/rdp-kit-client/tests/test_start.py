"""Starting without Tk, and the glyphs for a Tk without Xft; no display needed."""

import json
import os
import subprocess
import sys

import pytest

from rdp_kit_client import app, start


def test_uvx_starts_again_with_uvs_own_python(monkeypatch):
    monkeypatch.setenv("UV", "/opt/uv/uv")
    monkeypatch.delenv(start.AGAIN, raising=False)
    monkeypatch.setattr(sys, "argv", ["rdp-kit-client", "--flag"])
    assert start.again_with_uv("0.3.1") == [
        "/opt/uv/uv", "tool", "run", "--from", "rdp-kit-client==0.3.1", "rdp-kit-client", "--flag"]


def test_the_second_start_asks_uv_for_its_own_python(monkeypatch):
    monkeypatch.setattr(start, "has_tk", lambda: False)
    monkeypatch.setenv("UV", "/opt/uv/uv")
    monkeypatch.setenv("UV_PYTHON_PREFERENCE", "system")  # the user's, overridden
    monkeypatch.setenv(start.AGAIN, "")  # empty: not tried yet; undone after the test
    monkeypatch.setattr("rdp_kit_client.__version__", "0.3.1")
    monkeypatch.setattr(sys, "argv", ["rdp-kit-client"])
    started = []
    monkeypatch.setattr(start.os, "execv", lambda path, argv: started.append(argv))
    monkeypatch.setattr(start.subprocess, "call", lambda argv: started.append(argv) or 0)
    with pytest.raises(SystemExit):  # the stand-in execv() returns, then call() and exit
        start.main()
    assert started[0] == ["/opt/uv/uv", "tool", "run", "--from", "rdp-kit-client==0.3.1", "rdp-kit-client"]
    assert start.os.environ["UV_PYTHON_PREFERENCE"] == "only-managed"
    assert start.os.environ[start.AGAIN] == "1"


@pytest.mark.parametrize("uv, again, version", [
    ("", "", "0.3.1"),          # not started by uv
    ("/opt/uv/uv", "1", "0.3.1"),  # the second start has no Tk either
    ("/opt/uv/uv", "", "0.0.0"),   # a source checkout
    ("/opt/uv/uv", "", "0.3.1.dev2+g5483caf"),  # between releases: not on PyPI
])
def test_no_second_start(monkeypatch, uv, again, version):
    for name, value in (("UV", uv), (start.AGAIN, again)):
        if value:
            monkeypatch.setenv(name, value)
        else:
            monkeypatch.delenv(name, raising=False)
    assert start.again_with_uv(version) is None


def test_without_tk_it_says_what_to_do(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["rdp-kit-client"])  # not pytest's own arguments
    monkeypatch.setattr(start, "has_tk", lambda: False)
    monkeypatch.delenv("UV", raising=False)
    with pytest.raises(SystemExit) as stop:
        start.main()
    assert "uvx --managed-python rdp-kit-client" in str(stop.value.code)
    assert "python3-tk" in str(stop.value.code)


FONT = """Can't find a usable tk.tcl in the following directories:
    //zipfs:/app/tk_library //zipfs:/lib/tk

/opt/python/lib/tk9.0/tk.tcl: failed to allocate font due to internal system font engine problem
failed to allocate font due to internal system font engine problem
    while executing
"font metrics $font -linespace"


This probably means that tk wasn't installed properly.
"""  # Tk 9.0.3 of python-build-standalone's 3.13.18, on a Debian 13 without fontconfig


@pytest.mark.parametrize("tk_says, words, not_words", [
    ("no display name and no $DISPLAY environment variable", "there is no screen here", "apt"),
    ('couldn\'t connect to display ":77"', "there is no screen here", "apt"),
    (FONT, "sudo apt install fontconfig fonts-dejavu-core", "tk.tcl"),
    ("something else", "Tk says: something else", "screen"),
])
def test_when_tk_cannot_start_it_says_why_and_ends_with_1(monkeypatch, tk_says, words, not_words):
    def no_window():
        raise app.tk.TclError(tk_says)
    monkeypatch.setattr(app, "move_client_hotkeys", lambda: None)
    monkeypatch.setattr(app, "set_dpi_awareness", lambda: None)
    monkeypatch.setattr(app.tk, "Tk", no_window)
    with pytest.raises(SystemExit) as stop:
        app.main()
    said = stop.value.code  # a text: Python prints it and ends with 1
    assert said.startswith("RDP Kit Client can't open its window") and words in said and not_words not in said
    assert len(said.splitlines()) <= 3


@pytest.mark.skipif(sys.platform != "linux", reason="a screen is a DISPLAY only on Linux")
def test_without_a_screen_there_is_no_traceback(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    done = subprocess.run([sys.executable, "-c", "import sys; sys.argv[1:] = []; from rdp_kit_client import start; "
                           "start.main()"], env={**env, "HOME": str(tmp_path), "XDG_CONFIG_HOME": str(tmp_path)},
                          capture_output=True, encoding="utf-8", errors="replace", timeout=60, check=False)
    assert done.returncode == 1 and done.stdout == ""
    assert done.stderr.startswith("RDP Kit Client can't open its window: there is no screen here."), done.stderr


class FakeTk:
    def __init__(self, system, fonts):
        self.answers = {("tk", "windowingsystem"): system,
                        ("::tk::pkgconfig", "get", "fontsystem"): fonts}

    def call(self, *words):
        return self.answers[words]


class FakeRoot:
    def __init__(self, system, fonts):
        self.tk = FakeTk(system, fonts)


@pytest.mark.parametrize("system, fonts, plain", [
    ("x11", "x11", True),    # Tk without Xft: X core fonts
    ("x11", "xft", False),
    ("win32", "", False),
    ("aqua", "", False),
])
def test_glyphs(monkeypatch, system, fonts, plain):
    from rdp_kit_client import app
    monkeypatch.setattr(app, "GLYPHS", dict(app.GLYPHS))
    assert app.use_glyphs(FakeRoot(system, fonts)) is plain
    assert app.GLYPHS["dots"] == ("..." if plain else "…")
    assert app.GLYPHS["dot"] == ("*" if plain else "•")


@pytest.fixture
def prefs(tmp_path, monkeypatch):
    """The client's settings file, in a home of its own."""
    monkeypatch.setattr(app, "IS_WIN", False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    return tmp_path / "freerdp" / "sdl-freerdp.json"


def test_the_first_start_moves_the_hotkeys_off_right_shift(prefs):
    app.move_client_hotkeys()
    assert json.loads(prefs.read_text(encoding="utf-8")) == {
        "SDL_KeyModMask": ["KMOD_RALT", "KMOD_RSHIFT"]}


def test_a_settings_file_that_exists_is_left_alone(prefs):
    prefs.parent.mkdir()
    prefs.write_text('{ "SDL_Fullscreen": true }', encoding="utf-8")
    app.move_client_hotkeys()
    assert prefs.read_text(encoding="utf-8") == '{ "SDL_Fullscreen": true }'


def test_a_folder_that_cannot_be_written_stops_nothing(prefs):
    prefs.parent.write_text("a file where the folder should be", encoding="utf-8")
    app.move_client_hotkeys()
    assert prefs.parent.read_text(encoding="utf-8") == "a file where the folder should be"


def test_the_client_looks_under_dot_config_on_a_mac_too(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "IS_WIN", False)
    monkeypatch.setattr(app, "IS_MAC", True)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))  # Path.home() on the Windows runner
    monkeypatch.setenv("XDG_CONFIG_HOME", "")  # empty must not mean the current folder
    assert app.client_prefs_file() == tmp_path / ".config" / "freerdp" / "sdl-freerdp.json"


def test_windows_keeps_it_in_appdata(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "IS_WIN", True)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert app.client_prefs_file() == tmp_path / "freerdp" / "sdl-freerdp.json"


@pytest.mark.parametrize("argv, code, text", [
    (["--version"], 0, "rdp-kit-client 1.2.3"),
    (["-V"], 0, "rdp-kit-client 1.2.3"),
    (["--version"], 0, "kit: not known (not a release)\nrdp-kit-client 1.2.3"),  # 1.2.3: no release
    (["--help"], 0, "usage: rdp-kit-client [--version | --help]"),
    (["--doctor"], 2, "rdp-kit-client: unknown option --doctor"),
])
def test_an_option_is_answered_and_never_opens_the_window(monkeypatch, capsys, argv, code, text):
    """2026-12-07: `rdp-kit-client --version` opened the window (on a Mac, from ssh)."""
    monkeypatch.setattr("rdp_kit_client.__version__", "1.2.3")
    monkeypatch.setattr(sys, "argv", ["rdp-kit-client", *argv])
    monkeypatch.setattr(start, "has_tk", lambda: pytest.fail("the window path was taken"))
    with pytest.raises(SystemExit) as stop:
        start.main()
    assert stop.value.code == code
    out = capsys.readouterr()
    assert text in (out.out if code == 0 else out.err)


def test_without_a_console_the_answer_goes_to_a_message_box(monkeypatch):
    """The Windows launcher of a window program has no console: sys.stdout is None there."""
    shown = []
    monkeypatch.setattr(sys, "stdout", None)
    import tkinter
    from tkinter import messagebox
    monkeypatch.setattr(tkinter, "Tk", lambda: type("R", (), {"withdraw": lambda s: None, "destroy": lambda s: None})())
    monkeypatch.setattr(messagebox, "showinfo", lambda title, text: shown.append((title, text)))
    start.say(0, "rdp-kit-client 1.2.3")
    assert shown == [("RDP Kit Client", "rdp-kit-client 1.2.3")]


def test_no_option_opens_the_window():
    assert start.command_line([]) is None


@pytest.mark.parametrize("version, release", [
    ("20261213.2", "20261213.2"), ("20261213.10", "20261213.10")])
def test_version_leads_with_the_kit_release(monkeypatch, capsys, tmp_path, version, release):
    """One number (2026-12-13): the app is the kit release whose client it bundles, ;
    --version says the kit's number first."""
    from rdp_kit_client import about
    monkeypatch.setattr(about, "OWN_CLIENT", tmp_path)  # no bundled client: the kit's own pack
    monkeypatch.setattr("rdp_kit_client.__version__", version)
    monkeypatch.setattr(sys, "argv", ["rdp-kit-client", "--version"])
    with pytest.raises(SystemExit):
        start.main()
    assert capsys.readouterr().out == f"kit {release}\nrdp-kit-client {version}\n"
