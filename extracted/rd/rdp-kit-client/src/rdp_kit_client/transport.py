"""How to reach the server: one choice, four values (the owner, 2026-12-13: "a force mode that
quic only / tcp+udp / tcp only, easy debug and easy understand it").

| Mode    | What the client does                                        | If it can't            |
|---------|-------------------------------------------------------------|------------------------|
| auto    | QUIC first; no answer in 5 s: TCP (+ RDP-UDP when offered)   | says why, goes on TCP  |
| quic    | QUIC only                                                   | ends, with the reason  |
| tcp+udp | TCP with the RDP-UDP side channel, never QUIC               | ends, with the reason  |
| tcp     | TCP only: no QUIC, no UDP                                   | -                      |

The client is told exactly /transport:<mode> and nothing else about the transport (the
owner's rule of 2026-12-12: pass what we choose, never "off" flags). FreeRDP keeps the mode or
ends the connection with the reason, never changing it quietly; it refuses a /quic or a
/multitransport that contradicts it, so the extra arguments can't undo the choice silently
either. The client says what it got in one log line per connect (libfreerdp/core/transport.c):

    transport: asked quic, got QUIC (UDP 192.0.2.5:3387, BBRv3) (forced)
    transport: asked auto, got TCP (auto: QUIC got no answer at 192.0.2.5:3387 in 5.0 s)
    transport: asked tcp+udp, refused: TCP + RDP-UDP: the server at ... offers no RDP-UDP ...

A client from before /transport (its /help does not name it) gets nothing for auto, i.e. its
own default, said in the log; any other mode is refused at Connect with words, never sent to
a client that would stop on it nor dropped.
"""

import re

AUTO, QUIC, TCP_UDP, TCP = "auto", "quic", "tcp+udp", "tcp"
MODES = (AUTO, QUIC, TCP_UDP, TCP)
DEFAULT = AUTO
# the list shows these, translated; the form and the saved file keep the mode itself
LABELS = {AUTO: "Auto", QUIC: "QUIC only", TCP_UDP: "TCP + UDP", TCP: "TCP only"}
ARG = "/transport:"  # also what the client's /help names when it knows the option
# a line that is cut ends the connection, with every transport (over RDP-UDP a dead UDP path is
# enough: the channels on it have no way back to TCP, [MS-RDPEDYC] Soft-Sync); the client comes
# back by itself and the desktop stays. Not about the transport itself: -auto-reconnect in the
# extra arguments, which come last, turns it off.
RECONNECT_ARG = "+auto-reconnect"
QUIC_BUILT = "WITH_QUIC=ON"
UDP_BUILT = "WITH_RDPEUDP=ON"
# a before command that runs ssh (the "Fill in: SSH tunnel" one, an ssh -L of your own)
SSH_COMMAND = re.compile(r"(?:^|[\s;&|(/\\\"'])ssh(?:\.exe)?(?=\s|$|[\"'])", re.IGNORECASE)
GOT = re.compile(r"transport: asked (\S+), got (.+?)\s*$")
REFUSED = re.compile(r"transport: asked (\S+), refused: (.+?)\s*$")


def of_saved(v: dict) -> str:
    """The mode of a saved connection. Saved before the choice existed, it had two ticks:
    "Use QUIC when the server offers it" and "Use UDP when the server offers it". Either
    ticked is Auto: QUIC first and TCP when it gives no answer, with RDP-UDP when the server
    offers it, which is what a ticked QUIC box did, and what a ticked UDP box did after the
    QUIC try; never TCP + UDP, which ends a connection to a server without UDP where the UDP
    box went on over TCP. Neither ticked is TCP only: that is what the client was told then
    (/multitransport:tcp-only, no /quic), so nothing changes for it until the user chooses;
    so is one saved before the ticks existed (the kit's clients were TCP unless told).
    A mode this version does not know (a newer one's) is Auto, the default."""
    mode = v.get("transport")
    if mode is None:
        return AUTO if v.get("udp") or v.get("quic") else TCP
    return mode if mode in MODES else DEFAULT


def old_ticks(v: dict) -> str | None:
    """Which of the two old ticks a connection had, saved before Transport: "udp", "quic",
    "both" or "none" (of_saved's mode for it is said once, never changed silently); None for
    one saved with a Transport."""
    if "transport" in v:
        return None
    udp, quic = bool(v.get("udp")), bool(v.get("quic"))
    return "both" if udp and quic else "udp" if udp else "quic" if quic else "none"


def args(mode: str, knows: bool) -> list[str]:
    """What the client gets for a mode: /transport:<mode> and +auto-reconnect, the same for all
    four. knows: False for a client whose /help does not name /transport, which then gets
    nothing (only ever for auto: Connect refuses the others)."""
    if not knows:
        return []
    return [ARG + mode, RECONNECT_ARG]


def built(buildconfig: str | None, flag: str) -> bool | None:
    """Whether a /buildconfig lists flag (QUIC_BUILT, UDP_BUILT); None when there is none."""
    return None if buildconfig is None else flag in buildconfig.split()


def through(v: dict) -> str | None:
    """"SSH" or "a proxy" when the connection goes through one (QUIC and RDP-UDP go to the
    server directly, so neither goes through it), None when it is direct, or goes through a hub:
    that way is made by our helper, and neither the proxy nor a tunnel carries it."""
    if v.get("hub_id"):
        return None
    if SSH_COMMAND.search(v.get("pre", "")):
        return "SSH"
    if v.get("proxy", "").strip():
        return "proxy"
    return None


def said(line: str) -> tuple[str, str, bool] | None:
    """What a client log line says of the transport, as (mode asked, what it got or why it
    was refused, refused). None for any other line."""
    if m := GOT.search(line):
        return m[1], m[2], False
    if m := REFUSED.search(line):
        return m[1], m[2], True
    return None


def short(name: str) -> str:
    """The transport's name without its brackets, for the Running list: "QUIC", "TCP + RDP-UDP",
    "TCP"."""
    return name.split(" (", 1)[0].strip() or name
