"""The window and a newer version: silent and offline until the user asks or turns the switch on."""

import json
import socket
import time

import pytest
from fake_releases import HAVE, NEW, fake, release  # noqa: F401  (fake: a fixture)
from helpers import pump

from rdp_kit_client import app, updates


@pytest.fixture
def released(monkeypatch):
    """The window as that release, whatever this checkout is."""
    monkeypatch.setattr(app, "__version__", HAVE)
    monkeypatch.setattr(app, "FIRST_LOOK", 1)
    monkeypatch.setattr(updates, "way", lambda: (updates.TOOL, f"uv tool install {updates.NAME}@latest"))


def below(parent):
    for child in parent.winfo_children():
        yield child
        yield from below(child)


def texts(parent):
    return [str(w.cget("text")) for w in below(parent) if "text" in w.keys()]


def button(parent, text):
    return next(w for w in below(parent) if w.winfo_class() == "TButton" and w.cget("text") == text)


def run_for(ui, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        ui.root.update()
        time.sleep(0.01)


def switch_on(home):
    folder = app.config_dir()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "settings.json").write_text(json.dumps({"look_for_updates": True}), encoding="utf-8")


def test_as_it_comes_not_one_request(fake, released, fake_client, make_ui, monkeypatch):  # noqa: F811
    tried = []
    for name in ("connect", "connect_ex"):
        was = getattr(socket.socket, name)
        monkeypatch.setattr(socket.socket, name, lambda s, a, was=was: (tried.append(a), was(s, a))[1])
    monkeypatch.setattr(app, "LOOK_EVERY", 50)  # a day is short here
    ui = make_ui()
    ui._about()  # the section with the button and the switch is open, too
    run_for(ui, 2)
    assert fake.requests == [] and tried == []
    assert ui.next_look is None and ui.update_bar is None and not ui.about.look_by_itself.get()


def test_a_press_is_one_request_and_the_line_shows(fake, released, fake_client, make_ui):  # noqa: F811
    ui = make_ui()
    ui._about()
    button(ui.about, "Check for updates").invoke()
    pump(ui, lambda: ui.update_bar)
    assert fake.requests == ["/releases"]
    said = f"Version {NEW} is here (you have {HAVE})."
    assert said in texts(ui.update_bar) and "Something is better." in texts(ui.update_bar)
    pump(ui, lambda: said in texts(ui.about))
    run_for(ui, 0.5)
    assert fake.requests == ["/releases"]
    assert not (app.config_dir() / "settings.json").exists()  # a press turns nothing on


def test_the_newest_version_and_no_network_are_said_at_the_button(fake, released, fake_client, make_ui):  # noqa: F811
    fake.answers["/releases"] = [release(updates.NAME, HAVE)]
    ui = make_ui()
    ui._about()
    button(ui.about, "Check for updates").invoke()
    pump(ui, lambda: "You have the newest version for this system." in texts(ui.about))
    fake.close()
    button(ui.about, "Check for updates").invoke()
    pump(ui, lambda: any(t.startswith("No answer about newer versions: ") for t in texts(ui.about)))
    assert ui.update_bar is None


def test_the_button_comes_back_whatever_went_wrong(released, fake_client, make_ui, monkeypatch):
    def gone():
        raise FileNotFoundError(2, "No such file or directory")  # started in a folder that was deleted since

    monkeypatch.setattr(updates, "look", lambda have: updates.Newer(NEW))
    monkeypatch.setattr(updates, "way", gone)
    ui = make_ui()
    ui._about()
    press = button(ui.about, "Check for updates")
    press.invoke()
    pump(ui, lambda: any(t.startswith("No answer about newer versions: ") for t in texts(ui.about)))
    assert not press.instate(["disabled"])


def test_the_switch_looks_at_the_start_and_again_a_day_later(fake, released, fake_client, home, make_ui,  # noqa: F811
                                                             monkeypatch):
    switch_on(home)
    monkeypatch.setattr(app, "LOOK_EVERY", 700)
    ui = make_ui()
    pump(ui, lambda: ui.update_bar)
    assert len(fake.requests) == 1
    pump(ui, lambda: len(fake.requests) == 2)
    ui.look_by_itself(False)
    run_for(ui, 1.2)
    asked = len(fake.requests)
    run_for(ui, 1.2)
    assert len(fake.requests) == asked <= 3
    assert json.loads((app.config_dir() / "settings.json").read_text(encoding="utf-8"))["look_for_updates"] is False


def test_the_switch_without_a_network_is_silent_and_never_slows_the_start(released, fake_client, home, make_ui,
                                                                          monkeypatch):
    def slow(*_):
        time.sleep(2)
        raise updates.Failed("no answer")

    monkeypatch.setattr(updates, "fetch", slow)
    switch_on(home)
    ui = make_ui()
    assert ui.next_look
    longest = 0.0
    end = time.monotonic() + 3
    while (now := time.monotonic()) < end:
        ui.root.update()
        longest = max(longest, time.monotonic() - now)
        time.sleep(0.005)
    assert longest < 1 and ui.update_bar is None
    assert "no answer" not in ui.log.get("1.0", "end")


def test_later_puts_this_version_off_and_not_the_next(fake, released, fake_client, home, make_ui):  # noqa: F811
    switch_on(home)
    ui = make_ui()
    pump(ui, lambda: ui.update_bar)
    button(ui.update_bar, "Later").invoke()
    assert ui.update_bar is None
    ui.look_for_updates()
    pump(ui, lambda: len(fake.requests) == 2)
    run_for(ui, 0.4)
    assert ui.update_bar is None
    fake.answers["/releases"].insert(0, release(updates.NAME, "20270101.1", "- **Security: a hole is closed.** Now."))
    ui.look_for_updates()
    pump(ui, lambda: ui.update_bar)
    assert f"Version 20270101.1 is here, with a security repair (you have {HAVE})." in texts(ui.update_bar)


@pytest.mark.parametrize("code", ["zh", "ja", "fr"])
def test_the_line_speaks_the_language(released, fake_client, make_ui, monkeypatch, code):
    monkeypatch.setenv("RDP_KIT_CLIENT_LANG", code)
    ui = make_ui()
    ui._show_newer(updates.Newer(NEW, "New."), "")
    ui._about()
    shown = " ".join(texts(ui.update_bar) + texts(ui.about))
    assert NEW in shown and "is here" not in shown and "Check for updates" not in shown


@pytest.mark.parametrize("code, words", [("en", updates.UNSIGNED), ("zh", "无法检查新版本的签名"), ("ja", "署名は確認できず"),
                                         ("fr", "la signature d'une nouvelle version ne peut pas")])
def test_a_computer_that_cant_check_the_signature_says_so_before_the_press(released, fake_client, make_ui, monkeypatch,
                                                                           code, words):
    monkeypatch.setenv("RDP_KIT_CLIENT_LANG", code)
    monkeypatch.setattr(app.update, "can", lambda: True)
    ui = make_ui()
    for there in (True, False):
        monkeypatch.setattr(updates, "signature_checked_here", lambda there=there: there)
        ui._show_newer(updates.Newer(NEW, "New."), "")
        assert (words in " ".join(texts(ui.update_bar))) is not there
