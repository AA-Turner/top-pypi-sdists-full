"""Screens on the server: the choice per connection, what the client gets, what the server did."""

import json
from datetime import datetime

import pytest
from helpers import log_text, pump

from rdp_kit_client import app, i18n, server_screens
from rdp_kit_client import server_memory as srvmem
from rdp_kit_client.app import build_args

# the client's line; its words are FreeRDP's (client/SDL/common/test/TestSDLScreensAnswer.cpp has
# the same list): change both or neither
SAYS = ("[20:07:11:120] [4711:0000126a] [INFO][com.freerdp.client.SDL] - [tellScreensAnswer]: "
        "screens on the server: {}")
WORDS = ["made", "kept", "other-device", "real-screens", "view-only", "too-old",
         "unknown-server", "unknown-answer"]
TICKS = SAYS.replace("screens on the server", "screens to show")  # refused, missing, shown
LISTS = ("[20:07:11:130] [4711:0000126b] [INFO][com.freerdp.channels.astats.client] - "
         "[astats_on_data_received]: server screens: {}")
ONE, TWO = "1: 1024x768 at 0,0 (primary, shared)", "2: 1024x768 at 1024,0 (shared)"


def asked(args):
    return [a for a in args if a.startswith("/screens-on-server")]


def test_auto_is_the_default_and_asks_for_nothing():
    assert app.FIELDS["screens_on_server"] == server_screens.AUTO == "auto"
    assert server_screens.MODES == ("auto", "make", "keep")
    assert asked(build_args({"host": "h"}, "")) == []
    assert asked(build_args({"host": "h", "screens_on_server": "auto"}, "")) == []


@pytest.mark.parametrize("mode", ["make", "keep"])
def test_a_forced_choice_is_sent_as_it_is(mode):
    assert asked(build_args({"host": "h", "screens_on_server": mode}, "")) == \
        [f"/screens-on-server:{mode}"]


@pytest.mark.parametrize("saved, mode", [
    ({"host": "h"}, "auto"),  # saved before the choice
    ({"screens_on_server": "make"}, "make"), ({"screens_on_server": "keep"}, "keep"),
    ({"screens_on_server": "tidy"}, "auto"), ({"screens_on_server": None}, "auto"),
])
def test_what_a_saved_connection_means(saved, mode):
    assert server_screens.of_saved(saved) == mode


@pytest.mark.parametrize("word", WORDS)
def test_the_clients_line_is_read(word):
    assert server_screens.read_line(SAYS.format(word)) == word
    assert server_screens.read_line(f"screens on the server: {word}") == word


def test_every_word_of_the_client_is_known():
    assert sorted(server_screens.SAID) == sorted(WORDS)


@pytest.mark.parametrize("line", [
    # the statistics channel's own line and the list of screens: not the verdict
    "[INFO][com.freerdp.channels.astats.client] - [astats_on_data_received]: screens on the server "
    "(wish 2): not changed, another device is using them, 2 before, 2 now",
    "[INFO][com.freerdp.channels.astats.client] - [x]: server screens: 1: 1280x720 at 0,0 (primary)",
    "before: look: screens on the server: made", "screens on the server: two words",
])
def test_other_lines_are_not_the_verdict(line):
    assert server_screens.read_line(line) is None


def test_a_quiet_log_level_keeps_the_line():
    args = build_args({"host": "h", "screens_on_server": "make", "log_level": "ERROR"}, "")
    assert "com.freerdp.client.SDL:INFO" in args[-1]


def sent(fake_client):
    return json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()


