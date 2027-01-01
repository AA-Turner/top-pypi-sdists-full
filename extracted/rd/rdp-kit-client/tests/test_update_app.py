"""The app replaced: the helper that goes on after the window, uvx, and the button in the window."""

import json
import os
import shutil
import subprocess
import sys
import threading
import time

import pytest
from fake_index import index  # noqa: F401  (a fixture)
from fake_releases import HAVE, NEW, fake  # noqa: F401  (a fixture)
from helpers import pump
from test_updates_ui import button, released, run_for, texts  # noqa: F401  (released: a fixture)

from rdp_kit_client import app, update, updates

# the window of the test's wheels: writes down which version it is and how the update ended
WINDOW = '''
import json, os, pathlib, sys
from rdp_kit_client import __version__, updates
def main():
    updates.settled(pathlib.Path(sys.prefix), __version__)
    seen = {"version": __version__, "result": os.environ.get("RDP_KIT_CLIENT_UPDATED"), "mark": os.environ.get("MARK")}
    with open(os.environ["SEEN"] + ".part", "w", encoding="utf-8") as f:
        json.dump(seen, f)
    os.replace(os.environ["SEEN"] + ".part", os.environ["SEEN"])
'''
# a window with a press on Update now: get it, hand over, and stay a moment
PRESS = '''
import sys, time
from pathlib import Path
from rdp_kit_client import __version__, update, updates
newer = updates.look(__version__)
update.prepare(newer).go(lost="lost")
print("handed over", flush=True)
time.sleep(1.5)
'''


def seen(path, timeout=60):
    end = time.monotonic() + timeout
    while not path.exists():
        assert time.monotonic() < end, "no window came back"
        time.sleep(0.05)
    return json.loads(path.read_text(encoding="utf-8"))


def press(index, python):  # noqa: F811
    index.env |= {"SEEN": str(index.folder / "seen.json"), "MARK": "kept"}
    done = subprocess.run([str(python), "-c", PRESS], env=index.env, capture_output=True, encoding="utf-8", timeout=120)
    assert done.stdout == "handed over\n", done.stderr
    return seen(index.folder / "seen.json")


def test_the_helper_waits_for_the_window_puts_the_new_one_and_opens_it(index):  # noqa: F811
    window = {"app.py": WINDOW}
    index.publish(HAVE, window)
    index.install(HAVE)
    index.publish(NEW, window)
    begin = time.monotonic()
    result = press(index, index.folder / "tools" / updates.NAME / "bin" / "python")
    assert result == {"version": NEW, "result": f"from {HAVE}", "mark": "kept"}
    assert time.monotonic() - begin > 1.5 and index.version() == NEW and len(index.downloads()) == 2  # HAVE and NEW
    pump_until(lambda: not list((index.folder / "state").rglob("update-*")))


def pump_until(true, timeout=10):
    end = time.monotonic() + timeout
    while not true():
        assert time.monotonic() < end
        time.sleep(0.05)


def test_the_old_window_comes_back_when_the_helper_fails(index):  # noqa: F811
    index.publish(HAVE, {"app.py": WINDOW})
    index.install(HAVE)
    broken = index_source() + "\ndef put(*a):\n    raise Failed('a fault')\n"
    index.publish(NEW, {"app.py": WINDOW, "updates.py": broken.replace("https://", f"{index.server.base}/")})
    result = press(index, index.folder / "tools" / updates.NAME / "bin" / "python")
    assert result == {"version": HAVE, "result": "failed a fault", "mark": "kept"}
    assert index.version() == HAVE


def rest(index):  # noqa: F811
    """What an update must not leave beside the tools."""
    return [p.name for p in (index.folder.rglob("*-before*"))] + [p.name for p in index.folder.rglob("update-*")]


def test_a_new_window_that_does_not_open_gives_way_to_the_old_one_without_a_network(index):  # noqa: F811
    index.publish(HAVE, {"app.py": WINDOW})
    index.install(HAVE)
    index.publish(NEW, {"app.py": "import sys\ndef main():\n    sys.exit(1)\n"})
    for name in list(index.server.answers):
        if name.startswith("/files/") and HAVE in name:
            index.server.answers[name] = 503
    result = press(index, index.folder / "tools" / updates.NAME / "bin" / "python")
    assert result == {"version": HAVE, "result": f"failed the window of version {NEW} doesn't open. "
                                                 f"Version {HAVE} is still here", "mark": "kept"}
    assert index.version() == HAVE
    pump_until(lambda: not rest(index))


