"""Default order offers HEVC 4:4:4 too where this computer's hardware decodes it and the server is
known to make it: the rule, the argument, and what the Display tab says."""

import json

import pytest
from helpers import pump
from test_server_memory import KEEPS, named, open_lab, save_lab, saved_codecs

from rdp_kit_client import app
from rdp_kit_client import codec_list as cl
from rdp_kit_client import server_memory as srvmem

# /codec-list as FreeRDP prints it (client/common/cmdline.c, print_form_decoders)
FORMS = """no hardware video decoder
HEVC 4:2:0 8-bit (form 3) decoders, in order:
  - VideoToolbox (hardware): yes
  - libavcodec (software): yes
HEVC 4:4:4 8-bit (form 5) decoders, in order:
  - VideoToolbox (hardware): {hardware}
  - libavcodec (software): yes
HEVC 4:4:4 10-bit (form 6) decoders, in order:
  - VideoToolbox (hardware): {ten}
  - libavcodec (software): yes
"""
MAC = FORMS.format(hardware="yes", ten="yes")
CPU = FORMS.format(hardware="no, not on this Mac", ten="no, not on this Mac")
ONLY8 = FORMS.format(hardware="yes", ten="no, not on this Mac")
OLD = "0 D3D11VA Some GPU (AV1 4:2:0 decode)"  # a client from before the forms

HW420 = "HEVC 4:2:0 8-bit: NVENC (hardware)"
HW444 = "HEVC 4:4:4 8-bit: NVENC (hardware)"
SW420 = "HEVC 4:2:0 8-bit: Kvazaar (software)"
SW444 = "HEVC 4:4:4 8-bit: Kvazaar (software)"
SW444_10 = "HEVC 4:4:4 10-bit: Kvazaar (software)"
BOTH = f"{HW420}; {HW444}"


@pytest.mark.parametrize("text, depths", [
    (MAC, {8, 10}), (CPU, set()), (ONLY8, {8}), (OLD, set()), ("", set()),
    (MAC.replace("8-bit (form 5)", "8-bit (form 15)"), {8, 10}),
    ("HEVC 4:4:4 8-bit (form 5) decoders, in order:\n  none for this platform\n", set()),
])
def test_this_computers_hardware(text, depths):
    assert cl.decodes_hevc444(text) == depths


@pytest.mark.parametrize("said, yes", [
    (BOTH, True),
    (f"{SW420}; {SW444}", True),             # no hardware at all: nothing gets worse
    (f"{HW420}; {SW420}; {SW444}", False),   # hardware makes 4:2:0 only
    (f"{HW420}; {HW444[:-1]}, off)", False),
    (SW420, False), ("AV1 4:4:4 8-bit: libaom (software)", False), ("no video codec", False),
    # its hardware makes 4:4:4 at 8 bit only: at 10 bit it would get worse
    (f"{BOTH}; HEVC 4:2:0 10-bit: NVENC (hardware)", False),
    (f"{BOTH}; HEVC 4:2:0 10-bit: NVENC (hardware, off)", True),
])
def test_the_server_loses_nothing(said, yes):
    assert srvmem.makes_hevc444(srvmem.parse_abilities(said)) == ({8} if yes else set())


def test_only_default_order_gets_the_argument():
    base = {**app.FIELDS, "host": "h"}
    before, after = app.build_args(base, ""), app.build_args(base, "", hevc444=True)
    assert [a for a in after if a not in before] == [cl.OFFER_444_ARG]
    assert not any(a.startswith("/gfx") for a in after) and cl.STRICT_ARG not in after
    for own in ("HEVC:i420,AV1", "off", cl.NONE_SETTING):
        v = {**base, "gfx": own}
        assert app.build_args(v, "", hevc444=True) == app.build_args(v, "")


def test_automatic_is_the_default_order_the_session_had():
    """Keep for this computer: Automatic is Default order again; what is kept on top of it
    starts from the 4:4:4 the session had."""
    assert cl.kept(cl.DEFAULT_SETTING, "", "", None, None, True) == (cl.DEFAULT_SETTING, "")
    assert cl.kept(cl.DEFAULT_SETTING, "", None, None, 10, True)[0].startswith("HEVC:i444:10,")
    assert cl.kept(cl.DEFAULT_SETTING, "", None, None, 10)[0].startswith("HEVC:i420:10,")
    # a list of the user's own stays as it is
    assert cl.kept("HEVC:i420,AV1:i444", "", "av1", None, None, True)[0] == "AV1:i444,HEVC:i420"


