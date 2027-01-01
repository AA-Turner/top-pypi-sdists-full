"""The session hub in the window. The helper is a stand-in that speaks the real one's lines
(freerdp-session-hub.c, --window) and notes what it was asked and what it was told."""

import json
import os
import stat
import subprocess
import sys
import time

import pytest
from helpers import answered, button, log_text, pump, settle, widgets

if sys.platform == "win32":
    pytest.skip("the stand-in is started by its first line", allow_module_level=True)

from rdp_kit_client import app, credentials, hub, hub_ui, server_memory, transport

KEY, CODE = "ab" * 32, "0f" * 48
OFFICE, LAPTOP = "482913007", "392359702"
HELPER = """
import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
def note(what):
    with open(os.path.join(here, "calls"), "a", encoding="utf-8") as f:
        f.write(json.dumps(what) + "\\n")
args = sys.argv[1:]
held = int(args[args.index("--while") + 1])
note(args[2:])
how = json.load(open(os.path.join(here, "how.json"), encoding="utf-8"))
assert args[2:4] == ["--window", "--ours"], args
what, rest = args[5], args[9:]
def say(text): print(text, flush=True)
def until_let_go():
    while os.read(held, 1): pass
if what in how.get("hang", []):
    until_let_go(); note([what, "let go"]); sys.exit(1)
if what in how.get("why", {}):
    print("a sentence for people", file=sys.stderr)
    say("! why " + how["why"][what]); sys.exit(1)
if what == "join":
    say("! joined 111222333 laptop " + "cd" * 32)
elif what == "list":
    for line in how["computers"]: say("! computer " + line)
elif what == "find":
    for line in how["computers"]:
        if line.startswith(rest[0]):
            say("! computer " + line)
            if line.endswith(" on"): sys.exit(0)
            say("! why off"); sys.exit(1)
elif what == "app":
    if how.get("asks"):
        say("10:00:00.000Z the user is asked")
        say(f"! key {rest[0]} office {how['key']} {how.get('before', '-')}")
        told = sys.stdin.buffer.read().decode("ascii")
        note(["told", told])
        if told != f"yes {how['key']}\\n":
            say("! why no"); sys.exit(1)
        if how.get("hub_gone"):
            until_let_go(); note([what, "let go"]); sys.exit(1)
    say("! ready direct")
    until_let_go()
    note(["ended"])
"""


