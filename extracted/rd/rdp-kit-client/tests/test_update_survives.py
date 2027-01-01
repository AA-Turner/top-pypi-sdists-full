"""Whatever fails while the app is replaced, a version that starts is there afterwards: with the real uv,
and with what Windows refuses (fake_windows)."""

import os
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path

import pytest
from fake_index import index  # noqa: F401  (a fixture)
from fake_releases import HAVE, NEW, fake  # noqa: F401  (a fixture)
from fake_windows import WINDOWS
from test_update_app import PRESS, WINDOW, press, pump_until, rest, seen

from rdp_kit_client import start, update, updates

STAYS = WINDOW + '''    import time
    time.sleep(float(os.environ.get("STAY", "0")))
'''


@pytest.fixture(params=["Linux", "Windows"])
def system(request):
    """What is added to the updates.py of the test's wheels."""
    return WINDOWS if request.param == "Windows" else ""


def window(index, more="", app=WINDOW):  # noqa: F811
    return {"app.py": app, "updates.py": index.updates_py() + more}


def prefix_of(index):  # noqa: F811
    return index.folder / "tools" / updates.NAME


def pressed(index):  # noqa: F811
    """The press, not waited for."""
    index.env |= {"SEEN": str(index.folder / "seen.json"), "MARK": "kept"}
    return subprocess.Popen([str(prefix_of(index) / "bin" / "python"), "-c", PRESS.replace("1.5", "0")], env=index.env,
                            stdout=subprocess.PIPE, encoding="utf-8")


def opened(index, stay=0.0):  # noqa: F811
    """The person opens the app, the way they always do; None when there is nothing to open."""
    try:
        return subprocess.Popen([str(index.folder / "bin" / updates.NAME)], stderr=subprocess.DEVNULL,
                                env=index.env | {"SEEN": str(index.folder / "other.json"), "STAY": str(stay)})
    except OSError:
        return None


def test_the_way_of_windows_ends_in_the_new_version(index):  # noqa: F811
    for version in (HAVE, NEW):
        index.publish(version, window(index, WINDOWS))
        if version == HAVE:
            index.install(HAVE)
    assert press(index, prefix_of(index) / "bin" / "python") == {
        "version": NEW, "result": f"from {HAVE}", "mark": "kept"}
    assert index.version() == NEW and f'requirements = [{{ name = "{updates.NAME}" }}]' in updates.receipt(
        prefix_of(index))
    pump_until(lambda: not rest(index))
    assert [p.name for p in (index.folder / "bin").iterdir()] == [updates.NAME]


def test_the_python_stays_when_uv_would_take_another_one_today(index):  # noqa: F811
    old = index.uv("python", "find", "--system", "3.12").stdout.strip()
    if not old:
        pytest.skip("no second Python here")
    for version in (HAVE, NEW):
        index.publish(version, window(index, WINDOWS))
    today, index.env["UV_PYTHON"] = index.env["UV_PYTHON"], old
    index.install(HAVE)
    receipt = prefix_of(index) / updates.RECEIPT
    receipt.write_text("".join(line for line in receipt.read_text(encoding="utf-8").splitlines(True)
                               if not line.startswith("python = ")), encoding="utf-8")  # nobody chose it
    index.env["UV_PYTHON"] = today
    assert press(index, prefix_of(index) / "bin" / "python")["version"] == NEW
    assert "version_info = 3.12" in updates.receipt(prefix_of(index), "pyvenv.cfg")


@pytest.mark.skipif(not Path("/proc").is_dir(), reason="fake_windows finds the files in use in Linux's /proc")
@pytest.mark.parametrize("stay, version, result", [
    (1.5, NEW, f"from {HAVE}"),
    (8, HAVE, "failed another window of the app is still open, or another program uses its files. "
              f"Version {HAVE} is still here")])
def test_the_app_opened_again_at_once_on_windows(index, stay, version, result):  # noqa: F811
    index.publish(HAVE, window(index, WINDOWS, STAYS))
    index.install(HAVE)
    index.publish(NEW, window(index, WINDOWS, STAYS))
    window_of_the_press = pressed(index)
    assert window_of_the_press.stdout.readline() == "handed over\n"
    again = opened(index, stay)
    assert seen(index.folder / "seen.json") == {"version": version, "result": result, "mark": "kept"}
    assert window_of_the_press.wait(10) == again.wait(20) == 0 and index.version() == version


def test_the_app_opened_again_and_again(index, system):  # noqa: F811
    index.publish(HAVE, window(index, system))
    index.install(HAVE)
    index.publish(NEW, window(index, system) | {"blob.txt": "x" * (27 << 20)})
    end = threading.Event()

    def again():
        while not end.wait(0.05):
            if one := opened(index):
                one.wait(30)

    process = pressed(index)
    process.stdout.readline()
    person = threading.Thread(target=again)
    person.start()
    try:
        result = seen(index.folder / "seen.json")
    finally:
        end.set()
        person.join(40)
    assert process.wait(10) == 0 and result["result"].startswith(("from ", "failed another window"))
    assert index.version() == result["version"]


