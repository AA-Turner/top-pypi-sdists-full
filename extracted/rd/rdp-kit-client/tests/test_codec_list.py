"""The Display tab's codec list (codec_list.py): the web's model, and the old saved values."""

import pytest

from rdp_kit_client import codec_list as cl
from rdp_kit_client.codec_list import Row


def ids(rows, on=True):
    return [r.id for r in rows if r.on == on]


def test_default_order_is_the_clients_own():
    """FreeRDP's order when no codec is named: HEVC 4:2:0, AV1, AV2, H.264, RemoteFX, progressive."""
    rows = cl.default_rows()
    assert ids(rows) == ["hevc", "av1", "av2", "h264", "rfx", "progressive"]
    assert cl.gfx_value(rows) == "HEVC:i420,AV1:i444,AV2:i444,AVC444,AVC420,RFX,progressive"


def test_the_ticked_codecs_go_in_the_lists_order():
    """The PO, 2026-12-01 (decision B): HEVC, then AV1 keeps AV1 as the fallback."""
    rows = cl.normalize([Row("hevc"), Row("av1"), Row("h264", i444=False)])
    assert cl.gfx_value(rows) == "HEVC:i444,AV1:i444,AVC420"


@pytest.mark.parametrize("bits, token", [("auto", "HEVC:i420"), ("10", "HEVC:i420:10"),
                                         ("8", "HEVC:i420:8")])
def test_hevc_bit_depth_tokens(bits, token):
    """The tokens freerdp-web sends too (web-g4, 2026-12-01)."""
    rows = cl.normalize([Row("hevc", i444=False, bits=bits)])
    assert cl.gfx_value(rows) == token


def test_hevc_av1_and_av2_keep_a_bit_depth():
    rows = cl.normalize([Row("av1", bits="10"), Row("hevc", bits="9"), Row("av2", bits="8"),
                         Row("h264", bits="10")])
    assert {r.id: r.bits for r in rows if r.on} == {"av1": "10", "hevc": "auto", "av2": "8",
                                                    "h264": "auto"}
    value = cl.gfx_value(rows)
    assert value == "AV1:i444:10,HEVC:i444,AV2:i444:8,AVC444,AVC420"
    assert cl.gfx_value(cl.parse(value)) == value
    assert cl.names_av_depth(value) and not cl.names_av_depth("HEVC:i444:10,AV1:i444")


SAVED = [Row("av1"), Row("hevc", i444=True, bits="8"), Row("av2", on=False),
         Row("h264", i444=False)]


def keep(rows, *chosen) -> tuple[str, str]:
    rows = cl.normalize(rows)
    return cl.kept(cl.keep_value(rows), cl.order_value(rows), *chosen)


@pytest.mark.parametrize("chosen, value", [
    # the codec only: to the top, its saved colour and depth stay, the others keep their order
    (("hevc", None, None), "HEVC:i444:8,AV1:i444,AVC420"),
    (("h264", None, None), "AVC420,AV1:i444,HEVC:i444:8"),
    (("av2", None, None), "AV2:i444,AV1:i444,HEVC:i444:8,AVC420"),  # ticked by it
    # with its colour and depth, 0 for Automatic; the other rows keep theirs
    (("hevc", 420, 10), "HEVC:i420:10,AV1:i444,AVC420"),
    (("hevc", 0, 0), "HEVC:i420,AV1:i444,AVC420"),
    # the colour or the depth only: order and ticks stay
    ((None, 420, None), "AV1:i420,HEVC:i420:8,AVC420"),
    ((None, None, 10), "AV1:i444:10,HEVC:i444:10,AVC420"),
    # Automatic: the default order
    (("", None, None), cl.DEFAULT_SETTING),
    (("", 0, 0), cl.DEFAULT_SETTING),
    (("", 444, None), "HEVC:i444,AV1:i444,AV2:i444,AVC444,AVC420,RFX,progressive"),
])
def test_what_a_session_keeps(chosen, value):
    """The PO, 2026-12-31: only the rows chosen in the session change the saved list."""
    gfx, order = keep(SAVED, *chosen)
    assert gfx == value
    if gfx == cl.DEFAULT_SETTING:
        assert order == ""
    else:  # and it opens as the same rows, an unticked one in its place
        assert cl.settle(gfx, order) == (cl.order_rows(order), "list", gfx)


