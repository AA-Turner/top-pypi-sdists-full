"""File Mantle event broker builtin."""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

from rasa.api.brokers.v1.base import EventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings

logger = logging.getLogger(__name__)


class FileEventBroker(EventBroker):
    """Log events to a file in json format.

    There will be one event per line and each event is stored as json.
    """

    DEFAULT_LOG_FILE_NAME = "rasa_event.log"

    def __init__(self) -> None:
        """Create an unconnected file event broker."""
        super().__init__()
        self.path: str = self.DEFAULT_LOG_FILE_NAME
        self.event_logger: logging.Logger | None = None

    async def connect(self, settings: EventBrokerSettings) -> None:
        """Configure the log file from Mantle settings."""
        params = dict(settings.params)
        self._configure(path=params.get("path"))

    def publish(self, event: dict[str, Any]) -> None:
        """Write event to file."""
        if self.event_logger is None:
            raise RuntimeError("FileEventBroker.connect must be called before publish.")
        self.event_logger.info(json.dumps(event))
        self.event_logger.handlers[0].flush()

    async def close(self) -> None:
        """Close this broker's file handlers."""
        if self.event_logger is None:
            return
        for handler in list(self.event_logger.handlers):
            self.event_logger.removeHandler(handler)
            handler.close()
        logging.Logger.manager.loggerDict.pop(self.event_logger.name, None)
        self.event_logger = None

    def _configure(self, path: Optional[str] = None) -> None:
        self.path = path or self.DEFAULT_LOG_FILE_NAME
        self.event_logger = self._event_logger()

    def _event_logger(self) -> logging.Logger:
        """Instantiate the file logger."""
        logger_file = self.path
        query_logger = logging.getLogger(f"event-logger.{id(self)}")
        query_logger.setLevel(logging.INFO)
        for existing_handler in list(query_logger.handlers):
            query_logger.removeHandler(existing_handler)
            existing_handler.close()
        handler = logging.FileHandler(logger_file)
        handler.setFormatter(logging.Formatter("%(message)s"))
        query_logger.propagate = False
        query_logger.addHandler(handler)

        logger.info(f"Logging events to '{logger_file}'.")

        return query_logger
