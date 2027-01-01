"""`rdp-kit-client hub`: find, helper and app together. The programs are stand-ins that note how they were
called; the lines are copied from the real one (freerdp-session-hub.c)."""

import os
import signal
import subprocess
import sys
import time
import zipfile

import pytest

if sys.platform == "win32":
    pytest.skip("the stand-ins are shell scripts", allow_module_level=True)

from rdp_kit_client import hub, start

PROGRAM = """#!/bin/sh
[ "$1" = --while ] && { held=$2; shift 2; }
echo "$@" >> "$(dirname "$0")/calls"
shift 2
case $1 in
join) echo "joined as laptop (392 359 702)" ;;
find) [ "$5" = away ] && { echo "away (1 2 3) is not connected to the hub. Is it switched on?" >&2
        echo "482913007 away off"; exit 1; }
    echo "482913007 office on" ;;
app) echo "00:00:01.000Z the hub says: ready"
    cat "/dev/fd/$held"; echo ended >> "$(dirname "$0")/calls" ;;
esac
"""


@pytest.fixture
def calls(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # macOS: config_dir() is in ~/Library
    monkeypatch.setattr(hub, "CLIENT", tmp_path)
    for name, text in ((hub.NAME, PROGRAM), ("sdl-freerdp", '#!/bin/sh\nprintf "app-is:%s\\n" "$@" >> '
                                             '"$(dirname "$0")/app"\nexit $(cat "$(dirname "$0")/code")\n')):
        (tmp_path / name).write_text(text, encoding="utf-8")
        (tmp_path / name).chmod(0o755)
    (tmp_path / "code").write_text("0", encoding="utf-8")
    return tmp_path


def joined():
    assert hub.main(["join", "hub.example", "c0de"]) == 0


def test_not_joined_yet(calls, capsys):
    assert hub.main(["list"]) == 2
    assert capsys.readouterr().err.startswith("This device has not joined a hub yet.")
    assert not (calls / "calls").exists()


@pytest.mark.parametrize("words", [
    ["join", "--help"], ["list", "--help"], ["name", "--help"], ["leave", "--help"],
    ["connect", "--help"], ["connect", "-h"], ["connect", "office", "--help"]])
def test_help_of_every_word(calls, capsys, words):
    """`hub connect --help` took "--help" for a computer and ended with an error about an ID."""
    joined()
    capsys.readouterr()
    asked = (calls / "calls").read_text(encoding="utf-8")
    try:
        assert hub.main(words) == 0
    except SystemExit as stop:  # argparse's own help
        assert stop.code == 0
    said, wrong = capsys.readouterr()
    assert said.startswith(f"usage: {hub.OURS} {words[0]}") and not wrong
    assert f"Example: {hub.OURS} {words[0]}" in said
    assert (calls / "calls").read_text(encoding="utf-8") == asked  # the hub was not asked


def test_connect(calls, capfd):
    joined()
    assert hub.main(["connect", "482", "913", "007", "/u:me"]) == 0
    said = (calls / "calls").read_text(encoding="utf-8").splitlines()
    port = hub.local_port("482913007")
    assert said[1].endswith("hub.example 3395 482 913 007") and " find " in said[1]
    assert said[2].endswith(f"hub.example 3395 482913007 {port}") and said[3] == "ended"
    app = (calls / "app").read_text(encoding="utf-8").replace("app-is:", "").splitlines()
    assert app[:4] == ["/v:127.0.0.1", f"/port:{port}", "/server-name:482-913-007", "/title:office (482 913 007)"]
    assert "/transport:auto" in app and not any(a.startswith("/cert") for a in app)  # the app asks
    assert app[-1] == "/u:me" and not any("482913007" in a for a in app)


def test_killed_it_leaves_no_helper(calls):
    joined()
    (calls / "sdl-freerdp").write_text('#!/bin/sh\ntouch "$(dirname "$0")/up"; sleep 3\n', encoding="utf-8")
    run = f"import pathlib; from rdp_kit_client import hub; hub.CLIENT = pathlib.Path({str(calls)!r}); hub.main(['connect', 'office'])"
    program = subprocess.Popen([sys.executable, "-c", run], env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    end = time.monotonic() + 20
    while not (calls / "up").exists() and time.monotonic() < end:
        time.sleep(0.05)
    program.send_signal(signal.SIGKILL)
    program.wait()
    while "ended" not in (calls / "calls").read_text(encoding="utf-8") and time.monotonic() < end:
        time.sleep(0.05)
    assert "ended" in (calls / "calls").read_text(encoding="utf-8")


def test_the_first_key_is_asked_before_the_app_starts(calls, capfd, monkeypatch):
    joined()
    monkeypatch.setattr(hub, "READY", 2)  # the user takes longer than that
    text = PROGRAM.replace('echo "00:00:01.000Z the hub says: ready"', """echo "00:00:01.000Z first connection to office \
(482 913 007): the user is asked about its key"; echo "Is this the key? [y/N] " >&2; sleep 2.5
    [ -e "$(dirname "$0")/app" ] && echo "too early" >> "$(dirname "$0")/calls"
    [ -e "$(dirname "$0")/no" ] && exit 1; echo "00:00:02.000Z the hub says: ready\"""")
    (calls / hub.NAME).write_text(text, encoding="utf-8")
    assert hub.main(["connect", "office"]) == 0
    said = capfd.readouterr()
    assert "[y/N]" in said.err and "the user is asked" not in said.out
    assert (calls / "app").exists() and "too early" not in (calls / "calls").read_text(encoding="utf-8")
    (calls / "app").unlink()
    (calls / "no").touch()
    assert hub.main(["connect", "office"]) == 1
    assert not (calls / "app").exists()


def test_the_hub_goes_away_during_the_question(calls, capfd, monkeypatch):
    joined()
    monkeypatch.setattr(hub, "READY", 1)
    (calls / hub.NAME).write_text(PROGRAM.replace('echo "00:00:01.000Z the hub says: ready"', """echo "00:00:01.000Z \
first connection to office (482 913 007): the user is asked about its key"; printf "Is this the key? [y/N] " >&2; sleep 2
    echo "The app's window may now ask about a certificate." >&2"""), encoding="utf-8")
    start = time.monotonic()
    assert hub.main(["connect", "office"]) == 2
    assert 2.9 < time.monotonic() - start < 10
    said = capfd.readouterr().err
    assert said.index("[y/N]") < said.index("The hub doesn't answer.") and not (calls / "app").exists()


def test_no_answer_starts_no_app(calls, capfd, monkeypatch):
    joined()
    monkeypatch.setattr(hub, "READY", 0.3)
    (calls / hub.NAME).write_text(PROGRAM.replace("the hub says: ready", "nothing yet"), encoding="utf-8")
    assert hub.main(["connect", "office"]) == 2
    assert "office was not reached within" in capfd.readouterr().err and not (calls / "app").exists()


def test_a_computer_that_is_off_starts_no_app(calls, capfd):
    joined()
    assert hub.main(["connect", "away"]) == 1
    assert "Is it switched on?" in capfd.readouterr().err and not (calls / "app").exists()


def test_the_app_ends_with_an_error(calls, capfd):
    joined()
    (calls / "code").write_text("131", encoding="utf-8")
    assert hub.main(["connect", "office"]) == 131
    assert "The hub still reaches office" in capfd.readouterr().err
    assert (calls / "calls").read_text(encoding="utf-8").count(" find ") == 2


def test_the_same_port_each_time_and_words_when_it_is_taken(calls, capfd):
    joined()
    with hub.socket.create_server(("127.0.0.1", hub.local_port("482913007"))):
        assert hub.main(["connect", "office"]) == 2
    assert "Close it first" in capfd.readouterr().err and not (calls / "app").exists()


def test_leave_keeps_the_key(calls):
    joined()
    (hub.folder() / "line.key").write_text("k", encoding="utf-8")
    assert hub.main(["leave"]) == 0
    assert [p.name for p in hub.folder().iterdir()] == ["line.key"]


def test_a_copy_without_the_program(calls, capsys):
    (calls / hub.NAME).unlink()
    assert hub.main(["join", "h", "c"]) == 2
    assert "has no session hub for this computer" in capsys.readouterr().err


def test_the_command_needs_no_tk(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["rdp-kit-client", "hub", "--help"])
    monkeypatch.setattr(start, "has_tk", lambda: pytest.fail("asked for Tk"))
    with pytest.raises(SystemExit) as end:
        start.main()
    assert end.value.code == 0


@pytest.mark.parametrize("tag, path", [("manylinux_2_34_x86_64", "bin/freerdp-session-hub"),
                                       ("macosx_12_0_arm64", "bin/freerdp-session-hub"),
                                       ("win_amd64", "freerdp-session-hub.exe")])
def test_the_wheel_takes_the_program(tmp_path, tag, path):
    from test_bundle_client import KIT_FILES, bundle_client, plain_wheel, tar_xz

    data = tar_xz({**KIT_FILES, "top/bin/sdl-freerdp": b"a", f"top/{path}": b"h"})
    files = bundle_client.archive_files(data, "x.tar.xz")
    wheel = bundle_client.bundle(plain_wheel(tmp_path), tag, files, tmp_path)
    with zipfile.ZipFile(wheel) as z:
        program = z.getinfo(f"rdp_kit_client/client/{path.removeprefix('bin/')}")
        assert z.read(program) == b"h" and program.external_attr >> 16 & 0o111