def test_a_session_keeps_on_top_of_the_default_order():
    assert cl.kept(cl.DEFAULT_SETTING, "", "av1", None, None)[0] == \
        "AV1:i444,HEVC:i420,AV2:i444,AVC444,AVC420,RFX,progressive"


def test_normalize_keeps_each_codec_once_and_adds_the_missing_ones_off():
    """The missing ones go after, in the client's own order, each in its own default mode."""
    rows = cl.normalize([Row("rfx"), Row("rfx", on=False), Row("nope")])
    assert [r.id for r in rows] == ["rfx", "hevc", "av1", "av2", "h264", "progressive"]
    assert ids(rows) == ["rfx"]
    assert next(r for r in rows if r.id == "hevc").i444 is False  # HEVC's default is 4:2:0


# Every value the old "Graphics codec" dropdown saved (GFX_CHOICES before v2): the rows it opens
# as (ticked, in order, colour) and what the list sends for it now. FreeRDP reads a list as
# exactly the codecs it names since release-20261120.2 (codec-g4, 2026-12-12), so each offers
# what it names; 20261202.x to 20261207.3 showed AV1 and AV2 ticked beside them (fault 1's
# reading of an older FreeRDP), though the client never offered them.
OLD = {
    "AVC444": (["h264"], {"h264": True}, "AVC444,AVC420"),
    "AVC420": (["h264"], {"h264": False}, "AVC420"),
    "RFX": (["rfx"], {}, "RFX"),
    "progressive": (["progressive"], {}, "progressive"),
    "HEVC:i420,AV1": (["hevc", "av1"], {"hevc": False, "av1": True}, "HEVC:i420,AV1:i444"),
    "HEVC:i444,AV1": (["hevc", "av1"], {"hevc": True, "av1": True}, "HEVC:i444,AV1:i444"),
    "AV1:i444": (["av1"], {"av1": True}, "AV1:i444"),
    "AV1:i420": (["av1"], {"av1": False}, "AV1:i420"),
    "AV2:i444": (["av2"], {"av2": True}, "AV2:i444"),
    "AV2:i420": (["av2"], {"av2": False}, "AV2:i420"),
}


@pytest.mark.parametrize("value", sorted(OLD))
def test_an_old_saved_value_opens_as_its_rows(value):
    ticked, colour, sent = OLD[value]
    rows = cl.parse(value)
    assert rows is not None
    assert ids(rows) == ticked
    for cid, i444 in colour.items():
        assert next(r for r in rows if r.id == cid).i444 is i444
    assert cl.gfx_value(rows) == sent


def test_every_old_dropdown_entry_is_covered():
    from rdp_kit_client import app
    assert set(app.GFX_CHOICES) - {cl.DEFAULT_SETTING, cl.OFF_SETTING} <= set(OLD)


@pytest.mark.parametrize("value", ["(default)", "off", "", "AV1:i555", "H263", "HEVC:i444:12"])
def test_values_that_are_no_list(value):
    assert cl.parse(value) is None


def test_av_codecs_turned_off_stay_off():
    rows = cl.parse("AV2:off,AV1:off,HEVC:i444:10,AVC420")
    assert ids(rows) == ["hevc", "h264"]
    assert next(r for r in rows if r.id == "hevc").bits == "10"


def test_a_list_round_trips():
    """Saved as gfx_order beside the /gfx value, the rows come back as they were: places, ticks,
    modes, the unticked rows too."""
    rows = cl.normalize([Row("hevc", bits="10"), Row("av1", on=False, i444=False),
                         Row("h264"), Row("av2", on=False), Row("progressive"),
                         Row("rfx", on=False)])
    again, kind, sent = cl.settle(cl.gfx_value(rows), cl.order_value(rows))
    assert (again, kind, sent) == (rows, "list", "HEVC:i444:10,AVC444,AVC420,progressive")


# ---- his fault 1 (2026-12-12): "the encoding chosen should not move up" ----

