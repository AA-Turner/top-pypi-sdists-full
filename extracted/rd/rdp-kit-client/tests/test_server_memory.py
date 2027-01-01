"""What a server said last time: its codecs and screens per saved connection (server_memory.py),
the Display tab's marks and ticks, and /server-screens at Connect."""

import errno
import json
import os
from datetime import datetime
from pathlib import Path

import pytest
from helpers import log_text, pump

from rdp_kit_client import server_memory as srvmem

# copied from a real run's client log (FreeRDP 20261202.21's SDL client against the kit's X11
# shadow server with three screens: freerdp-comp-sdl-g4 runs/windows-all.v4/client.log)
REAL_CAN = ("[22:19:56:344] [1481446:00169b32] [INFO][com.freerdp.channels.astats.client] - "
            "[astats_on_data_received]: server can: AV1 4:2:0 8-bit: libaom (software); "
            "AV1 4:4:4 8-bit: libaom (software)")
REAL_SCREENS = ("[22:19:56:344] [1481446:00169b32] [INFO][com.freerdp.channels.astats.client] - "
                "[astats_on_data_received]: server screens: 1: 1280x720 at 0,0 (primary, shared); "
                "2: 1280x720 at 1280,0 (shared); 3: 1280x720 at 2560,0 (shared)")
WHEN = datetime(2026, 12, 3, 9, 30)
LAB = {"host": "rdp.example.com", "port": ""}


def test_the_real_lines_read():
    what, text = srvmem.read_line(REAL_CAN)
    assert what == srvmem.CAN
    assert srvmem.parse_abilities(text) == [
        srvmem.Ability("AV1", 420, 8, "libaom", "software", False),
        srvmem.Ability("AV1", 444, 8, "libaom", "software", False)]
    what, text = srvmem.read_line(REAL_SCREENS)
    assert what == srvmem.SCREENS
    assert srvmem.parse_screens(text) == [srvmem.Screen(1, 1280, 720, 0, 0, True),
                                          srvmem.Screen(2, 1280, 720, 1280, 0, False),
                                          srvmem.Screen(3, 1280, 720, 2560, 0, False)]


@pytest.mark.parametrize("line", [
    "[INFO][fake] - connected",
    "[INFO][com.freerdp.client.SDL] - [x]: /server-screens: the server has no screen 3 (it has 2)",
    "this server can: AV1 4:2:0 8-bit",  # the overlay's own words, not the channel's
])
def test_other_lines_are_not_lists(line):
    assert srvmem.read_line(line) is None


def test_odd_entries_are_left_out_the_rest_kept():
    text = ("HEVC 4:4:4 10-bit: Kvazaar (hardware, off); garbage; H.264 4:2:0 8-bit OpenH264 "
            "(software); H.264 4:2:0 8-bit: Media Foundation (hardware); AV2 4:4:4 8-bit: libavm")
    assert srvmem.parse_abilities(text) == [
        srvmem.Ability("HEVC", 444, 10, "Kvazaar", "hardware", True),
        srvmem.Ability("H.264", 420, 8, "Media Foundation", "hardware", False)]
    assert srvmem.parse_abilities("no video codec") == []
    assert srvmem.parse_screens("none") == []
    # negative places (a screen left of the primary), one number once, 0 is no screen
    assert srvmem.parse_screens("2: 800x600 at -800,0; 2: 1x1 at 0,0; 0: 1x1 at 0,0; x") == [
        srvmem.Screen(2, 800, 600, -800, 0, False)]


@pytest.mark.parametrize("row, i444, said", [
    ("av1", False, ("could", "")),
    ("av1", True, ("could", "")),
    ("hevc", True, ("off", "")),          # every HEVC entry is off
    ("h264", True, ("other", "4:2:0")),   # only 4:2:0 told
    ("av2", True, ("couldn't", "")),      # not named at all
    ("rfx", True, ("", "")),              # the list never names RemoteFX
])
def test_codec_hints(row, i444, said):
    abilities = srvmem.parse_abilities(
        "AV1 4:2:0 8-bit: libaom (software); AV1 4:4:4 8-bit: libaom (software); "
        "HEVC 4:4:4 8-bit: Kvazaar (software, off); H.264 4:2:0 8-bit: OpenH264 (software)")
    assert srvmem.codec_hint(row, i444, abilities) == said


