"""Transport: one choice, four values; the client gets exactly /transport:<mode> (no display)."""

import pytest

from rdp_kit_client import app, transport
from rdp_kit_client.app import build_args


def about_transport(args):
    """Every argument that says something of the transport."""
    return [a for a in args if a.startswith(("/transport", "/quic", "/multitransport", "/udp"))]


def test_auto_is_the_default():
    assert app.FIELDS["transport"] == transport.AUTO == "auto"
    assert "udp" not in app.FIELDS and "quic" not in app.FIELDS
    assert transport.MODES == ("auto", "quic", "tcp+udp", "tcp")


@pytest.mark.parametrize("mode", transport.MODES)
def test_each_mode_is_sent_as_it_is_and_nothing_else(mode):
    """Exactly /transport:<mode>: no /quic, no /multitransport, never an "off" flag."""
    args = build_args({"host": "h", "transport": mode}, "")
    assert about_transport(args) == [f"/transport:{mode}"]
    assert not any(":off" in a or a.startswith("-") for a in about_transport(args))


@pytest.mark.parametrize("mode", transport.MODES)
def test_every_mode_reconnects(mode):
    """A line that is cut ends the connection; the client comes back by itself, whatever the
    transport. -auto-reconnect in the extra arguments still comes after it."""
    args = build_args({"host": "h", "transport": mode}, "")
    assert args.count("+auto-reconnect") == 1
    assert args.index("+auto-reconnect") == args.index(f"/transport:{mode}") + 1
    off = build_args({"host": "h", "transport": mode, "extra": "-auto-reconnect"}, "")
    assert off.index("-auto-reconnect") > off.index("+auto-reconnect")


def test_a_client_from_before_transport_gets_nothing():
    """Only Auto reaches such a client (Connect refuses the others): its own choice."""
    assert about_transport(build_args({"host": "h"}, "", transport_known=False)) == []
    assert "+auto-reconnect" not in build_args({"host": "h"}, "", transport_known=False)


@pytest.mark.parametrize("saved, mode", [
    ({"quic": True, "udp": False}, "auto"),   # what the QUIC box did: QUIC first, then TCP
    ({"quic": False, "udp": True}, "auto"),   # UDP when offered, else TCP: never refused
    ({"quic": True, "udp": True}, "auto"),
    ({"quic": False, "udp": False}, "tcp"),   # what the client was told: tcp-only, no /quic
    ({"udp": False}, "tcp"),                  # saved before the QUIC box
    ({"host": "h"}, "tcp"),                   # saved before either box
    ({"transport": "quic", "udp": True}, "quic"),  # the choice wins over a leftover tick
    ({"transport": "tcp+udp"}, "tcp+udp"),
    ({"transport": "warp"}, "auto"),          # a newer version's mode: the default
])
def test_an_earlier_versions_ticks_become_a_mode(saved, mode):
    assert transport.of_saved(saved) == mode


@pytest.mark.parametrize("v, via", [
    ({}, None),
    ({"pre": "ssh -N -D 127.0.0.1:%L -o ExitOnForwardFailure=yes -o BatchMode=yes me@jump",
      "proxy": "socks5://127.0.0.1:%L"}, "SSH"),  # what "Fill in: SSH tunnel" writes
    ({"pre": "ssh -N -L 13389:rdp.lan:3389 jump"}, "SSH"),  # a tunnel of one's own
    ({"pre": "/usr/bin/ssh -N -L 13389:rdp.lan:3389 jump"}, "SSH"),
    ({"pre": "C:\\Windows\\System32\\OpenSSH\\ssh.exe -N -L 13389:rdp.lan:3389 jump"}, "SSH"),
    ({"pre": "wg-quick up lab; sleep 1"}, None),  # a VPN: direct, QUIC can pass
    ({"pre": "sshuttle -r jump 0/0"}, None),  # not ssh itself
    ({"proxy": "http://proxy.lan:3128"}, "proxy"),
    ({"proxy": "   "}, None),
])
def test_ssh_or_a_proxy_on_the_way(v, via):
    assert transport.through(v) == via


@pytest.mark.parametrize("mode, refused", [
    ("auto", False), ("tcp", False), ("quic", True), ("tcp+udp", True)])
def test_quic_only_and_tcp_udp_are_refused_through_ssh(mode, refused):
    """QUIC and RDP-UDP go to the server directly: through SSH or a proxy those two can't
    connect, and Connect says so (needs no client). Auto and TCP only go through."""
    for v, way in (({"pre": "ssh -N -L 13389:rdp.lan:3389 jump"}, "SSH"),
                   ({"proxy": "http://proxy.lan:3128"}, "a proxy")):
        said = app.transport_route_problem({**v, "transport": mode})
        if not refused:
            assert said is None
        else:
            label = transport.LABELS[mode]
            assert said == (f"{label} needs a direct connection; this one goes through {way}. "
                            "Choose Auto or TCP only.")