def toggle(rows, cid):
    """What the window does on a click of a row's tick: that row changes, then it is saved
    as both settings and read back."""
    rows = [cl.replace(r, on=not r.on) if r.id == cid else r for r in rows]
    return cl.settle(cl.keep_value(rows), cl.order_value(rows))[0]


@pytest.mark.parametrize("cid", list(cl.VIDEO))
def test_a_tick_or_an_untick_moves_no_row(cid):
    """Unticked, a row stays where it was; ticked again, too. Only the arrows move rows."""
    rows = cl.default_rows()
    order = [r.id for r in rows]
    off = toggle(rows, cid)
    assert [r.id for r in off] == order
    assert next(r for r in off if r.id == cid).on is False
    back = toggle(off, cid)
    assert back == rows


def test_unticking_every_row_but_the_last_keeps_the_order():
    rows = cl.default_rows()
    order = [r.id for r in rows]
    for cid in order[:-1]:
        rows = toggle(rows, cid)
        assert [r.id for r in rows] == order
    assert ids(rows) == ["progressive"]
    assert cl.gfx_value(rows) == "progressive"


def test_a_row_ticked_again_keeps_its_own_mode():
    """HEVC 4:2:0 by default: unticked and ticked again it is 4:2:0, not 4:4:4 (20261207.3 gave
    HEVC:i444); a mode of your own (4:4:4, 10-bit) is kept the same way."""
    rows = cl.default_rows()
    assert cl.gfx_value(toggle(toggle(rows, "hevc"), "hevc")).startswith("HEVC:i420,")
    mine = [cl.replace(r, i444=True, bits="10") if r.id == "hevc" else r for r in rows]
    assert cl.gfx_value(toggle(toggle(mine, "hevc"), "hevc")).startswith("HEVC:i444:10,")


def test_a_row_an_old_value_never_named_comes_with_its_default_mode():
    """An old saved value without HEVC opens with HEVC unticked; a tick gives HEVC 4:2:0."""
    rows, kind, _ = cl.settle("AV1:i444")
    assert kind == "list"
    rows = toggle(rows, "hevc")
    assert "HEVC:i420" in cl.gfx_value(rows).split(",")


# ---- his fault 2 (2026-12-12): no ":off", only the ticked codecs in their order ----

def test_the_gfx_value_names_only_the_ticked_codecs():
    """Every one of the 64 tick patterns of the default rows: no ":off", nothing unticked."""
    import itertools
    base = cl.default_rows()
    for ticks in itertools.product([True, False], repeat=len(base)):
        rows = [cl.replace(r, on=t) for r, t in zip(base, ticks)]
        value = cl.gfx_value(rows)
        assert ":off" not in value
        names = {t.split(":")[0] for t in value.split(",") if t}
        expect = {"hevc": {"HEVC"}, "av1": {"AV1"}, "av2": {"AV2"}, "h264": {"AVC444", "AVC420"},
                  "rfx": {"RFX"}, "progressive": {"progressive"}}
        assert names == set().union(*(expect[r.id] for r in rows if r.on))


def test_no_row_ticked_is_its_own_state_never_default_order():
    """The PO's must (2026-12-12): no codec ticked is said, never taken for Default order (an
    empty /gfx value would be); the rows keep their places, ticks back give the list back."""
    rows = cl.default_rows()
    order = [r.id for r in rows]
    for cid in order:
        rows = toggle(rows, cid)
    assert cl.keep_value(rows) == cl.NONE_SETTING
    again, kind, wire = cl.settle(cl.NONE_SETTING, cl.order_value(rows))
    assert kind == "none" and wire == cl.NONE_SETTING and [r.id for r in again] == order
    assert not any(r.on for r in again)
    assert cl.gfx_value(toggle(again, "av2")) == "AV2:i444"
    assert cl.settle(cl.NONE_SETTING, "")[1] == "none"  # no order: the client's, all unticked


def test_no_row_ticked_sends_nothing():
    from rdp_kit_client import app
    args = app.build_args({"host": "h", "gfx": cl.NONE_SETTING}, "")
    assert not any(a.startswith(("/gfx", "-gfx", "+gfx")) for a in args)