@pytest.mark.parametrize("pick, windows, windows_ok, value, dropped, no_windows", [
    ("1,3", False, True, "1,3", [], False),
    ("3, 1,3", True, True, "3,1,windows", [], False),   # each once, in the order picked
    ("1,4", False, True, "1", [4], False),              # 4 was not in the list: left out
    ("4", False, True, None, [4], False),               # nothing left: all of them
    ("4", True, True, "windows", [4], False),           # all of them, each in a window
    ("", True, True, "windows", [], False),
    ("1,3", True, False, "1,3", [], True),              # a client before ",windows"
    ("", False, True, None, [], False),
])
def test_screens_value(pick, windows, windows_ok, value, dropped, no_windows):
    told = srvmem.parse_screens("1: 1280x720 at 0,0; 2: 1280x720 at 1280,0; 3: 1x1 at 9,9")
    assert srvmem.screens_value(pick, windows, told, windows_ok) == (value, dropped, no_windows)


def test_never_told_sends_the_pick_as_it_is():
    """No memory: every number goes; the client checks it against the live list."""
    assert srvmem.screens_value("1,7", False, None, True) == ("1,7", [], False)


def test_a_saved_memory_round_trips(tmp_path):
    path = tmp_path / "cfg" / "servers.json"
    memory = srvmem.Memory(path)
    name = "实验室 lab"  # any name a user gives, kept in UTF-8
    assert memory.remember(name, LAB, srvmem.CAN, REAL_CAN.split("server can: ")[1], WHEN)
    assert memory.remember(name, LAB, srvmem.SCREENS, "1: 1280x720 at 0,0 (primary)", WHEN)
    assert "实验室" in path.read_text(encoding="utf-8")

    again = srvmem.Memory(path)
    abilities, when = again.abilities(name, LAB)
    assert [a.chroma for a in abilities] == [420, 444] and when == WHEN
    assert again.screens(name, {"host": "RDP.example.com ", "port": "3389"})[0][0].primary
    # the same list the same day: no new write; another day: the time moves on
    assert not again.remember(name, LAB, srvmem.CAN, REAL_CAN.split("server can: ")[1], WHEN)
    later = datetime(2026, 12, 4, 8, 0)
    assert again.remember(name, LAB, srvmem.CAN, REAL_CAN.split("server can: ")[1], later)
    assert srvmem.Memory(path).abilities(name, LAB)[1] == later


def test_another_server_under_the_name_has_no_memory(tmp_path):
    memory = srvmem.Memory(tmp_path / "servers.json")
    memory.remember("lab", LAB, srvmem.CAN, "AV1 4:2:0 8-bit: libaom (software)", WHEN)
    moved = {"host": "rdp.example.com", "port": "3390"}
    assert memory.abilities("lab", moved) is None
    memory.remember("lab", moved, srvmem.SCREENS, "none", WHEN)  # it spoke: a new memory
    assert memory.abilities("lab", moved) is None and memory.screens("lab", moved) == ([], WHEN)
    assert memory.abilities("lab", LAB) is None  # the old one is gone with it


@pytest.mark.parametrize("text", ["", "not json", "[1, 2]", '{"lab": "x"}',
                                  '{"lab": {"server": "rdp.example.com:3389", "abilities": 1}}'])
def test_a_broken_file_is_no_memory(tmp_path, text):
    path = tmp_path / "servers.json"
    path.write_text(text, encoding="utf-8")
    memory = srvmem.Memory(path)
    assert memory.abilities("lab", LAB) is None and memory.screens("lab", LAB) is None


# ---- the window ----------------------------------------------------------------------------

def named(widget, name):
    for child in widget.winfo_children():
        if child.winfo_name() == name:
            return child
        found = named(child, name)
        if found is not None:
            return found
    return None