def test_the_choice_is_saved_per_connection(make_ui, fake_client):
    ui = make_ui()
    box = ui.screens_mode_box
    assert list(box.cget("values")) == ["Auto", "Make new screens", "Keep the server's"]
    assert box.get() == "Auto" and ui.screens_mode_line.cget("text") == ""
    ui.name.set("lab")
    ui.vars["host"].set("rdp.example.com")
    box.set("Make new screens")
    ui.root.update()
    assert ui.screens_mode_line.cget("text") == server_screens.MAKE_HELP
    assert str(ui.screens_mode_line.cget("foreground")) == "gray"
    assert "/screens-on-server:make" in ui.preview.get("1.0", "end")
    assert "screens_on_server" in ui._changed() and ui._save()
    ui.name.set("other")
    box.set("Keep the server's")
    assert ui.screens_mode_line.cget("text") == ""
    assert ui._save()
    stored = json.loads(ui.store.read_text(encoding="utf-8"))
    assert [stored[n]["screens_on_server"] for n in ("lab", "other")] == ["make", "keep"]
    again = make_ui()
    again.saved_list.selection_set(again.visible.index("lab"))
    again._on_select()
    assert again.screens_mode_box.get() == "Make new screens"
    assert again._launch("lab", again._form(), "s3cret!") is True
    pump(again, fake_client.exists)
    assert asked(sent(fake_client)) == ["/screens-on-server:make"]


def test_an_old_connection_opens_as_auto_unchanged(make_ui, fake_client):
    store = app.config_dir() / "profiles.json"
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps({"lab": {"host": "rdp.example.com", "transport": "auto"}}),
                     encoding="utf-8")
    ui = make_ui()
    ui.saved_list.selection_set(ui.visible.index("lab"))
    ui._on_select()
    assert ui.screens_mode_box.get() == "Auto" and not ui._changed()
    assert ui._launch("lab", ui.saved["lab"], "s3cret!") is True
    pump(ui, fake_client.exists)
    assert asked(sent(fake_client)) == []


@pytest.mark.parametrize("mode", ["make", "keep"])
def test_a_client_too_old_is_said_and_refused(make_ui, fake_client, monkeypatch, mode):
    """Red under the list, and Connect refuses with the same words: never sent without it."""
    monkeypatch.setenv("FAKE_NO_SCREENS_MODE", "1")
    errors = []
    monkeypatch.setattr(app.messagebox, "showerror", lambda title, text: errors.append(text))
    ui = make_ui()
    ui.vars["host"].set("rdp.example.com")
    ui.vars["screens_on_server"].set(mode)
    assert ui._launch("lab", ui._form(), "s3cret!") is False
    words = "This client is too old for this choice of screens on the server"
    assert len(errors) == 1 and errors[0].startswith("lab: it did not connect: " + words)
    assert ui.screens_mode_line.cget("text").startswith(words)  # its help is known now
    assert str(ui.screens_mode_line.cget("foreground")) == "red"
    assert not fake_client.exists()
    ui.vars["screens_on_server"].set("auto")  # asks for nothing: it connects
    assert ui.screens_mode_line.cget("text") == ""
    assert ui._launch("lab", ui._form(), "s3cret!") is True
    pump(ui, fake_client.exists)
    assert asked(sent(fake_client)) == []


@pytest.mark.parametrize("word", WORDS)
def test_the_window_says_what_the_server_did(make_ui, fake_client, monkeypatch, word):
    """Words 2 to 6 over the log while the session runs, nothing when it did as asked."""
    monkeypatch.setenv("FAKE_SAY", SAYS.format(word))
    monkeypatch.setenv("FAKE_STAY", "2")
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com", "screens_on_server": "make"},
                      "s3cret!") is True
    session = ui.sessions[0]
    pump(ui, lambda: f"screens on the server: {word}" in log_text(ui))
    ui.root.update()
    said = server_screens.SAID[word]
    assert ui.screens_did_note.cget("text") == (f"{session.label}: {said}" if said else "")
    pump(ui, lambda: not ui.sessions)
    assert ui.screens_did_note.cget("text") == ""


def test_a_reconnect_that_got_its_screens_clears_the_note(make_ui, fake_client, monkeypatch):
    monkeypatch.setenv("FAKE_SAY", SAYS.format("other-device") + "\n" + SAYS.format("made"))
    monkeypatch.setenv("FAKE_STAY", "2")
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com"}, "s3cret!") is True
    pump(ui, lambda: "screens on the server: made" in log_text(ui))
    ui.root.update()
    assert ui.sessions and ui.screens_did_note.cget("text") == ""


