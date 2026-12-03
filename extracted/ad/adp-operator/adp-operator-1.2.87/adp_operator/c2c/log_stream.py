import logging
import threading
from collections.abc import Callable
from typing import Any


class SocketLogHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self._senders: dict[int, Callable[[dict[str, Any]], None]] = {}
        self._senders_lock = threading.Lock()

    def register(self, send_event: Callable[[dict[str, Any]], None]) -> None:
        with self._senders_lock:
            self._senders[threading.get_ident()] = send_event

    def unregister(self) -> None:
        with self._senders_lock:
            self._senders.pop(threading.get_ident(), None)

    def emit(self, record: logging.LogRecord) -> None:
        with self._senders_lock:
            send_event = self._senders.get(record.thread)
        if send_event is None:
            return
        if getattr(record, "_c2c_stream_handler", None) is self:
            return
        record._c2c_stream_handler = self
        try:
            send_event(
                {
                    "type": "log",
                    "level": record.levelname,
                    "logger": record.name,
                    "timestamp": record.created,
                    "message": record.getMessage(),
                }
            )
        except OSError:
            pass


_socket_handler = SocketLogHandler()
_socket_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
_attach_lock = threading.Lock()


def attach_socket_log_handler(
    send_event: Callable[[dict[str, Any]], None],
) -> tuple[SocketLogHandler, list[logging.Logger]]:
    targets = [logging.getLogger()]
    for candidate in logging.Logger.manager.loggerDict.values():
        if isinstance(candidate, logging.Logger) and not candidate.propagate and candidate not in targets:
            targets.append(candidate)
    with _attach_lock:
        for target in targets:
            if _socket_handler not in target.handlers:
                target.addHandler(_socket_handler)
        _socket_handler.register(send_event)
    return _socket_handler, targets


def detach_socket_log_handler(
    handler: SocketLogHandler,
    targets: list[logging.Logger],
) -> None:
    handler.unregister()