def test_the_old_version_waits_until_a_window_of_the_new_one_was_there(index):  # noqa: F811
    index.publish(HAVE, {"app.py": WINDOW})
    index.install(HAVE)
    index.publish(NEW, {"app.py": WINDOW})
    index.env["SEEN"] = str(index.folder / "seen.json")
    assert index.run("update").returncode == 0  # at a terminal: no window yet
    kept = index.folder / f".{updates.NAME}-before"
    assert (kept / "bin" / updates.NAME).exists() and updates.NAME in index.uv("tool", "list").stdout
    assert index.uv("tool", "upgrade", "--all").returncode == 0  # uv is not disturbed by it
    assert index.run().returncode == 0 and seen(index.folder / "seen.json")["version"] == NEW
    assert not rest(index)


def index_source():
    with open(updates.__file__, encoding="utf-8") as f:
        return f.read()


def test_uvx_starts_the_new_one_now_and_from_then_on(index):  # noqa: F811
    window = {"app.py": WINDOW}
    index.publish(HAVE, window)
    first = index.uv("tool", "run", updates.NAME, "--version")
    assert HAVE in first.stdout, first.stderr
    index.publish(NEW, window)
    assert HAVE in index.uv("tool", "run", updates.NAME, "--version").stdout  # plain uvx stays with what it has
    done = index.uv("tool", "run", updates.NAME, "update")
    assert done.returncode == 0 and f"One step back: uvx {updates.NAME}@{HAVE}" in done.stdout, done.stdout
    assert NEW in index.uv("tool", "run", updates.NAME, "--version").stdout


def test_another_way_of_installing_shows_the_command_only(index, tmp_path):  # noqa: F811
    index.publish(HAVE)
    index.publish(NEW)
    venv = tmp_path / "venv"
    assert index.uv("venv", str(venv)).returncode == 0
    assert index.uv("pip", "install", "--python", str(venv), f"{updates.NAME}=={HAVE}").returncode == 0
    index.server.requests.clear()
    done = subprocess.run([str(venv / "bin" / updates.NAME), "update"], env=index.env, capture_output=True,
                          encoding="utf-8", timeout=60)
    assert done.returncode == 1 and done.stdout.endswith(f"To update: uv pip install --upgrade {updates.NAME}\n")
    assert index.downloads() == []


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="tried with a real program on Linux")
def test_a_running_session_is_seen(monkeypatch, tmp_path):
    program = tmp_path / "sdl-freerdp"
    monkeypatch.setattr(updates, "CARRIED", tmp_path)
    assert not update.session_runs()  # no client of our own
    shutil.copy(shutil.which("sleep"), program)
    before = program.read_bytes()
    assert not update.session_runs()
    session = subprocess.Popen([str(program), "30"])
    try:
        pump_until(update.session_runs)
    finally:
        session.kill()
        session.wait()
    assert program.read_bytes() == before


# --- the button ----------------------------------------------------------------------------------


@pytest.fixture
def pressable(released, monkeypatch, tmp_path):  # noqa: F811
    """A window with the line and the button; what a press does is written down instead of done."""
    did = []
    folder = tmp_path / "update-x"

    class Prepared(update.Prepared):
        def go(self, window=True, lost=""):
            did.append(("hand over", self.newer.version))

    def prepare(newer):
        did.append(("prepare", newer.version))
        folder.mkdir()
        return Prepared(newer, folder)

    monkeypatch.setattr(update, "can", lambda: True)
    monkeypatch.setattr(update, "session_runs", lambda: False)
    monkeypatch.setattr(update, "prepare", prepare)
    return did, folder


def show(ui):
    ui._show_newer(updates.Newer(NEW, "New."), "")
    return button(ui.update_bar, "Update now")


def test_nothing_starts_without_the_press(pressable, fake, fake_client, make_ui):  # noqa: F811
    ui = make_ui()
    ui.look_by_itself(True)
    pump(ui, lambda: ui.update_bar)
    run_for(ui, 1)
    assert pressable[0] == [] and button(ui.update_bar, "Update now")