FAILS = '''
_put_uv = run_uv


def run_uv(*args, env=None):
    if args[:2] != ("tool", "install"):
        return _put_uv(*args, env=env)
    import shutil
    {window}
    shutil.rmtree(Path(env["UV_TOOL_DIR"], NAME), ignore_errors=True)
    raise Failed("uv could not do it: Access is denied")
'''


@pytest.mark.parametrize("meanwhile", ["", 'settled(Path(env["UV_TOOL_DIR"], NAME), "%s")' % HAVE],
                         ids=["alone", "with a window of the old one"])
def test_uv_fails_and_takes_the_folder_away(index, system, meanwhile):  # noqa: F811
    index.publish(HAVE, window(index, system))
    index.install(HAVE)
    index.publish(NEW, window(index, system + FAILS.format(window=meanwhile)))
    for name in list(index.server.answers):
        if name.startswith("/files/") and HAVE in name:
            index.server.answers[name] = 503  # no way back over the network
    assert press(index, prefix_of(index) / "bin" / "python") == {
        "version": HAVE, "result": f"failed uv could not do it: Access is denied. Version {HAVE} is still here",
        "mark": "kept"}
    assert index.version() == HAVE
    pump_until(lambda: not rest(index))


@pytest.mark.skipif(getattr(os, "geteuid", lambda: 1)() == 0, reason="root writes into a read-only folder too")
def test_a_launcher_uv_cannot_replace(index):  # noqa: F811
    """The real uv then removes the whole folder of the tool."""
    index.publish(HAVE)
    index.install(HAVE)
    index.publish(NEW)
    (index.folder / "bin").chmod(0o555)
    try:
        done = index.run("update")
    finally:
        (index.folder / "bin").chmod(0o755)
    assert done.returncode == 1 and f"Version {HAVE} is still here" in done.stdout, done.stdout + done.stderr
    assert index.version() == HAVE


def test_a_window_of_the_old_version_keeps_the_way_back(index):  # noqa: F811
    index.publish(HAVE)
    index.install(HAVE)
    index.publish(NEW)
    assert index.run("update").returncode == 0
    updates.settled(prefix_of(index), HAVE)  # one that was still starting
    assert updates.waits(prefix_of(index))
    updates.settled(prefix_of(index), NEW)
    assert not updates.waits(prefix_of(index))