def saved_memory(home, screens="1: 1280x720 at 0,0 (primary); 2: 1280x720 at 1280,0"):
    """A memory on disk as an earlier session left it: AV1 both colours, two screens."""
    from rdp_kit_client.names import config_dir
    path = config_dir() / "servers.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"lab": {
        "server": "rdp.example.com:3389",
        "abilities": "AV1 4:2:0 8-bit: libaom (software); AV1 4:4:4 8-bit: libaom (software)",
        "abilities_at": "2026-12-03T09:30:00", "screens": screens,
        "screens_at": "2026-12-03T09:30:00"}}), encoding="utf-8")
    return path


def open_lab(ui, **fields):
    ui._fill("lab", {"host": "rdp.example.com", **fields}, "")
    ui.root.update()


def test_the_codec_rows_show_what_the_server_could(make_ui, fake_client, home):
    saved_memory(home)
    ui = make_ui()
    open_lab(ui)
    assert named(ui.root, "codec-av1-server").cget("text") == "this server could, last time"
    assert named(ui.root, "codec-hevc-server").cget("text") == "this server couldn't, last time"
    assert named(ui.root, "codec-rfx-server").cget("text") == ""
    note = named(ui.root, "codec-memory").cget("text")
    assert "rdp.example.com:3389" in note and "2026-12-03" in note
    # a hint, never a block: the row the server couldn't stays choosable
    assert named(ui.root, "codec-hevc-on").instate(["!disabled"])
    # another server in the form: no marks
    ui.vars["port"].set("3390")
    ui.root.update()
    assert named(ui.root, "codec-av1-server") is None
    assert named(ui.root, "codec-memory").cget("text") == ""


def test_the_screens_show_and_tick_into_the_pick(make_ui, fake_client, home):
    saved_memory(home)
    ui = make_ui()
    open_lab(ui)
    one = named(ui.root, "screen-1")
    assert one.cget("text") == "1: 1280x720 at 0,0 (primary)"
    assert named(ui.root, "screen-2").cget("text") == "2: 1280x720 at 1280,0"
    named(ui.root, "screen-2").invoke()
    assert ui.vars["server_screens"].get() == "2"
    assert "/server-screens:2" in ui.preview.get("1.0", "end")
    named(ui.root, "screen-windows").invoke()
    assert "/server-screens:2,windows" in ui.preview.get("1.0", "end")


def test_no_memory_says_how_to_get_one(make_ui, fake_client, home):
    ui = make_ui()
    open_lab(ui)
    assert named(ui.root, "screen-1") is None
    assert "Connect once" in ui.screens_note.cget("text")
    assert "/server-screens" not in ui.preview.get("1.0", "end")  # nothing picked: as before


def test_connect_leaves_out_a_screen_the_server_did_not_have(make_ui, fake_client, home):
    """The saved pick 1,3 against a memory of screens 1 and 2: 3 is left out with a line in
    the log; 3 still shows, unticked-able, as not in its list."""
    saved_memory(home)
    ui = make_ui()
    open_lab(ui, server_screens="1,3", server_windows=True)
    assert named(ui.root, "screen-3").cget("text") == "3: not in its list last time"
    assert ui._launch("lab", {"host": "rdp.example.com", "server_screens": "1,3",
                              "server_windows": True}, "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    lines = json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()
    assert "/server-screens:1,windows" in lines
    assert "lab: the server had no screen 3 last time (2026-12-03); showing 1" in log_text(ui)


def test_a_client_before_windows_gets_one_window(make_ui, fake_client, home, monkeypatch):
    monkeypatch.setenv("FAKE_NO_SCREEN_WINDOWS", "1")
    saved_memory(home)
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com", "server_screens": "2",
                              "server_windows": True}, "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    lines = json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()
    assert "/server-screens:2" in lines
    assert "cannot show each screen in a window of its own (FreeRDP 20261202.21" in log_text(ui)


def test_a_client_before_server_screens_connects_with_all(make_ui, fake_client, home,
                                                         monkeypatch):
    monkeypatch.setenv("FAKE_NO_SERVER_SCREENS", "1")
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com", "server_screens": "2"},
                      "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    lines = json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()
    assert not any(a.startswith("/server-screens") for a in lines)
    assert "cannot pick the server's screens" in log_text(ui)