def session_of(v: dict | None = None) -> app.Session:
    return app.Session("lab", v or {}, {}, [], "", [], None)


@pytest.mark.parametrize("language", ["en", "zh", "ja", "fr"])
def test_the_window_is_no_higher_with_the_words(make_ui, monkeypatch, language):
    """Both sentences, each language: the window asks for no more height than without, so it
    still fits the screen (test_tab_scroll.py); they are whole, over the log, and the Running list
    stays as it was. Without words the note takes no line."""
    monkeypatch.setenv("RDP_KIT_CLIENT_LANG", language)
    ui = make_ui()
    root = ui.winfo_toplevel()
    assert i18n.language == language
    root.update()
    note, running = ui.screens_did_note, ui.running_list

    def sizes():
        return root.winfo_reqheight(), running.winfo_rooty(), running.winfo_height()

    before = sizes()
    assert not note.winfo_manager()
    session = session_of()
    ui._show_ticks(session, "refused")
    for word in [w for w in WORDS if server_screens.SAID[w]]:
        ui._show_screens_did(session, word)
        root.update()
        root.update()  # the note's width follows the pane's
        assert note.cget("text").count("\n") == 1
        assert sizes() == before, word
        assert note.winfo_height() >= note.winfo_reqheight() > 1, f"{word}: cut off below"
        assert note.winfo_width() >= note.winfo_reqwidth(), f"{word}: cut off at the side"
        assert note.winfo_rooty() + note.winfo_height() <= ui.log.winfo_rooty()
        assert ui.log.winfo_height() > 1
    tabs, saved = ui.tabs.winfo_height(), ui.saved_list["height"]
    # on a low screen (768 lines, GitHub's Windows) the tab pages are at their least already:
    # they have nothing to give, and the log's room is enough
    gives = ui._page_height() > app.PAGE_MIN
    root.geometry("760x640")  # main()'s smallest size: the log gives its room, the tabs the rest
    root.update()
    for word in [w for w in WORDS if server_screens.SAID[w]]:
        ui._show_screens_did(session, word)
        root.update()
        assert note.winfo_height() >= note.winfo_reqheight() > 1, f"{word}: cut off, small window"
        assert note.winfo_rooty() + note.winfo_height() <= root.winfo_rooty() + 640
        assert app.PAGE_MIN <= ui.tabs.winfo_height() <= tabs
        assert (ui.tabs.winfo_height() < tabs) == gives
    ui._screens_note(None)
    root.update()
    # the tabs and the saved connections have their room back, the window still small
    assert (ui.tabs.winfo_height(), ui.saved_list["height"]) == (tabs, saved)
    ui._screens_note(session)
    root.update()
    assert (ui.tabs.winfo_height() < tabs) == gives
    root.geometry("")  # its own size again: room for all
    root.update()
    assert (ui.tabs.winfo_height(), ui.saved_list["height"]) == (tabs, saved)
    assert sizes() == before
    ui._show_screens_did(session, "made")
    ui._show_ticks(session, "shown")
    root.update()
    root.update()
    assert not note.winfo_manager() and note.cget("text") == "" and sizes() == before


def test_the_ticks_words():
    assert server_screens.TICKS_WORDS == ("refused", "missing", "shown")
    for word in server_screens.TICKS_WORDS:
        assert server_screens.read_ticks(TICKS.format(word)) == word
        assert server_screens.read_line(TICKS.format(word)) is None
    assert server_screens.read_ticks(SAYS.format("made")) is None
    assert server_screens.read_ticks("/server-screens: nothing to show, the server's screens "
                                     "stay") is None


@pytest.mark.parametrize("word", ["refused", "missing"])
def test_ticks_the_server_cannot_honour_are_said(make_ui, fake_client, monkeypatch, word):
    """One sentence for both, while the session runs."""
    monkeypatch.setenv("FAKE_SAY", TICKS.format(word))
    monkeypatch.setenv("FAKE_STAY", "2")
    ui = make_ui()
    assert ui._launch("lab", {"host": "rdp.example.com", "server_screens": "1"}, "s3cret!") is True
    label = ui.sessions[0].label
    pump(ui, lambda: ui.screens_did_note.cget("text"))
    assert ui.screens_did_note.cget("text") == f"{label}: {server_screens.TICKS_UNUSED}"
    pump(ui, lambda: not ui.sessions)
    assert ui.screens_did_note.cget("text") == "" and not ui.screens_did_note.winfo_manager()


