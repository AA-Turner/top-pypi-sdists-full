from __future__ import annotations

import threading
import socket
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class RunMessage:
    message: dict[str, Any]
    send_event: Callable[[dict[str, Any]], None]
    done: threading.Event = field(default_factory=threading.Event)
    cancelled: threading.Event = field(default_factory=threading.Event)
    connection: socket.socket | None = None
    operator_class: type | None = None
    run_handler: Callable | None = None