def test_a_session_remembers_what_its_server_said(make_ui, fake_client, home, monkeypatch):
    """The client's real lines, said in a session: kept for the connection, shown at once
    when it is the one in the form; deleting the connection forgets them."""
    monkeypatch.setenv("FAKE_SAY", "\n".join([REAL_CAN, REAL_SCREENS]))
    ui = make_ui()
    open_lab(ui)
    ui.saved["lab"] = ui._form()
    ui._write_saved()
    assert ui._launch("lab", {"host": "rdp.example.com"}, "s3cret!") is True
    pump(ui, lambda: named(ui.root, "screen-3") is not None)
    assert named(ui.root, "codec-av1-server").cget("text") == "this server could, last time"
    stored = json.loads(ui.memory.path.read_text(encoding="utf-8"))
    assert stored["lab"]["server"] == "rdp.example.com:3389"
    assert stored["lab"]["screens"].startswith("1: 1280x720 at 0,0 (primary, shared)")
    assert "lab: remembered what rdp.example.com:3389 said of its screens" in log_text(ui)
    pump(ui, lambda: not ui.sessions)

    ui.saved_list.selection_clear(0, "end")
    ui.saved_list.selection_set(list(ui.saved_list.get(0, "end")).index("lab"))
    monkeypatch.setattr("tkinter.messagebox.askyesno", lambda *a, **k: True)
    ui._delete()
    assert "lab" not in json.loads(ui.memory.path.read_text(encoding="utf-8"))


# ---- the screen picked in the session (/sdl-screen) ------------------------------------------

PICKED = ("[20:07:11:120] [4711:0000126a] [INFO][com.freerdp.client.SDL] - [pickScreen]: "
          "screen view: picked {}")


@pytest.mark.parametrize("line, pick", [
    (PICKED.format(2), "2"), (PICKED.format("all"), "all"), ("screen view: picked 16", "16"),
    (PICKED.format("0"), None), (PICKED.format("2 3"), None),
    # several displays in full screen: that display's only, not kept
    ("screen view: display 3 picked 2", None),
    ("[INFO][com.freerdp.client.SDL] - [pickScreen]: screen view: shows 2 (1280x800 at 1280,0)",
     None),
    (REAL_SCREENS, None),
])
def test_the_picked_screen_is_read(line, pick):
    assert srvmem.read_view(line) == pick


def test_the_pick_is_kept_per_connection_and_server(tmp_path):
    memory = srvmem.Memory(tmp_path / "servers.json")
    assert memory.view("lab", LAB) == "all"
    assert memory.remember_view("lab", LAB, "all") is False  # nothing new, no file
    assert memory.remember_view("lab", LAB, "2") is True
    assert memory.remember_view("lab", LAB, "2") is False
    again = srvmem.Memory(memory.path)
    assert again.view("lab", LAB) == "2" and again.view("other", LAB) == "all"
    assert again.view("lab", {**LAB, "port": "3399"}) == "all"  # another server
    memory.rename("lab", "work")
    assert memory.view("work", LAB) == "2" and memory.view("lab", LAB) == "all"
    assert memory.remember_view("work", LAB, "all") is True
    assert memory.view("work", LAB) == "all"


def test_a_broken_pick_is_all(tmp_path):
    memory = srvmem.Memory(tmp_path / "servers.json")
    for bad in (2, None, "", "0", "2 /f", "123"):
        memory.data["lab"] = {"server": srvmem.server_of(LAB), "view": bad}
        assert memory.view("lab", LAB) == "all"


def sent(fake_client):
    lines = json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()
    return [a for a in lines if a.startswith("/sdl-screen")]