def test_the_ticks_come_below_the_other_device(make_ui):
    """Whichever the client says first; each goes by its own word, an unknown word by none."""
    ui = make_ui()
    session = session_of()
    ticks = f"{session.label}: {server_screens.TICKS_UNUSED}"
    other = f"{session.label}: {server_screens.SAID['other-device']}"
    text = lambda: ui.screens_did_note.cget("text")  # noqa: E731
    ui._show_ticks(session, "refused")
    assert text() == ticks
    ui._show_screens_did(session, "other-device")
    assert text() == f"{other}\n{ticks}"
    ui._show_ticks(session, "a-newer-word")
    assert text() == f"{other}\n{ticks}"
    ui._show_ticks(session, "shown")
    assert text() == other
    ui._show_screens_did(session, "made")
    assert text() == ""


def told_one_screen(home, monkeypatch, told: str):
    """The server had screen 1 only last time; now it tells these."""
    memory = srvmem.Memory(home / "servers.json")
    memory.remember("lab", {"host": "rdp.example.com"}, srvmem.SCREENS, ONE, datetime.now())
    monkeypatch.setenv("FAKE_SAY", told)
    monkeypatch.setenv("FAKE_STAY", "2")


def test_ticks_left_out_at_connect_are_said_once(make_ui, fake_client, home, monkeypatch):
    """The client never hears of them, so the window says it, when the server tells again that it
    has none of them."""
    told_one_screen(home, monkeypatch, LISTS.format(ONE))
    ui = make_ui()
    ui.memory = srvmem.Memory(home / "servers.json")
    v = {"host": "rdp.example.com", "server_screens": "2"}
    assert ui._launch("lab", v, "s3cret!") is True
    session = ui.sessions[0]
    assert ui.screens_did_note.cget("text") == ""  # not before the server told its screens
    pump(ui, lambda: ui.screens_did_note.cget("text"))
    assert ui.screens_did_note.cget("text") == f"{session.label}: {server_screens.TICKS_UNUSED}"
    said = []
    monkeypatch.setattr(ui, "_screens_note", said.append)
    ui._left_out_ticks(session, ONE)
    assert said == []
    lines = json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()
    assert "/v:rdp.example.com" in lines
    assert not [a for a in lines if a.startswith("/server-screens")]


@pytest.mark.parametrize("ticks,told", [("2", f"{ONE}; {TWO}"), ("", ONE), ("1,2", ONE)])
def test_nothing_is_said_of_the_ticks(make_ui, fake_client, home, monkeypatch, ticks, told):
    """The ticked screen is there again; no ticks; one of the ticked screens is there."""
    told_one_screen(home, monkeypatch, LISTS.format(told))
    ui = make_ui()
    ui.memory = srvmem.Memory(home / "servers.json")
    assert ui._launch("lab", {"host": "rdp.example.com", "server_screens": ticks},
                      "s3cret!") is True
    pump(ui, lambda: "server screens: " in log_text(ui))
    ui.root.update()
    assert ui.sessions and ui.screens_did_note.cget("text") == ""


def test_the_words_in_chinese(make_ui, fake_client, monkeypatch):
    monkeypatch.setenv("RDP_KIT_CLIENT_LANG", "zh")
    monkeypatch.setenv("FAKE_SAY", SAYS.format("unknown-server"))
    monkeypatch.setenv("FAKE_STAY", "2")
    ui = make_ui()
    assert i18n.language == "zh"
    assert ui._launch("lab", {"host": "rdp.example.com", "screens_on_server": "keep"},
                      "s3cret!") is True
    pump(ui, lambda: ui.screens_did_note.cget("text"))
    assert ui.screens_did_note.cget("text").endswith("此服务器不支持此选项，屏幕由它自己决定。")