def test_ctrl_c_while_it_is_replaced(index):  # noqa: F811
    """In a terminal the key reaches uv too."""
    index.publish(HAVE)
    index.install(HAVE)
    index.publish(NEW)
    slow, there = index.folder / "slow-uv", index.folder / "there"
    package = next(prefix_of(index).glob("lib/python*/site-packages")) / updates.MODULE
    slow.write_text(f"#!/bin/sh\ncase \"$1 $2\" in 'tool install') rm -r '{package}'; : > '{there}'; sleep 1;; esac\n"
                    f"exec '{index.env['UV']}' \"$@\"\n", encoding="utf-8")
    slow.chmod(0o755)
    process = subprocess.Popen([str(index.folder / "bin" / updates.NAME), "update"], start_new_session=True,
                               env=index.env | {"UV": str(slow)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               encoding="utf-8")
    pump_until(there.exists, 60)
    os.killpg(process.pid, signal.SIGINT)
    os.killpg(process.pid, signal.SIGHUP)  # and the terminal is closed
    said = process.communicate(timeout=60)[0]
    assert index.version() == NEW and process.returncode == 0, said


def test_whatever_ends_the_replacing_the_old_one_is_put_back(index, monkeypatch, tmp_path):  # noqa: F811
    index.publish(HAVE)
    index.install(HAVE)
    prefix = prefix_of(index)

    def ends(*args, env=None):
        shutil.rmtree(prefix)
        raise KeyboardInterrupt

    monkeypatch.setattr(updates, "run_uv", ends)
    with pytest.raises(KeyboardInterrupt):
        updates.put(updates.Newer(NEW), tmp_path, prefix, HAVE)
    assert index.version() == HAVE and not updates.waits(prefix)


def test_pypi_is_ahead_of_github(index):  # noqa: F811
    index.publish(HAVE)
    index.install(HAVE)
    index.publish(NEW)
    index.publish("20261229.11")
    index.releases.pop(0)
    done = index.run("update")
    assert done.returncode == 0 and index.version() == NEW, done.stdout


# --- the window closes only when somebody goes on ------------------------------------------------------


@pytest.mark.parametrize("fault, words", [
    ("shutil.rmtree(folder / 'cache')", "uv could not do it"),
    ("update.FINISH = '--no-such'", "unknown option --no-such")], ids=["uv", "the new version"])
def test_a_helper_that_does_not_start_is_said_before_the_window_closes(index, fault, words):  # noqa: F811
    index.publish(HAVE)
    index.install(HAVE)
    index.publish(NEW)
    script = f'''
import shutil
from rdp_kit_client import __version__, update, updates
get = updates.get
def broken(newer, folder):
    get(newer, folder)
    {fault}
updates.get = broken
try:
    update.prepare(updates.look(__version__))
except updates.Failed as e:
    print("SAID", e)
'''
    done = subprocess.run([str(prefix_of(index) / "bin" / "python"), "-c", script], env=index.env, timeout=120,
                          capture_output=True, encoding="utf-8")
    assert done.stdout.startswith("SAID ") and words in done.stdout, done.stdout + done.stderr
    assert index.version() == HAVE and not rest(index)


def test_a_helper_that_is_not_needed_after_all_changes_nothing(index):  # noqa: F811
    index.publish(HAVE)
    index.install(HAVE)
    index.publish(NEW)
    script = PRESS.replace('.go(lost="lost")', ".drop()")
    done = subprocess.run([str(prefix_of(index) / "bin" / "python"), "-c", script], env=index.env, timeout=120)
    assert done.returncode == 0 and index.version() == HAVE and not rest(index)


@pytest.mark.parametrize("wants_window, there, told", [(True, False, True), (True, True, False),
                                                       (False, False, True), (False, True, False)])
def test_when_nothing_opens_any_more_the_person_is_told_how(monkeypatch, tmp_path, wants_window, there, told):
    shown = []
    work = {"version": NEW, "have": HAVE, "folder": str(tmp_path / "f"), "prefix": str(tmp_path / "p"), "env": {},
            "window": wants_window, "lost": f"This repairs it: {updates.REPAIR}"}

    class Stdin:
        class buffer:
            read = staticmethod(lambda: __import__("json").dumps(work).encode("utf-8"))

    def fails(*args):
        raise updates.Failed("a fault")

    monkeypatch.setattr(update.sys, "stdin", Stdin)
    monkeypatch.setattr(updates, "put", fails)
    monkeypatch.setattr(updates, "works", lambda prefix: there)
    monkeypatch.setattr(update, "_open", lambda prefix, env: subprocess.Popen(["sh", "-c", f"exit {int(not there)}"]))
    monkeypatch.setattr(update, "box", lambda code, text, above: shown.append(text))
    assert update.finish() == 0
    assert shown == ([f"This repairs it: {updates.REPAIR}\n\na fault"] if told else [])


def test_the_box_is_a_real_one(monkeypatch):
    from tkinter import messagebox
    shown = []
    monkeypatch.setattr(messagebox, "showerror", lambda title, text: shown.append((title, text)))
    start.box(1, "words", above=True)
    assert shown == [("RDP Kit Client", "words")]


# --- another window, on Windows ------------------------------------------------------------------------


@pytest.fixture
def held(monkeypatch, tmp_path):
    """As on Windows: a file that another window holds open can't be removed."""
    (tmp_path / updates.RECEIPT).write_text("", encoding="utf-8")
    remove, open_ones = os.remove, set()

    def refuse(path, *args, **kwargs):
        if Path(path).name in open_ones:
            raise PermissionError(13, "The process cannot access the file", str(path))
        return remove(path, *args, **kwargs)

    monkeypatch.setattr(os, "remove", refuse)
    monkeypatch.setattr(updates, "HOLDS", True)
    monkeypatch.setattr(update, "_mark", None)
    return open_ones


def test_another_window_is_seen(held, tmp_path):
    update.mark_window(tmp_path)
    assert not update.other_window(tmp_path)  # this one
    other = tmp_path / "window-1.open"
    other.write_text("", encoding="utf-8")
    assert not update.other_window(tmp_path) and not other.exists()  # one that ended, even by a crash
    other.write_text("", encoding="utf-8")
    held.add(other.name)
    assert update.other_window(tmp_path)
    update._mark.close()


def test_a_window_marks_itself_only_where_it_is_needed(monkeypatch, tmp_path):
    (tmp_path / updates.RECEIPT).write_text("", encoding="utf-8")
    monkeypatch.setattr(updates, "HOLDS", False)
    update.mark_window(tmp_path)
    assert not list(tmp_path.glob("window-*"))


def test_a_receipt_with_the_paths_of_windows():
    text = r'''python = 'C:\Py\python.exe'
entrypoints = [{ name = "a", install-path = "C:/b/a.exe" }, { name = "b", install-path = "C:\\b\\b.exe" }]'''
    assert updates._values("python", text) == [r"C:\Py\python.exe"]
    assert updates._values("install-path", text) == ["C:/b/a.exe", r"C:\b\b.exe"]


def test_time_is_given_to_who_lets_go(monkeypatch, tmp_path):
    (tmp_path / "a").mkdir()
    replace, tries = os.replace, []

    def later(a, b):
        tries.append(a)
        if len(tries) < 3:
            raise PermissionError(13, "Access is denied")
        replace(a, b)

    monkeypatch.setattr(os, "replace", later)
    monkeypatch.setattr(updates, "HOLDS", True)
    begin = time.monotonic()
    updates._move(tmp_path / "a", tmp_path / "b")
    assert (tmp_path / "b").is_dir() and time.monotonic() - begin < 5
