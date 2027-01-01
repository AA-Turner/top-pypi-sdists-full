"""SQL Mantle event broker builtin."""

from __future__ import annotations

import contextlib
import json
import logging
from typing import Any, Generator, Optional

from sqlalchemy import Column, String
from sqlalchemy import Text as SqlAlchemyText
from sqlalchemy.orm import Session

from rasa.api._event_id_width import warn_if_event_ids_are_32_bit
from rasa.api._sql_types import EVENT_ID_TYPE
from rasa.api.brokers._conversation_key import ConversationKeyMixin
from rasa.api.brokers._sql import build_db_url
from rasa.api.brokers.v1.base import EventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings

logger = logging.getLogger(__name__)


class SQLEventBroker(ConversationKeyMixin, EventBroker):
    """Save events into an SQL database.

    All events will be stored in a table called `events`.
    """

    from sqlalchemy.orm import DeclarativeBase

    class Base(DeclarativeBase):
        """Declarative base for SQL event broker ORM models."""

    class SQLBrokerEvent(Base):
        """ORM which represents a row in the `events` table."""

        __tablename__ = "events"
        id = Column(EVENT_ID_TYPE, primary_key=True)
        sender_id = Column(String(255))
        data = Column(SqlAlchemyText)

    def __init__(self) -> None:
        """Create an unconnected SQL event broker."""
        super().__init__()

    async def connect(self, settings: EventBrokerSettings) -> None:
        """Configure the SQL connection from Mantle settings."""
        params = dict(settings.params)
        host = params.pop("url", params.pop("host", None))
        self._configure(host=host, **params)

    @contextlib.contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of operations."""
        session = self.sessionmaker()
        try:
            yield session
        finally:
            session.close()

    def publish(self, event: dict[str, Any]) -> None:
        """Publishes a json-formatted Rasa Core event into an event queue."""
        with self.session_scope() as session:
            session.add(
                self.SQLBrokerEvent(
                    sender_id=event.get(self.conversation_key_name()),
                    data=json.dumps(event),
                )
            )
            session.commit()

    async def close(self) -> None:
        """Release pooled database connections."""
        if hasattr(self, "engine"):
            self.engine.dispose()

    def _configure(
        self,
        dialect: str = "sqlite",
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: str = "events.db",
        username: Optional[str] = None,
        password: Optional[str] = None,
        **_: Any,
    ) -> None:
        """Initializes `SQLBrokerEvent`."""
        import sqlalchemy.orm

        engine_url = build_db_url(dialect, host, port, db, username, password)

        masked_url = sqlalchemy.engine.make_url(engine_url).render_as_string(
            hide_password=True
        )
        logger.debug(f"SQLEventBroker: Connecting to database: '{masked_url}'.")

        self.engine = sqlalchemy.create_engine(engine_url)
        self.Base.metadata.create_all(self.engine)
        warn_if_event_ids_are_32_bit(self.engine, component="sql_event_broker")
        self.sessionmaker = sqlalchemy.orm.sessionmaker(bind=self.engine)