@pytest.mark.parametrize("mode, knows, quic, udp, refused", [
    ("auto", True, None, None, None),
    ("auto", False, False, False, None),   # an old client: its own choice, said in the log
    ("tcp", False, None, None, "too old"),
    ("quic", False, True, True, "too old"),
    ("quic", True, False, True, "without QUIC"),
    ("quic", True, None, None, None),      # can't be told: tried, the client refuses with words
    ("quic", True, True, False, None),
    ("tcp+udp", True, True, False, "without UDP"),
    ("tcp+udp", True, False, True, None),
    ("tcp", True, False, False, None),
])
def test_what_a_client_can_keep(mode, knows, quic, udp, refused):
    said = app.transport_client_problem(mode, knows, quic, udp)
    if refused is None:
        assert said is None
    else:
        assert refused in said


@pytest.mark.parametrize("line, said", [
    ("[09:15:51:123] [INFO][com.freerdp.core.transport] - [transport_connect_layer]: transport: "
     "asked quic, got QUIC (UDP 192.0.2.5:3387, BBRv3) (forced)",
     ("quic", "QUIC (UDP 192.0.2.5:3387, BBRv3) (forced)", False)),
    ("[INFO][com.freerdp.core.transport] - transport: asked auto, got TCP (auto: QUIC got no "
     "answer at 192.0.2.5:3387 in 5.0 s)",
     ("auto", "TCP (auto: QUIC got no answer at 192.0.2.5:3387 in 5.0 s)", False)),
    ("[INFO][com.freerdp.core.transport] - transport: asked tcp+udp, got TCP (forced; RDP-UDP "
     "not up yet)", ("tcp+udp", "TCP (forced; RDP-UDP not up yet)", False)),
    ("[ERROR][com.freerdp.core.transport] - transport: asked quic, refused: QUIC only: no answer "
     "from 192.0.2.5:3387 over UDP in 5.0 s (is UDP 3387 open/forwarded?)",
     ("quic", "QUIC only: no answer from 192.0.2.5:3387 over UDP in 5.0 s (is UDP 3387 "
              "open/forwarded?)", True)),
    ("[INFO][com.freerdp.core.quic] - [quic_client_connect]: QUIC: no answer from 192.0.2.5:3387",
     None),
    ("[INFO][com.freerdp.codec.av1] - [av1_init]: AV1 decoder: dav1d (software)", None),
])
def test_what_the_client_got_is_read_from_its_line(line, said):
    assert transport.said(line) == said


@pytest.mark.parametrize("name, short", [
    ("QUIC (UDP 192.0.2.5:3387, BBRv3) (forced)", "QUIC"),
    ("TCP + RDP-UDP (UDP 192.0.2.5:3389) (forced)", "TCP + RDP-UDP"),
    ("TCP (auto: QUIC got no answer at 192.0.2.5:3387 in 5.0 s)", "TCP"),
    ("TCP", "TCP"),
])
def test_the_running_list_shows_the_short_name(name, short):
    assert transport.short(name) == short


@pytest.mark.parametrize("said, flag, has", [
    ("Build configuration: WITH_GFX_AV1=ON WITH_RDPEUDP=ON WITH_QUIC=ON", transport.QUIC_BUILT, True),
    ("Build configuration: WITH_GFX_AV1=ON WITH_QUIC=OFF", transport.QUIC_BUILT, False),
    ("Build configuration: WITH_RDPEUDP=ON WITH_RDPEUDP_DEFAULT=OFF", transport.QUIC_BUILT, False),
    ("Build configuration: WITH_RDPEUDP=ON WITH_RDPEUDP_SERVER=ON", transport.UDP_BUILT, True),
    ("Build configuration: WITH_RDPEUDP_SERVER=ON", transport.UDP_BUILT, False),  # the server's
    ("Build configuration: WITH_GFX_AV1=ON", transport.UDP_BUILT, False),  # the Windows client
    (None, transport.QUIC_BUILT, None),  # no answer
])
def test_the_build_is_read_from_buildconfig(said, flag, has):
    assert transport.built(said, flag) is has


@pytest.mark.parametrize("saved, was", [
    ({"udp": True, "quic": False}, "udp"), ({"udp": False, "quic": True}, "quic"),
    ({"udp": True, "quic": True}, "both"), ({"udp": False, "quic": False}, "none"),
    ({"host": "h"}, "none"),  # saved before either tick
    ({"transport": "auto", "udp": True}, None),  # saved with a Transport: nothing to say
])
def test_which_old_ticks_a_connection_had(saved, was):
    assert transport.old_ticks(saved) == was
