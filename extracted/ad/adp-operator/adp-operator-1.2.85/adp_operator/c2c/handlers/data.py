import logging
import socket
from typing import Any



def handle_data(connection: socket.socket, address: tuple[str, int], message: dict[str, Any]) -> None:
    payload = message.get("payload", "")
    logging.info("[数据] 来自 %s: %s", address[0], str(payload)[:80])
    connection.sendall(b'{"status":"ok"}')