def test_not_during_a_session(pressable, fake_client, make_ui, monkeypatch):
    ui = make_ui()
    now = show(ui)
    ui.sessions.append(object())
    now.invoke()
    assert "Not while a connection is open. End it, then press Update now." in texts(ui.update_bar)
    ui.sessions.clear()
    monkeypatch.setattr(update, "session_runs", lambda: True)  # another window's
    now.invoke()
    run_for(ui, 0.5)
    assert pressable[0] == [] and ui.update_bar.winfo_exists()


@pytest.mark.parametrize("when", ["while it is fetched", "while the question waits"])
def test_a_session_opened_meanwhile_stays(pressable, fake_client, make_ui, monkeypatch, when):
    did, folder = pressable
    ui = make_ui()
    fetched, prepare = threading.Event(), update.prepare
    monkeypatch.setattr(update, "prepare", lambda newer: fetched.wait(10) and prepare(newer))
    show(ui).invoke()
    if when == "while it is fetched":
        ui.sessions.append(object())
    else:
        monkeypatch.setattr(ui, "_may_leave", lambda: ui.sessions.append(object()) or True)
    fetched.set()
    pump(ui, lambda: not ui.updating)
    assert did == [("prepare", NEW)] and not folder.exists()
    assert "Not while a connection is open. End it, then press Update now." in texts(ui.update_bar)
    ui.sessions.clear()


def test_not_while_another_window_is_open(pressable, fake_client, make_ui, monkeypatch):
    """Windows: asked before anything is fetched, and again before the window closes."""
    did, folder = pressable
    ui = make_ui()
    others = [True]
    monkeypatch.setattr(update, "other_window", lambda prefix: others.pop(0))
    words = "Another window of this app is open. Close it, then press Update now."
    now = show(ui)
    now.invoke()
    assert words in texts(ui.update_bar) and did == []
    others += [False, True]
    now.invoke()
    pump(ui, lambda: not ui.updating)
    assert words in texts(ui.update_bar) and did == [("prepare", NEW)] and not folder.exists()


def test_a_failed_check_is_said_and_the_window_stays(pressable, fake_client, make_ui, monkeypatch):
    def refuse(newer):
        raise updates.Failed("wrong checksum")

    monkeypatch.setattr(update, "prepare", refuse)
    ui = make_ui()
    show(ui).invoke()
    pump(ui, lambda: "Not updated, nothing was changed: wrong checksum" in texts(ui.update_bar))
    assert not button(ui.update_bar, "Update now").instate(["disabled"]) and pressable[0] == []


def test_unsaved_changes_are_asked_about_first(pressable, fake_client, make_ui, monkeypatch):
    did, folder = pressable
    ui = make_ui()
    monkeypatch.setattr(ui, "_may_leave", lambda: False)
    show(ui).invoke()
    pump(ui, lambda: did and not ui.updating)
    assert did == [("prepare", NEW)] and not folder.exists() and ui.winfo_exists()


def test_the_press_hands_over_and_closes_the_window(pressable, fake_client, make_ui, monkeypatch):
    ui = make_ui()
    closed = []
    monkeypatch.setattr(ui.root, "destroy", lambda: closed.append(True))
    show(ui).invoke()
    pump(ui, lambda: closed)
    assert pressable[0] == [("prepare", NEW), ("hand over", NEW)]
    monkeypatch.undo()


@pytest.mark.parametrize("result, words", [
    (f"from {HAVE}", f"This is version {NEW} now. One step back: uv tool install {updates.NAME}=={HAVE}"),
    ("failed another window of the app is still open", "Not updated: another window of the app is still open"),
])
def test_the_next_window_says_how_it_ended_once(released, fake_client, make_ui, monkeypatch, result, words):  # noqa: F811
    monkeypatch.setattr(app, "__version__", NEW)
    monkeypatch.setenv(update.RESULT, result)
    ui = make_ui()
    pump(ui, lambda: ui.update_bar)
    assert words in texts(ui.update_bar) and update.RESULT not in os.environ
    button(ui.update_bar, "Close").invoke()
    assert ui.update_bar is None
