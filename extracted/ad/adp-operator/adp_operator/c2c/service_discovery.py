import socket
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Optional

from adp_operator.c2c.config import SERVICE_BASE_PORT, SERVICE_PORT_RANGE
from adp_operator.c2c.protocol import (
    C2C_HANDSHAKE_VERSION,
    client_handshake,
    read_json_response,
    send_json,
)


def _probe_port(
    host: str,
    port: int,
    timeout: float,
) -> Optional[dict[str, Any]]:
    try:
        with socket.create_connection((host, port), timeout=timeout) as connection:
            client_handshake(
                connection,
                uuid.uuid4().hex,
                timeout,
            )
            connection.settimeout(timeout)
            send_json(connection, {"type": "identify"})
            response = read_json_response(connection, limit=64 * 1024)
    except (OSError, UnicodeDecodeError, ValueError):
        return None

    if (
        response.get("type") != "identify_ack"
        or response.get("service") != "adp_operator"
        or response.get("protocol") != f"c2c-v{C2C_HANDSHAKE_VERSION}"
    ):
        return None
    return response


def find_adp_operator_service(
    host: str = "127.0.0.1",
    timeout: float = 0.2,
) -> tuple[str, int, dict[str, Any]]:
    ports = range(SERVICE_BASE_PORT, SERVICE_BASE_PORT + SERVICE_PORT_RANGE)
    matches = []
    with ThreadPoolExecutor(max_workers=64) as executor:
        probes = {
            executor.submit(_probe_port, host, port, timeout): port
            for port in ports
        }
        for probe, port in probes.items():
            response = probe.result()
            if response is not None:
                matches.append((host, port, response))

    if not matches:
        raise ConnectionError(
            f"在 {host}:{SERVICE_BASE_PORT}-{SERVICE_BASE_PORT + SERVICE_PORT_RANGE - 1} "
            "未发现 adp_operator 服务"
        )
    return min(matches, key=lambda item: item[1])
