""""GFX off" in the window reaches the server as a client without the graphics pipeline.

The window sends "-gfx" for it. A FreeRDP client that reads a minus as off (the kit's,
since 20261206.6) then leaves RNS_UD_CS_SUPPORT_DYNVC_GFX_PROTOCOL out of the core data
it sends in MCS Connect Initial ([MS-RDPBCGR] 2.2.1.3.2), so no server can open GFX.
An older client read "-gfx" as /gfx, GFX on. A listener on 127.0.0.1 plays the server
up to that PDU (standard RDP security: the PDU is not encrypted), reads the flag and
hangs up; the session is then stopped from the window. Skipped when no client is
installed or its /help has no "/gfx:off" (a distribution's FreeRDP: it cannot turn GFX
off at all).
"""

import socket
import struct
import threading

import pytest

from rdp_kit_client import app
from helpers import button, click, entry_for, log_text, pump, type_into

GFX_FLAG = 0x0100  # RNS_UD_CS_SUPPORT_DYNVC_GFX_PROTOCOL


@pytest.fixture
def gfx_off_client(home):
    clients = app.find_clients()
    if not clients or (app.client_major_version(clients[0]) or 0) < 3:
        pytest.skip("no FreeRDP 3 SDL client installed")
    if "/gfx:off" not in (app.client_help(clients[0]) or ""):
        pytest.skip(f"{clients[0]} cannot turn GFX off (no /gfx:off in its /help)")
    return clients[0]


def read_tpkt(conn: socket.socket) -> bytes:
    def exactly(n: int) -> bytes:
        data = b""
        while len(data) < n:
            chunk = conn.recv(n - len(data))
            if not chunk:
                raise ConnectionError("the client hung up")
            data += chunk
        return data

    head = exactly(4)
    return exactly(struct.unpack(">H", head[2:4])[0] - 4)


def early_capability_flags(pdu: bytes) -> int | None:
    """earlyCapabilityFlags of the client core data (CS_CORE, 0xC001), 144 bytes into it."""
    i = pdu.find(b"\x01\xc0")
    while i >= 0:
        if pdu[i + 6:i + 8] == b"\x08\x00":  # its version, 0x0008000x
            return struct.unpack("<H", pdu[i + 144:i + 146])[0]
        i = pdu.find(b"\x01\xc0", i + 1)
    return None


def fake_server(srv: socket.socket, found: list) -> None:
    conn, _ = srv.accept()
    with conn:
        conn.settimeout(30)
        read_tpkt(conn)  # X.224 Connection Request
        # X.224 Connection Confirm with RDP_NEG_RSP: standard RDP security (PROTOCOL_RDP)
        confirm = bytes([14, 0xD0, 0, 0, 0x12, 0x34, 0]) + struct.pack("<BBHI", 2, 0, 8, 0)
        conn.sendall(struct.pack(">BBH", 3, 0, 4 + len(confirm)) + confirm)
        found.append(early_capability_flags(read_tpkt(conn)))  # MCS Connect Initial


@pytest.mark.parametrize("gfx, offered", [("off", False), ("(default)", True)])
def test_gfx_choice_reaches_the_server(make_ui, gfx_off_client, gfx, offered):
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    found: list = []
    server = threading.Thread(target=fake_server, args=(srv, found), daemon=True)
    server.start()
    try:
        ui = make_ui()
        type_into(ui, entry_for(ui, ui.vars["host"]), "127.0.0.1")
        type_into(ui, entry_for(ui, ui.vars["port"]), str(srv.getsockname()[1]))
        type_into(ui, entry_for(ui, ui.vars["user"]), "alice")
        type_into(ui, entry_for(ui, ui.password), "s3cret!")
        ui.vars["gfx"].set(gfx)
        click(ui, button(ui, "Connect"))
        # the server's view is all this needs: the SDL client then shows its error and waits
        pump(ui, lambda: not server.is_alive(), timeout=60)
        log = log_text(ui)
        print(log)
        for session in list(ui.sessions):
            session.stop()
        pump(ui, lambda: "exited with code" in log_text(ui), timeout=30)
    finally:
        srv.close()
    started = log.split("started:", 1)[1].split("\n", 1)[0]
    assert ("-gfx" in started.split()) == (gfx == "off"), started
    assert found and found[0] is not None, "no client core data seen"
    assert bool(found[0] & GFX_FLAG) == offered, hex(found[0])