@pytest.fixture
def helper(home, monkeypatch):
    here = home / "helper"
    here.mkdir()
    program = here / hub.NAME
    program.write_text(f"#!{sys.executable}\n" + HELPER, encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setattr(hub, "CLIENT", here)

    class Helper:
        def how(self, **more):
            now = {"computers": [f"{OFFICE} office on", f"{LAPTOP} old-laptop off"], "key": KEY, **more}
            (here / "how.json").write_text(json.dumps(now), encoding="utf-8")

        def calls(self):
            try:
                text = (here / "calls").read_text(encoding="utf-8")
            except OSError:
                return []
            return [json.loads(line) for line in text.splitlines()]

        def asked(self, what):
            return [c[3:] for c in self.calls() if len(c) > 3 and c[3] == what]

        def told(self):
            return [c[1] for c in self.calls() if c[0] == "told"]

        def join(self):
            hub.folder().mkdir(parents=True)
            (hub.folder() / "hub.json").write_text('{"hub": "hub.example", "port": 3395}', encoding="utf-8")

    it = Helper()
    it.how()
    return it


@pytest.fixture
def boxes(monkeypatch):
    """What the message boxes said, instead of waiting for somebody."""
    said = []
    for kind in ("showerror", "showinfo", "showwarning"):
        monkeypatch.setattr(app.messagebox, kind, lambda title, text, **_: said.append(text))
    return said


@pytest.fixture
def ui(make_ui, fake_client, helper, boxes):
    helper.join()
    ui = make_ui()
    pump(ui, lambda: ui.hub_list)
    return ui


def choose(ui, number=OFFICE, user="alice", **more):
    """The form for a computer of the hub, as a double-click fills it in."""
    ui.hub_tree.selection_set([number])
    ui._hub_open()
    ui.vars["user"].set(user)
    for key, value in more.items():
        ui.vars[key].set(value)


def connected(record):
    """The client's own arguments, from its standard input."""
    return json.loads(record.read_text(encoding="utf-8"))["stdin"].splitlines()


# ---- the certificate rule and the address ------------------------------------------------------


@pytest.mark.parametrize("extra", [
    "/cert:tofu", "/cert:ignore", "+cert:tofu", "-cert:x", "--cert=ignore", "--cert ignore", "/cert-ignore",
    "+cert-tofu", "/CERT:tofu", "--enable-cert-ignore", "/cert-name:x", "/v:192.0.2.9", "--v 192.0.2.9",
    "/port:1", "/server-name:x", "/gateway:g:gw.example", "/g:gw.example", "/proxy:http://192.0.2.9:1",
    "/title:x", "/t:x", "/args-from:env:X", "192.0.2.9", "other.rdp", "/p:x.rdp", '"/cert:tofu"', "'/v':192.0.2.9",
    "/tune:FreeRDP_IgnoreCertificate:true", "/from-stdin", "/vmconnect:x", "/pcid:1", "/%u:tofu"])
def test_nothing_of_the_user_reaches_the_way(extra):
    v = {**app.FIELDS, "hub_id": OFFICE, "user": "cert" if "%u" in extra else "me", "extra": extra + " /bpp:16",
         "cert": "ignore", "host": "192.0.2.1", "port": "9", "gateway": "gw.example", "proxy": "http://192.0.2.2:1"}
    values = {"h": "127.0.0.1", "p": "1", "u": v["user"], "L": "2", "%": "%"}
    args = app.build_args(v, "", values, hub_name="office")
    port = hub.local_port(OFFICE)
    assert args[:4] == ["/v:127.0.0.1", f"/port:{port}", "/server-name:482-913-007", "/title:office (482 913 007)"]
    rest = [a.lower().lstrip("/+-") for a in args[4:]]
    assert not [a for a in rest if a.startswith(("cert", "enable-cert", "v:", "port", "server-name", "gateway", "g:",
                                                 "t:", "title", "args-from", "tune", "from-stdin", "pcid", "vm"))]
    assert [a for a in args if "proxy" in a.lower()] == ["/proxy:ignore"]
    assert not any("192.0.2." in a or a.endswith(".rdp") for a in args), args
    assert "/bpp:16" in args  # the others count as for an address
    left = app.hub_left(v, values)
    assert left[:2] == ["/gateway", "/proxy"] and (len(left) > 2 or extra.startswith(("/gateway", "/proxy")))


def test_what_is_left_out_is_named_without_its_value():
    v = {**app.FIELDS, "hub_id": OFFICE, "extra": "/proxy:http://me:secret@192.0.2.2:1 /cert:ignore /bpp:16"}
    assert app.hub_left(v) == ["/proxy", "/cert"]
    assert app.hub_left({**v, "hub_id": ""}) == []
    for extra in ("--proxy http://me:secret@192.0.2.2:1", "--p secret", "/bpp:16 secret", "--v=x secret secret"):
        assert "secret" not in "".join(app.hub_left({**v, "extra": extra})) and app.hub_left({**v, "extra": extra})


def test_by_an_address_nothing_has_changed():
    args = app.build_args({"host": "192.0.2.1", "port": "9", "extra": "/cert:ignore"}, "")
    assert args[:3] == ["/v:192.0.2.1", "/port:9", "/cert:tofu"] and args[-1] == "/cert:ignore"


@pytest.mark.parametrize("bad", [hub.NONE_CHOSEN, "48291300", "office", "482913007 /cert:tofu"])
def test_a_way_without_an_id_is_no_way(bad):
    with pytest.raises(ValueError):
        app.build_args({"host": "192.0.2.1", "hub_id": bad}, "")


def test_the_password_and_the_memory_belong_to_the_id():
    by_hub = {"host": "192.0.2.1", "user": "me", "hub_id": OFFICE}
    assert credentials.key(by_hub)[0].endswith(f"/me@hub/{OFFICE}")
    assert credentials.key({"user": "me", "hub_id": OFFICE}) == credentials.key(by_hub)
    assert credentials.key({"host": "192.0.2.1", "user": "me"})[0].endswith("/me@192.0.2.1:3389")
    assert server_memory.server_of(by_hub) == f"hub/{OFFICE}"
    assert transport.through({**by_hub, "proxy": "http://x", "pre": "ssh -N x"}) is None


# ---- lines and the invite ----------------------------------------------------------------------


def test_only_whole_lines_of_the_helper_count():
    assert hub.read_mark(f"! key {OFFICE} office {KEY} -\n") == ("key", OFFICE, "office", KEY, "")
    assert hub.read_mark(f"! computer {OFFICE} - on") == ("computer", OFFICE, "", "on")
    for line in (f"10:00 ! key {OFFICE} office {KEY} -", f" ! key {OFFICE} office {KEY} -", f"! key {OFFICE} office {KEY}",
                 f"! key {OFFICE} of fice {KEY} -", f"! key {OFFICE} -x {KEY} -", f"! key {OFFICE} office {KEY[:-1]} -",
                 f"! key {OFFICE} office {KEY} - more", "! ready", "! ready now", f"! computer {OFFICE} büro on",
                 "the hub says: ! ready direct"):
        assert hub.read_mark(line) is None, line


def test_read_invite():
    assert hub.read_invite(f"uvx rdp-kit-client hub join hub.example {CODE}\n") == ("hub.example", CODE)
    assert hub.read_invite(f"  hub join 192.0.2.1:4000   {CODE}") == ("192.0.2.1:4000", CODE)
    assert hub.read_invite(f"hub.example {CODE}") == ("hub.example", CODE)
    assert hub.read_invite(f"uvx rdp-kit-client hub join <hub> {CODE}") == ("", CODE)
    assert hub.read_invite(CODE) == ("", CODE)
    for text in ("", "hello", f"hub.example {CODE[:-1]}", f"{CODE} hub.example", f"hub join a b {CODE}",
                 f"hub join hub.example:99999 {CODE}"):
        assert hub.read_invite(text) is None, text


def test_join_with_the_line_as_printed(make_ui, fake_client, helper, boxes):
    ui = make_ui()
    assert not ui.hub_box.winfo_manager() and not ui.hub_reach_row[1].winfo_manager()  # no hub, no word of it
    assert helper.calls() == []
    ui._hub_join()
    window = ui.hub_join_window
    window.line.set("hello")
    window.join()
    assert window.note.cget("text").startswith("This is not a hub's line.") and helper.calls() == []
    window.line.set(f"uvx rdp-kit-client hub join <hub> {CODE}")
    assert window.where.winfo_manager()
    window.join()
    assert window.note.cget("text") == "Enter the hub's address." and helper.calls() == []
    window.address.set("hub.example")
    window.join()
    pump(ui, lambda: ui.hub_list)
    assert helper.asked("join") == [["join", str(hub.folder()), "hub.example", "3395", "app", CODE]]
    assert not window.top.winfo_exists() and hub.joined() == ("hub.example", "3395")
    assert [ui.hub_tree.set(i, "name") for i in ui.hub_tree.get_children()] == ["office", "old-laptop"]
    assert [ui.hub_tree.set(i, "state") for i in ui.hub_tree.get_children()] == ["on", "off"]
    assert ui.hub_reach_row[1].winfo_manager()


@pytest.mark.parametrize("why, text", [("used", "used already"), ("old", "too old"), ("kind", "hub invite app"),
                                       ("silent", "doesn't answer"), ("code", "doesn't know this code")])
def test_a_code_that_is_refused_leaves_no_hub(make_ui, fake_client, helper, why, text):
    helper.how(why={"join": why})
    ui = make_ui()
    ui._hub_join()
    ui.hub_join_window.line.set(f"hub.example {CODE}")
    ui.hub_join_window.join()
    pump(ui, lambda: text in ui.hub_join_window.note.cget("text"))
    assert hub.joined() is None and ui.hub_join_window.button.instate(["!disabled"])


# ---- the list ------------------------------------------------------------------------------------


def test_a_silent_hub_never_holds_the_window(make_ui, fake_client, helper, monkeypatch):
    monkeypatch.setattr(hub, "ASK_TIME", 1.5)
    helper.join()
    helper.how(hang=["list"])
    start = time.monotonic()
    ui = make_ui()
    longest, last = 0.0, time.monotonic()
    while not ui.hub_note.cget("text"):
        ui.root.update()
        longest, last = max(longest, time.monotonic() - last), time.monotonic()
        assert last - start < 30
        time.sleep(0.01)
    assert longest < 1, "the window stood still"
    assert ui.hub_note.cget("text").startswith("The hub doesn't answer.")
    pump(ui, lambda: ["list", "let go"] in helper.calls())  # and its helper is gone


def test_coming_to_the_front_asks_at_most_once_in_30_seconds(ui, helper, monkeypatch):
    assert len(helper.asked("list")) == 1
    for _ in range(5):
        ui._hub_look()
    ui.hub_asked -= hub_ui.LOOK_AGAIN - 1
    ui._hub_look()
    assert not ui.hub_asking
    ui.hub_asked -= 2
    ui._hub_look()
    ui._hub_look()
    pump(ui, lambda: not ui.hub_asking)
    assert len(helper.asked("list")) == 2
    button(ui, "Look again").invoke()  # asks whatever the time
    pump(ui, lambda: not ui.hub_asking)
    assert len(helper.asked("list")) == 3


def test_the_filter_searches_both_lists(ui):
    ui.saved = {"media-pc": {**app.FIELDS, "host": "192.0.2.3"}}
    ui.filter.set("off")
    assert ui.visible == [] and ui.hub_tree.get_children() == (OFFICE,)
    ui.filter.set("392 359")
    assert ui.hub_tree.get_children() == (LAPTOP,)
    ui.filter.set("")
    assert len(ui.hub_tree.get_children()) == 2 and ui.visible == ["media-pc"]


def test_taken_off_the_hub(ui, helper):
    helper.how(why={"list": "removed"})
    assert not ui._hub_may_join()
    ui._hub_look(now=True)
    pump(ui, lambda: not ui.hub_asking)
    assert ui.hub_note.cget("text") == "This app was taken off the hub."
    assert ui.hub_tree.get_children() == () and ui._hub_may_join()


# ---- connecting ----------------------------------------------------------------------------------


def test_first_connection_asks_and_yes_starts_it(ui, helper, fake_client):
    helper.how(asks=True)
    choose(ui)
    assert ui.name.get() == "office" and ui.vars["host"].get() == "" and ui.vars["hub_id"].get() == OFFICE
    ui.password.set("pw")
    ui._connect()
    pump(ui, lambda: ui.hub_questions)
    question = next(iter(ui.hub_questions.values()))
    assert question.key.cget("text").replace("\n", "") == KEY
    assert not fake_client.exists() and helper.told() == []  # nothing before the person's yes
    question.yes.invoke()
    pump(ui, lambda: "connected directly" in ui.hub_took_note.cget("text") or fake_client.exists())
    pump(ui, lambda: not ui.sessions)
    assert helper.told() == [f"yes {KEY}\n"] and ["ended"] in helper.calls()
    args = connected(fake_client)
    assert f"/port:{hub.local_port(OFFICE)}" in args and "/u:alice" in args and "/p:pw" in args
    assert not [a for a in args if "cert" in a.lower()]
    assert all(call[1] == OFFICE for call in ([c[0], c[4]] for c in helper.asked("find") + helper.asked("app")))


@pytest.mark.parametrize("how", ["no", "return", "escape", "close", "disconnect"])
def test_everything_but_yes_is_a_no(ui, helper, fake_client, how):
    helper.how(asks=True)
    choose(ui)
    ui.password.set("pw")
    ui._connect()
    pump(ui, lambda: ui.hub_questions)
    question = next(iter(ui.hub_questions.values()))
    if how == "no":
        question.no.invoke()
    elif how == "close":
        ui.root.tk.call(*ui.root.tk.splitlist(question.top.protocol("WM_DELETE_WINDOW")))
    elif how == "disconnect":
        ui.sessions[0].stop()
    else:
        question.top.focus_force()
        question.top.event_generate("<Return>" if how == "return" else "<Escape>")
    pump(ui, lambda: not ui.sessions)
    assert not question.top.winfo_exists() and not fake_client.exists()
    assert not any(told.startswith("yes") for told in helper.told())
    if how != "disconnect":
        assert ui.hub_note.cget("text") == "Not connected. Nothing was sent to it."


def test_another_computer_under_the_same_name_is_said(ui, helper):
    helper.how(asks=True, before="111222333")
    choose(ui)
    ui.password.set("pw")
    ui._connect()
    pump(ui, lambda: ui.hub_questions)
    question = next(iter(ui.hub_questions.values()))
    assert "111 222 333 before, 482 913 007 now" in question.moved.cget("text").replace("\u00a0", " ")
    question.answer(False)
    pump(ui, lambda: not ui.sessions)


def test_a_changed_key_offers_no_yes(ui, helper, fake_client):
    helper.how(why={"app": "key"})
    choose(ui)
    ui.password.set("pw")
    ui._connect()
    pump(ui, lambda: getattr(ui, "hub_changed", None))
    top = ui.hub_changed.top
    buttons = [w.cget("text") for w in widgets(ui) if w.winfo_class() == "TButton" and w.winfo_toplevel() is top]
    assert buttons == ["Close"] and not fake_client.exists() and not ui.hub_questions


def test_off_is_said_and_nothing_starts(ui, helper, fake_client):
    ui.hub_tree.selection_set([LAPTOP])
    ui._hub_open()
    assert ui.hub_note.cget("text") == "old-laptop (392 359 702) is off."
    ui._hub_form()
    ui.vars["hub_id"].set(LAPTOP)
    ui.vars["user"].set("alice")
    ui.password.set("pw")
    ui._connect()
    pump(ui, lambda: ui.sessions)
    pump(ui, lambda: not ui.sessions)
    assert not fake_client.exists() and helper.asked("app") == []
    pump(ui, lambda: not ui.hub_asking)
    assert ui.hub_note.cget("text") == "old-laptop (392 359 702) is off."


def test_saved_it_is_one_double_click(ui, helper, fake_client):
    choose(ui, size="800x600", transport="tcp")
    ui.password.set("pw")
    assert ui._save()
    settle(ui)
    ui._new()
    assert ui.vars["hub_id"].get() == "" and ui.hub_reach.get() == "address"
    ui.hub_tree.selection_set([OFFICE])
    ui._hub_open()
    pump(ui, lambda: fake_client.exists())
    args = connected(fake_client)
    assert "/size:800x600" in args and "/transport:tcp" in args and "/p:pw" in args
    pump(ui, lambda: not ui.sessions)


def press(ui, number, times=1):
    """Real button events on that computer's row, with their time: without one, any two are a double-click."""
    ui.root.update()
    x, y, width, height = ui.hub_tree.bbox(number)
    for _ in range(times):
        at = {"x": x + 5, "y": y + height // 2, "time": time.monotonic_ns() // 1_000_000 % 2**31}
        ui.hub_tree.event_generate("<ButtonPress-1>", **at)
        ui.hub_tree.event_generate("<ButtonRelease-1>", **at)
    ui.root.update()


def test_one_click_fills_the_form_and_connect_works(ui, boxes, fake_client):
    press(ui, OFFICE)
    assert ui.name.get() == "office" and ui.vars["hub_id"].get() == OFFICE and not ui.sessions
    ui.vars["user"].set("alice")
    ui.password.set("pw")
    button(ui, "Connect").invoke()
    pump(ui, lambda: fake_client.exists())
    assert boxes == [] and f"/port:{hub.local_port(OFFICE)}" in connected(fake_client)
    pump(ui, lambda: not ui.sessions)


def test_one_click_on_a_computer_that_is_off(ui, helper):
    press(ui, LAPTOP)
    assert ui.vars["hub_id"].get() == LAPTOP and ui.name.get() == "old-laptop"
    assert ui.hub_note.cget("text") == "old-laptop (392 359 702) is off."
    press(ui, OFFICE)
    assert ui.vars["hub_id"].get() == OFFICE and ui.hub_note.cget("text") == ""


@pytest.mark.parametrize("answer, shown", [("cancel", OFFICE), ("discard", LAPTOP)])
def test_one_click_asks_about_unsaved_changes_first(ui, monkeypatch, answer, shown):
    asked = []
    monkeypatch.setattr(app, "ask_unsaved", lambda *_: asked.append(1) or answer)
    press(ui, OFFICE)
    assert asked == []
    ui.vars["user"].set("alice")
    press(ui, LAPTOP)
    assert asked == [1] and ui.vars["hub_id"].get() == shown and ui.hub_tree.selection() == (shown,)
    assert ui.vars["user"].get() == ("alice" if shown == OFFICE else "")


def test_the_selection_follows_the_form(ui, helper):
    ui.saved = {"media-pc": {**app.FIELDS, "host": "192.0.2.3"}, "work": {**app.FIELDS, "hub_id": OFFICE, "user": "bob"}}
    ui._refresh_saved()
    press(ui, OFFICE)
    assert ui.current == "work" and ui.vars["user"].get() == "bob"
    ui.saved_list.selection_clear(0, "end")
    ui.saved_list.selection_set(0)
    ui._on_select()
    assert ui.current == "media-pc" and ui.hub_tree.selection() == ()
    ui._hub_look(now=True)
    pump(ui, lambda: not ui.hub_asking)
    ui.root.update()
    assert ui.current == "media-pc" and ui.vars["host"].get() == "192.0.2.3"  # a new list changes no form
    time.sleep(0.6)  # not a double-click with the one before
    press(ui, OFFICE)
    assert ui.current == "work"


def test_a_double_click_connects_once_user_and_password_are_there(ui, fake_client):
    press(ui, OFFICE, 2)
    answered(ui)
    assert ui.vars["hub_id"].get() == OFFICE and not ui.sessions and not fake_client.exists()
    ui.vars["user"].set("alice")
    ui.password.set("pw")
    time.sleep(0.6)  # not a third and fourth click
    press(ui, OFFICE, 2)
    pump(ui, lambda: fake_client.exists())
    pump(ui, lambda: not ui.sessions)


def test_a_hub_that_goes_away_during_the_question(ui, helper, fake_client, monkeypatch):
    monkeypatch.setattr(hub, "READY", 1)
    helper.how(asks=True, hub_gone=True)
    choose(ui)
    ui.password.set("pw")
    ui._connect()
    pump(ui, lambda: ui.hub_questions)
    end = time.monotonic() + 2
    pump(ui, lambda: time.monotonic() > end)  # the person takes longer than READY
    assert ui.hub_questions and ui.sessions
    start = time.monotonic()
    next(iter(ui.hub_questions.values())).yes.invoke()
    pump(ui, lambda: not ui.sessions, timeout=8)
    assert time.monotonic() - start > 0.9  # anew, from the answer
    assert ui.hub_note.cget("text").startswith("The hub doesn't answer.")
    assert not fake_client.exists() and ["app", "let go"] in helper.calls()


def test_the_lines_under_running_are_not_cut(ui):
    # this is about the column's width: on a low screen (GitHub's Mac) the form leaves it no height at all
    ui.tabs.master.master.pack_forget()
    for width in (110, 260):
        ui.hub_took_note.configure(text="office (482 913 007): connected through the hub")
        ui.transport_note.configure(text="office [1]: transport TCP (QUIC got no answer at 127.0.0.1:20749)")
        ui.root.update()
        ui.hub_took_note.master.master.sashpos(0, width)
        ui.root.update()
        for note in (ui.hub_took_note, ui.transport_note):
            assert 0 < note.winfo_reqwidth() <= note.winfo_width() and note.winfo_reqheight() <= note.winfo_height()


def test_a_low_window_shows_the_lines_under_running(ui):
    """The list above them gives way: at 768 pixels it once took all the height, and no line was seen."""
    ui.root.geometry("1000x768")
    ui.hub_took_note.configure(text="office (482 913 007): connected through the hub")
    ui.transport_note.configure(text="office [1]: transport TCP (QUIC got no answer at 127.0.0.1:20749)")
    ui.root.update()
    if ui.root.winfo_height() < 760:
        pytest.skip("this screen is lower than the window")
    for note in (ui.transport_note, ui.hub_took_note):
        assert note.winfo_ismapped() and note.winfo_reqheight() <= note.winfo_height()
    assert ui.transport_note.winfo_y() < ui.hub_took_note.winfo_y()


def test_copy_command_is_grey_through_a_hub(ui):
    copy = button(ui, "Copy command")
    assert copy.instate(["!disabled"])
    choose(ui)
    assert copy.instate(["disabled"])
    ui.hub_reach.set("address")
    ui._hub_reached()
    assert copy.instate(["!disabled"])


def test_a_new_form_never_takes_a_saved_name(ui):
    ui.saved = {"office": {**app.FIELDS, "host": "192.0.2.3"}}
    choose(ui)
    assert ui.name.get() == "office (482 913 007)"


def test_no_computer_chosen_is_never_the_address(ui, boxes, fake_client):
    ui.vars["host"].set("192.0.2.3")
    ui.hub_reach.set("hub")
    ui._hub_reached()
    assert not ui.hub_address_rows[1].winfo_manager() and ui.hub_computer.winfo_manager()
    ui._connect()
    answered(ui)
    assert ui._save() is False
    assert boxes == ["Choose a computer of your hub."] * 2 and not fake_client.exists() and not ui.sessions
    ui.hub_reach.set("address")
    ui._hub_reached()
    assert ui.vars["host"].get() == "192.0.2.3" and ui.hub_address_rows[1].winfo_manager()


def test_what_is_left_out_shows_in_the_form_and_the_log(ui, helper, fake_client):
    choose(ui, extra="/cert:ignore /bpp:16")
    ui.password.set("pw")
    ui.root.update()
    assert ui.hub_left_note.cget("text").endswith(": /cert") and ui.hub_left_note.winfo_manager()
    assert "/cert" not in ui.preview.get("1.0", "end")
    ui._connect()
    pump(ui, lambda: fake_client.exists())
    pump(ui, lambda: not ui.sessions)
    assert "left out, because the way goes through the hub: /cert\n" in log_text(ui)
    assert "/bpp:16" in connected(fake_client)


def test_old_connections_load_and_an_older_app_reads_ours(home, make_ui, fake_client, helper):
    store = app.config_dir() / "profiles.json"
    store.parent.mkdir(parents=True, exist_ok=True)
    old = {k: v for k, v in app.FIELDS.items() if k != "hub_id"} | {"host": "192.0.2.3", "cert": "deny"}
    store.write_text(json.dumps({"old": old}), encoding="utf-8")
    ui = make_ui()
    ui.saved_list.selection_set(0)
    ui._on_select()
    assert ui.vars["hub_id"].get() == "" and ui.vars["cert"].get() == "deny" and not ui._changed()
    assert app.build_args(ui._form(), "")[:2] == ["/v:192.0.2.3", "/cert:deny"]
    ui.vars["hub_id"].set(OFFICE)
    assert ui._save()
    saved = json.loads(store.read_text(encoding="utf-8"))["old"]
    # an older app takes the fields it knows: each is there, in the form it had
    assert {k: saved[k] for k in old} == old and set(saved) - set(old) == {"hub_id"}


def test_an_app_that_was_killed_leaves_no_helper(helper):
    helper.join()
    run = (f"import pathlib, os; from rdp_kit_client import hub; hub.CLIENT = pathlib.Path({str(hub.CLIENT)!r})\n"
           f"way = hub.Way({OFFICE!r}, print, print, print); assert way.open(); os.kill(os.getpid(), 9)")
    subprocess.run([sys.executable, "-c", run], timeout=30,
                   env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    end = time.monotonic() + 10
    while ["ended"] not in helper.calls():
        assert time.monotonic() < end
        time.sleep(0.05)
