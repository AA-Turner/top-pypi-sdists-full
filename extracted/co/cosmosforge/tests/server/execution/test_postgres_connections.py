"""Trial retry reservations do not retain idle PostgreSQL connections."""
from contextlib import contextmanager

import pytest
import psycopg

from cosmosforge.server.queue import postgres_connections as connections


def test_short_connection_retries_acquisition_and_closes(monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_DATABASE_URL", "test")
    monkeypatch.setenv("COSMOSFORGE_PG_SHORT_CONNECTIONS", "1")
    events = []
    @contextmanager
    def database():
        events.append("enter")
        try:
            yield "database"
        finally:
            events.append("close")
    def connect(*args, **kwargs):
        events.append("connect")
        if events == ["connect"]:
            raise psycopg.OperationalError("too many clients")
        return database()
    monkeypatch.setattr(connections.psycopg, "connect", connect)
    monkeypatch.setattr(connections.time, "sleep", lambda _: None)
    monkeypatch.setattr(connections, "ConnectionPool", lambda *a, **k: pytest.fail("pooled trial"))
    with connections.connect() as db:
        assert db == "database"
    assert events == ["connect", "connect", "enter", "close"]


def test_transaction_failure_is_not_replayed(monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_DATABASE_URL", "test")
    monkeypatch.setenv("COSMOSFORGE_PG_SHORT_CONNECTIONS", "1")
    calls = []
    @contextmanager
    def connect(*args, **kwargs):
        calls.append(1)
        yield object()
    monkeypatch.setattr(connections.psycopg, "connect", connect)
    with pytest.raises(psycopg.OperationalError, match="commit unknown"):
        with connections.connect():
            raise psycopg.OperationalError("commit unknown")
    assert calls == [1]
