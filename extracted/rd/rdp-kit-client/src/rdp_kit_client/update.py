"""The app replaced by a newer version, after a press on Update now or `rdp-kit-client update`.

First the new version is fetched, checked and started once in a folder of its own (updates.get);
until then nothing that is installed has changed. Then, by the way it was installed:
- uv tool install: a program can't be replaced while it runs (Windows holds its files), so the
  window closes and the new version, out of that folder, waits for that, puts itself in place
  (updates.put) and starts the window again. That helper is this module's finish(). It runs already,
  and has said so, when the window closes; when no window can be opened any more, it says that.
- uvx: nothing is installed; the new version goes into uv's cache and is what starts from then on.
- any other way: only the command is shown.
"""

from __future__ import annotations

import errno
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from rdp_kit_client import __version__, updates
from rdp_kit_client.names import ENV
from rdp_kit_client.sessionlog import logs_dir
from rdp_kit_client.start import box

FINISH = "_finish-update"  # start.py hands it to finish()
RESULT = ENV + "UPDATED"  # how it ended, for the window that starts after it: "from <old>" or "failed <why>"
READY = "ready"  # the helper's one word: it runs, and waits for the window to close
WAIT_READY = 120.0  # seconds for that word
WAIT_WINDOW = 60.0  # and for the new window to come
WAIT_STAYS = 10.0  # and for a window that can't open to end


def can() -> bool:
    """The button is there only where it can do what it says."""
    return updates.way()[0] in (updates.TOOL, updates.UVX) and updates.uv() is not None


def session_runs() -> bool:
    """A session of any window runs the client this package carries (that one is replaced too). A
    program that runs can't be opened for writing on Linux and Windows; nothing is written."""
    program = updates.CARRIED / ("sdl-freerdp.exe" if sys.platform == "win32" else "sdl-freerdp")
    if sys.platform == "darwin":
        try:
            listed = subprocess.run(["/bin/ps", "-axo", "comm="], capture_output=True, encoding="utf-8",
                                    errors="replace", timeout=10).stdout.splitlines()
        except (OSError, subprocess.SubprocessError):
            return False
        return str(program) in listed
    try:
        with program.open("r+b"):
            return False
    except OSError as e:
        return e.errno == errno.ETXTBSY or (sys.platform == "win32" and isinstance(e, PermissionError))


_mark = None  # this window's own file, held open as long as it runs


def mark_window(prefix: Path) -> None:
    """Windows: a file that is open can't be removed there, so another window can tell that this one runs."""
    global _mark
    if updates.HOLDS and (prefix / updates.RECEIPT).is_file():
        try:
            _mark = open(prefix / f"window-{os.getpid()}.open", "w", encoding="utf-8")  # noqa: SIM115
        except OSError:  # then the rename of the folder says it, a little later
            pass


def other_window(prefix: Path) -> bool:
    """Windows: another window of this installation is open, so it can't be replaced."""
    if updates.HOLDS:
        for mark in prefix.glob("window-*.open"):
            if mark.name != f"window-{os.getpid()}.open":
                try:
                    os.remove(mark)  # one that ended
                except FileNotFoundError:
                    pass
                except PermissionError:
                    return True
    return False


@dataclass
class Prepared:
    """The new version, fetched, checked and tried, and what waits to put it in place."""
    newer: updates.Newer
    folder: Path
    helper: subprocess.Popen | None = None

    def go(self, window: bool = True, lost: str = "") -> None:
        """What was prepared happens once this program has ended: the helper waits for the end of its
        stdin, which comes with the end of this process, however that comes. lost: what it says, in the
        language of the window, when no window can be opened any more."""
        if self.helper is None:  # uvx: the new version simply starts
            subprocess.Popen(_uvx(self.newer) + [updates.NAME], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, env=os.environ | {RESULT: f"from {__version__}"}, **ALONE)
            return
        # through the pipe, not on the command line, where every user of this computer could read it
        work = {"version": self.newer.version, "have": __version__, "folder": str(self.folder), "prefix": sys.prefix,
                "window": window, "env": dict(os.environ), "lost": lost}
        self.helper.stdin.write(json.dumps(work).encode("utf-8"))
        self.helper.stdin.flush()

    def drop(self) -> None:
        """Not now."""
        if self.helper is not None:
            _let_go(self.helper)
        shutil.rmtree(self.folder, ignore_errors=True)