@pytest.mark.parametrize("value", ["HEVC:i420,AV1", "AV1:i444", "AVC444", "HEVC:i444:10,RFX"])
def test_a_value_without_off_goes_as_it_is(value):
    """It already means what FreeRDP reads; a bare AV1 is the best chroma the client decodes."""
    assert cl.settle(value)[2] == value


# ---- what earlier versions saved: read without loss ----

@pytest.mark.parametrize("value, sent, ticked", [
    # 20261202.x to 20261207.3: the list, AV1 and AV2 named :off when unticked
    ("HEVC:i420,AVC444,AVC420,AV1:off,AV2:off", "HEVC:i420,AVC444,AVC420", ["hevc", "h264"]),
    ("AV1:i444,HEVC:i420,AVC420,AV2:off", "AV1:i444,HEVC:i420,AVC420", ["av1", "hevc", "h264"]),
    ("RFX,AV2:off,AV1:off", "RFX", ["rfx"]),
    # only :off named: FreeRDP's older meaning, its own order without those (codec-g4)
    ("AV2:off,AV1:off", "HEVC:i420,AVC444,AVC420,RFX,progressive",
     ["hevc", "h264", "rfx", "progressive"]),
    ("AV1:off", "HEVC:i420,AV2:i444,AVC444,AVC420,RFX,progressive",
     ["hevc", "av2", "h264", "rfx", "progressive"]),
    # the old dropdown: exactly what it names
    ("HEVC:i420,AV1", "HEVC:i420,AV1", ["hevc", "av1"]),
])
def test_an_earlier_versions_list_offers_the_same_codecs(value, sent, ticked):
    rows, kind, wire = cl.settle(value, "")
    assert kind == "list" and ids(rows) == ticked and wire == sent


def test_a_value_an_earlier_version_changed_wins_over_a_stale_order():
    """This version saved the rows; an older one then changed only the /gfx value (it knows no
    gfx_order): the value counts, read in the older meaning."""
    rows = cl.default_rows()
    order = cl.order_value(rows)
    rows2, kind, wire = cl.settle("RFX,AV2:off,AV1:off", order)
    assert ids(rows2) == ["rfx"] and wire == "RFX"


@pytest.mark.parametrize("order", ["junk", "hevc:on:i420", "x:on:i420:auto",
                                   "hevc:maybe:i420:auto"])
def test_an_unreadable_order_falls_back_to_the_value(order):
    assert cl.order_rows(order) is None
    assert cl.settle("RFX", order)[2] == "RFX"


@pytest.mark.parametrize("value, kind", [("(default)", "auto"), ("off", "off"),
                                         ("AV1:i555", "other")])
def test_no_list_ignores_the_order(value, kind):
    """Default order, Off and a value the list can't show pass as they are."""
    rows, what, wire = cl.settle(value, cl.order_value(cl.default_rows()))
    assert (what, wire) == (kind, value)


@pytest.mark.parametrize("value, kind", [("(default)", "auto"), ("", "auto"), ("off", "off"),
                                         ("AV1:i555", "other"), ("HEVC:i420,AV1", "list")])
def test_rows_of_says_what_a_value_is(value, kind):
    rows, what = cl.rows_of(value)
    assert what == kind
    assert len(rows) == len(cl.VIDEO)



def test_the_strict_probe_finds_freerdps_own_help_line():
    """FreeRDP prints its switch with a + (sdl-freerdp 20261202.7 /help, copied as is): the probe
    must find it there. 20261202.3 looked for "/gfx-codec-strict", which no FreeRDP prints, and
    refused every codec list as "too old" (kit round 46853186758, demo / record)."""
    real = ("    +gfx-codec-strict                 Enable Ends the session rather than \n"
            "                                      accept another video codec than the one \n"
            "                                      /gfx names (codec, chroma, bit depth).\n")
    assert cl.STRICT_HELP in real
    older = "    /gfx:[[progressive[:on|off]|RFX[:on|off]|AVC420[:on|off]|AVC444[:on|off]]\n"
    assert cl.STRICT_HELP not in older