def test_a_session_starts_with_the_screen_picked_last(make_ui, fake_client, home, monkeypatch):
    monkeypatch.setenv("FAKE_SAY", PICKED.format(2))
    ui = make_ui()
    open_lab(ui)
    v = {"host": "rdp.example.com"}
    assert ui._launch("lab", v, "s3cret!") is True
    pump(ui, lambda: ui.memory.view("lab", v) == "2" and not ui.sessions)
    assert sent(fake_client) == ["/sdl-screen:all"]  # the first time: all of them
    assert "/sdl-screen:2" in ui.preview.get("1.0", "end")
    fake_client.unlink()
    assert ui._launch("lab", v, "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    assert sent(fake_client) == ["/sdl-screen:2"]


def test_a_server_side_pick_keeps_its_own_menu(make_ui, fake_client, home):
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com", "server_screens": "2"},
                      "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    assert sent(fake_client) == []


def test_a_client_before_the_view_gets_no_such_argument(make_ui, fake_client, home, monkeypatch):
    monkeypatch.setenv("FAKE_NO_VIEW_SCREEN", "1")
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com"}, "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    assert sent(fake_client) == []


# ---- the codec kept from a session (/sdl-codec-keep) ------------------------------------------

KEEPS = "[20:07:11:120] [4711:0000126a] [INFO][com.freerdp.client.SDL] - [panelKeep]: codec keep {}"


@pytest.mark.parametrize("line, keep", [
    (KEEPS.format("1: HEVC 444 10"), srvmem.Keep(1, "hevc", 444, 10)),
    (KEEPS.format("2: H.264 - -"), srvmem.Keep(2, "h264", None, None)),
    (KEEPS.format("12: Automatic 0 0"), srvmem.Keep(12, "", 0, 0)),
    ("codec keep 3: - 420 -", srvmem.Keep(3, None, 420, None)),
    (KEEPS.format("1: VP9 444 10"), None), (KEEPS.format("1: HEVC 422 10"), None),
    ("panel: codec keep 1: HEVC 444 10", None), (PICKED.format(2), None),
])
def test_what_is_kept_is_read(line, keep):
    assert srvmem.read_keep(line) == keep


def keep_file(fake_client) -> Path | None:
    lines = json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()
    named = [a.partition(":")[2] for a in lines if a.startswith("/sdl-codec-keep:")]
    return Path(named[0]) if named else None


def save_lab(ui):
    open_lab(ui)
    assert ui._save()


def saved_codecs(ui) -> tuple[str, str]:
    v = json.loads(ui.store.read_text(encoding="utf-8"))["lab"]
    return v["gfx"], v["gfx_order"]


def test_the_codec_of_a_session_is_kept_and_answered(make_ui, fake_client, home, monkeypatch):
    monkeypatch.setenv("FAKE_SAY", KEEPS.format("1: AV1 - 10"))
    monkeypatch.setenv("FAKE_STAY", "3")
    ui = make_ui()
    save_lab(ui)
    ui.vars["user"].set("not saved yet")
    assert ui._launch("lab", ui.saved["lab"], "s3cret!") is True
    pump(ui, fake_client.exists)
    file = keep_file(fake_client)
    assert file and file.parent.is_dir()
    if os.name == "posix":  # nobody else on this computer reads or writes it
        assert file.parent.stat().st_mode & 0o077 == 0
    pump(ui, file.exists)
    assert file.read_text(encoding="utf-8") == "1 kept\n"
    kept = "AV1:i444:10,HEVC:i420,AV2:i444,AVC444,AVC420,RFX,progressive"
    assert saved_codecs(ui)[0] == kept
    assert ui.vars["gfx"].get() == kept  # the form shows the same connection: it follows
    assert ui.vars["user"].get() == "not saved yet" and ui.saved["lab"]["user"] != "not saved yet"
    pump(ui, lambda: not ui.sessions)
    assert not file.parent.exists()  # gone with the session (the client ended with an error)


def test_a_list_being_changed_in_the_form_stays(make_ui, fake_client, home, monkeypatch):
    monkeypatch.setenv("FAKE_SAY", KEEPS.format("1: AV1 - -"))
    monkeypatch.setenv("FAKE_STAY", "1")
    ui = make_ui()
    save_lab(ui)
    ui.vars["gfx"].set("AVC420")
    assert ui._launch("lab", ui.saved["lab"], "s3cret!") is True
    pump(ui, lambda: ui.sessions)
    pump(ui, lambda: not ui.sessions)
    assert saved_codecs(ui)[0].startswith("AV1:i444,HEVC") and ui.vars["gfx"].get() == "AVC420"


def test_a_codec_that_cannot_be_saved_is_answered_as_not_kept(make_ui, fake_client, home,
                                                             monkeypatch):
    monkeypatch.setenv("FAKE_SAY", KEEPS.format("1: AV1 - -"))
    monkeypatch.setenv("FAKE_STAY", "3")
    ui = make_ui()
    save_lab(ui)
    before = dict(ui.saved["lab"])

    def full(*_a, **_k):
        raise OSError("No space left on device")
    monkeypatch.setattr(ui, "_write_saved", full)
    assert ui._launch("lab", ui.saved["lab"], "s3cret!") is True
    pump(ui, fake_client.exists)
    file = keep_file(fake_client)
    pump(ui, file.exists)
    assert file.read_text(encoding="utf-8") == "1 failed\n"
    assert ui.saved["lab"] == before
    assert "not kept: No space left on device" in log_text(ui)
    pump(ui, lambda: not ui.sessions)


def test_a_full_disk_leaves_the_saved_list_as_it_was(make_ui, fake_client, home, monkeypatch):
    monkeypatch.setenv("FAKE_SAY", KEEPS.format("1: AV1 - -"))
    monkeypatch.setenv("FAKE_STAY", "3")
    ui = make_ui()
    save_lab(ui)
    before = ui.store.read_bytes()
    files = sorted(p.name for p in ui.store.parent.iterdir())

    def full(_file):
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
    monkeypatch.setattr(os, "fsync", full)
    assert ui._launch("lab", ui.saved["lab"], "s3cret!") is True
    pump(ui, fake_client.exists)
    file = keep_file(fake_client)
    pump(ui, file.exists)
    assert file.read_text(encoding="utf-8") == "1 failed\n"
    assert ui.store.read_bytes() == before
    assert sorted(p.name for p in ui.store.parent.iterdir()) == files  # nothing left behind
    pump(ui, lambda: not ui.sessions)


@pytest.mark.skipif(os.name != "posix", reason="access rights and links as Linux and a Mac have them")
def test_the_saved_list_keeps_its_rights_and_its_link(make_ui, home, tmp_path):
    ui = make_ui()
    save_lab(ui)
    assert ui.store.stat().st_mode & 0o777 == 0o600  # a new list: the user's only
    ui.store.chmod(0o640)
    real = tmp_path / "elsewhere.json"
    ui.store.rename(real)
    ui.store.symlink_to(real)
    ui.saved["lab"]["user"] = "changed"
    ui._write_saved()
    assert ui.store.is_symlink() and real.stat().st_mode & 0o777 == 0o640
    assert json.loads(real.read_text(encoding="utf-8"))["lab"]["user"] == "changed"
    if os.geteuid() == 0:  # a read-only file does not stop root (the container of the Linux tests)
        return
    real.chmod(0o400)  # read-only by the user's hand: refused, as before
    with pytest.raises(PermissionError):
        ui._write_saved()


def test_no_keep_button_without_a_saved_connection(make_ui, fake_client, home, monkeypatch):
    ui = make_ui()
    assert ui._launch("other", {"host": "rdp.example.com"}, "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    assert keep_file(fake_client) is None
    save_lab(ui)
    fake_client.unlink()  # its name, but another server typed into the form
    assert ui._launch("lab", {**ui.saved["lab"], "host": "other.example.com"}, "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    assert keep_file(fake_client) is None


def test_a_client_before_the_keep_button_gets_no_such_argument(make_ui, fake_client, home,
                                                              monkeypatch):
    monkeypatch.setenv("FAKE_NO_CODEC_KEEP", "1")
    ui = make_ui()
    save_lab(ui)
    assert ui._launch("lab", ui.saved["lab"], "s3cret!") is True
    pump(ui, lambda: fake_client.exists() and not ui.sessions)
    assert keep_file(fake_client) is None


def test_a_client_before_av1s_bit_depth_is_refused_with_words(make_ui, fake_client, home,
                                                             monkeypatch):
    monkeypatch.setenv("FAKE_NO_AV_DEPTH", "1")
    said = []
    monkeypatch.setattr("tkinter.messagebox.showerror", lambda _t, text, **_k: said.append(text))
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com", "gfx": "AV1:i444:10"}, "x") is False
    assert "too old for a bit depth of AV1 or AV2" in said[0] and not fake_client.exists()