ALONE = {"start_new_session": True, "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def _uvx(newer: updates.Newer) -> list[str]:
    return [updates.uv(), "tool", "run", "--from", f"{updates.NAME}=={newer.version}"]


def _let_go(helper: subprocess.Popen) -> None:
    """A helper that was given no work ends without touching anything."""
    try:
        helper.stdin.close()
        helper.wait(5)
    except (OSError, subprocess.SubprocessError):
        helper.kill()


def _helper(newer: updates.Newer, folder: Path) -> subprocess.Popen:
    """finish() of the new version, running and waiting for work; Failed when it doesn't come to that."""
    with (folder / "helper.log").open("wb") as log:
        helper = subprocess.Popen([updates.uv(), *updates.new_version(newer, folder, FINISH)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=log, cwd=Path.home(), **ALONE)
    said: list[bytes] = []
    listen = threading.Thread(target=lambda: said.append(helper.stdout.readline()), daemon=True)
    listen.start()
    listen.join(WAIT_READY)
    if said and said[0].strip() == READY.encode():
        return helper
    _let_go(helper)
    words = (folder / "helper.log").read_text(encoding="utf-8", errors="replace")
    raise updates.Failed(updates.uvs_words(words) if words.strip() else
                         f"version {newer.version} can't be put in place: it doesn't start")


def prepare(newer: updates.Newer, helper: bool = True) -> Prepared:
    """The new version fetched, checked and tried, and the helper waiting; Failed when not, and then
    nothing has changed."""
    folder = updates.new_folder(logs_dir().parent)
    try:
        updates.get(newer, folder)
        if updates.way()[0] == updates.UVX:  # into the cache uvx starts from, held against the same SHA-256
            updates.fetched(newer, folder)
            updates.run_uv(*_uvx(newer)[1:], "python", "-I", "-c", updates.START)
            helper = False
        return Prepared(newer, folder, _helper(newer, folder) if helper else None)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def _open(prefix: Path, env: dict) -> subprocess.Popen | None:
    scripts = prefix / ("Scripts" if os.name == "nt" else "bin")
    program = scripts / (updates.NAME + (".exe" if os.name == "nt" else ""))
    try:
        return subprocess.Popen([str(program)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True, env=env)
    except OSError:
        return None


def _opens(prefix: Path, env: dict) -> bool:
    """The new window, and it is there: then it removes the old version (updates.settled). False when it
    ends with a fault before that; the person may close it at once. One that only takes long is left alone,
    and the old version with it."""
    window = _open(prefix, env)
    end = time.monotonic() + WAIT_WINDOW
    while window and updates.waits(prefix) and time.monotonic() < end:
        if window.poll() is not None:
            return window.returncode == 0 or not updates.waits(prefix)
        time.sleep(0.2)
    return window is not None


def _stays(window: subprocess.Popen | None) -> bool:
    """The window was not one that ends at once with a fault."""
    try:
        return window is not None and window.wait(WAIT_STAYS) == 0
    except subprocess.TimeoutExpired:
        return True


def finish() -> int:
    """The helper: the new version, out of its folder, once the old one has ended. Older versions
    write what it reads here, so a later version still says READY first and takes all of these fields."""
    print(READY, flush=True)
    given = sys.stdin.buffer.read()
    if not given:  # not now, after all
        return 1
    work = json.loads(given.decode("utf-8"))
    prefix, folder = Path(work["prefix"]), Path(work["folder"])
    result = f"from {work['have']}"
    try:
        updates.put(updates.Newer(work["version"]), folder, prefix, work["have"])
        if work["window"] and not _opens(prefix, work["env"] | {RESULT: result}):
            updates.undo(folder, prefix, work["have"], f"the window of version {work['version']} doesn't open")
    except Exception as e:  # noqa: BLE001 (whatever it was: the window comes back and says it)
        result = f"failed {updates.plain(str(e), 400)}"
        if not (_stays(_open(prefix, work["env"] | {RESULT: result})) if work["window"] else updates.works(prefix)):
            box(1, f"{work['lost']}\n\n{e}", above=True)
    if os.name != "nt":  # Windows holds the files this runs from: the next update removes them
        shutil.rmtree(folder, ignore_errors=True)
    return 0


LOST = f"The update did not work, and the app can't be opened now. This command repairs it: {updates.REPAIR}"


def back_to(have: str) -> str:
    """One step back by hand, the way this copy was installed."""
    return (f"uv tool install {updates.NAME}=={have}" if updates.way()[0] == updates.TOOL
            else f"uvx {updates.NAME}@{have}")


def main() -> int:
    """`rdp-kit-client update`: the button, at a terminal."""
    def say(line: str) -> None:
        if sys.stdout is not None:  # a window program on Windows has no terminal
            print(line, flush=True)

    kind, command = updates.way()
    untouched = " Nothing was changed."
    try:
        newer = updates.look(__version__)
        if not newer:
            say(f"You have the newest version for this system ({__version__}).")
            return 0
        say(updates.said(newer, __version__))
        if not can():
            say(updates.how(command))
            return 1
        if session_runs():
            say("Not now: a connection is open. End it, then run this again. Nothing was changed.")
            return 1
        if other_window(Path(sys.prefix)):
            say("Not now: a window of the app is open. Close it, then run this again. Nothing was changed.")
            return 1
        say("Getting it and checking it…" + ("" if updates.signature_checked_here() else f" {updates.UNSIGNED}"))
        prepared = prepare(newer, helper=updates.HOLDS)
        folder = prepared.folder
        if prepared.helper:  # this very program is in the way
            prepared.go(window=False, lost=LOST)
            say(f"Version {newer.version} is checked, and is put in place once this command has ended. In a minute "
                f"`{updates.NAME} --version` says which one is there; if it is still {__version__}, it did not work.")
            return 0
        if kind == updates.TOOL:
            untouched = ""  # put says itself which version is there
            updates.put(newer, folder, Path(sys.prefix), __version__)
        shutil.rmtree(folder, ignore_errors=True)
    except (updates.Failed, OSError) as e:
        say(f"Not updated: {e}.{untouched}")
        return 1
    say(f"Version {newer.version} starts from now on; a window that is open stays the old one until you close it.\n"
        f"One step back: {back_to(__version__)}")
    return 0