@pytest.fixture
def lab(make_ui, fake_client, home, monkeypatch):
    """A window whose connection "lab" goes to a server that said the given codecs."""
    def start(said: str | None = BOTH, decoders: str = MAC, switch: bool = True, **fields):
        monkeypatch.setenv("FAKE_DECODERS", decoders)
        if switch:
            monkeypatch.setenv("FAKE_HEVC444", "1")
        if said is not None:
            path = app.config_dir() / "servers.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"lab": {
                "server": "rdp.example.com:3389", "abilities": said,
                "abilities_at": "2026-12-31T09:30:00"}}), encoding="utf-8")
        ui = make_ui()
        open_lab(ui, **fields)
        pump(ui, lambda: ui.asked444 <= set(ui.helps))  # what it asked was answered
        return ui
    return start


def sent(fake_client) -> list[str]:
    return json.loads(fake_client.read_text(encoding="utf-8"))["stdin"].splitlines()


def shown(ui) -> tuple[bool, str, bool]:
    """(the argument in the command, the HEVC row's colour, the sentence under the list)"""
    ui.root.update()
    return (cl.OFFER_444_ARG in ui.preview.get("1.0", "end"),
            named(ui.root, "codec-hevc-colour").get(),
            "HEVC in 4:4:4" in ui.codec_note.cget("text"))


YES, NO = (True, "4:4:4", True), (False, "4:2:0", False)


def test_both_can_it_is_shown_and_sent(lab, fake_client):
    ui = lab()
    assert shown(ui) == YES
    assert ui.vars["gfx"].get() == cl.DEFAULT_SETTING and not ui._changed()  # nothing saved
    ui._launch("lab", ui._form(), "s3cret!")
    session = ui.sessions[0]  # it leaves the list as soon as its client ends
    pump(ui, fake_client.exists, timeout=20)
    args = sent(fake_client)
    assert cl.OFFER_444_ARG in args and not any(a.startswith("/gfx:") for a in args)
    assert session.hevc444


@pytest.mark.parametrize("given", [
    {"decoders": CPU}, {"decoders": ONLY8, "said": f"{SW420}; {SW444}; {SW444_10}"},
    {"decoders": OLD}, {"switch": False}, {"said": None},
    {"said": f"{HW420}; {SW444}"}, {"decoding": app.SOFTWARE_FIRST},
    {"extra": "/gfx:AV1"}, {"extra": "/w:800 -gfx"},
], ids=["no hardware", "10-bit in software only", "old client's list",
        "client without the switch", "unknown server", "server hardware 4:2:0 only",
        "software first", "codec in extra", "gfx off in extra"])
def test_else_it_is_as_before(lab, given):
    assert shown(lab(**given)) == NO


@pytest.mark.parametrize("given", [
    {"decoders": ONLY8}, {"said": f"{SW420}; {SW444}; {SW444_10}"},
], ids=["a server of 8-bit", "both depths on both sides"])
def test_every_depth_the_server_makes_is_in_hardware_here(lab, given):
    assert shown(lab(**given)) == YES


def test_a_list_of_the_users_own_is_never_touched(lab):
    ui = lab(gfx="HEVC:i420,AV1:i444")
    assert shown(ui) == NO and "/gfx:HEVC:i420,AV1:i444" in ui.preview.get("1.0", "end")
    ui._codecs_default()
    pump(ui, lambda: bool(ui.decodes444))
    assert shown(ui) == YES
    # the first change starts from the rows shown, and is a list like any other
    ui._codecs_set(1, on=False)
    assert shown(ui) == (False, "4:4:4", False)
    assert ui.vars["gfx"].get().startswith("HEVC:i444,AV2:i444")


def test_a_connection_does_not_wait_for_the_answer(lab, fake_client):
    """Not known yet at Connect: as before."""
    ui = lab()
    ui.decodes444.clear()
    ui._launch("lab", ui._form(), "s3cret!")
    session = ui.sessions[0]  # it leaves the list as soon as its client ends
    pump(ui, fake_client.exists, timeout=20)
    assert cl.OFFER_444_ARG not in sent(fake_client) and not session.hevc444


def test_a_depth_kept_in_the_session_keeps_its_444(lab, fake_client, monkeypatch):
    monkeypatch.setenv("FAKE_SAY", KEEPS.format("1: - - 10"))
    monkeypatch.setenv("FAKE_STAY", "2")
    ui = lab()
    save_lab(ui)
    ui._launch("lab", ui._form(), "s3cret!")
    pump(ui, lambda: saved_codecs(ui)[0] != cl.DEFAULT_SETTING, timeout=20)
    assert saved_codecs(ui)[0].startswith("HEVC:i444:10,AV1:i444:10")
