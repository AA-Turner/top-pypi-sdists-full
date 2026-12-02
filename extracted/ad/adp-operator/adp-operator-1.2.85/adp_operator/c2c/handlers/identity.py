import socket
from typing import Optional

from adp_operator.c2c.operator_executor import OperatorExecutor
from adp_operator.c2c.protocol import C2C_HANDSHAKE_VERSION, send_json


def handle_identify(
    connection: socket.socket,
    node_id: str,
    executor: Optional[OperatorExecutor],
    instance_id: Optional[str] = None,
) -> None:
    local_operator = executor.operator_name if executor else None
    send_json(
        connection,
        {
            "type": "identify_ack",
            "service": "adp-operator",
            "protocol": f"c2c-v{C2C_HANDSHAKE_VERSION}",
            "node_id": node_id,
            "instance_id": instance_id,
            "operator_name": local_operator,
        },
    )
