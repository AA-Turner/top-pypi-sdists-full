"""A database that refuses the cached connection string (password reset) gets one fresh fetch (PRO-5462)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from xpander_sdk.models.frameworks import Framework
from xpander_sdk.modules.agents.sub_modules import agent as agent_module
from xpander_sdk.modules.agents.sub_modules.agent import Agent
from xpander_sdk.utils.db import engine_registry
from xpander_sdk.utils.db.engine_registry import discard_engine, is_db_auth_error

OLD_URI = "postgresql://u:old@host/db"
NEW_URI = "postgresql://u:new@host/db"


def _fake_self(uris):
    calls = {"n": 0}

    async def aget_connection_string():
        uri = uris[min(calls["n"], len(uris) - 1)]
        calls["n"] += 1
        return SimpleNamespace(connection_uri=SimpleNamespace(uri=uri))

    fake = SimpleNamespace(
        id="agent-1",
        framework=Framework.Agno,
        agno_settings=SimpleNamespace(session_storage=True),
        aget_connection_string=aget_connection_string,
        _connection_string="cached",
    )
    return fake, calls


def _agno(async_cls, sync_cls):
    return patch.dict("sys.modules", {"agno.db.postgres": SimpleNamespace(AsyncPostgresDb=async_cls, PostgresDb=sync_cls)})


@pytest.mark.asyncio
async def test_refused_login_drops_the_cache_and_refetches_once():
    fake, calls = _fake_self([OLD_URI, NEW_URI])
    old_engine, new_engine = MagicMock(name="old"), MagicMock(name="new")
    db_cls = MagicMock(name="AsyncPostgresDb")
    with patch("xpander_sdk.utils.db.get_or_create_engine", side_effect=[old_engine, new_engine]) as get_engine, \
         patch.object(agent_module, "_db_refuses_login", AsyncMock(side_effect=[True])) as probe, \
         patch("xpander_sdk.utils.db.discard_engine") as discard, _agno(db_cls, MagicMock()):
        await Agent.aget_db(fake, async_db=True)

    assert calls["n"] == 2                                   # asked the platform once more
    assert fake._connection_string is None                   # the per-Agent cache was dropped
    discard.assert_called_once_with("postgresql+psycopg_async://u:old@host/db", async_engine=True)
    assert [c.args[0] for c in get_engine.call_args_list] == [
        "postgresql+psycopg_async://u:old@host/db", "postgresql+psycopg_async://u:new@host/db"]
    assert probe.await_count == 1                            # the second string is not probed again
    assert db_cls.call_args.kwargs["db_engine"] is new_engine


@pytest.mark.asyncio
async def test_a_working_login_fetches_once():
    fake, calls = _fake_self([OLD_URI])
    engine, db_cls = MagicMock(name="engine"), MagicMock(name="PostgresDb")
    with patch("xpander_sdk.utils.db.get_or_create_engine", return_value=engine), \
         patch.object(agent_module, "_db_refuses_login", AsyncMock(return_value=False)), \
         patch("xpander_sdk.utils.db.discard_engine") as discard, _agno(MagicMock(), db_cls):
        await Agent.aget_db(fake, async_db=False)
    assert calls["n"] == 1
    discard.assert_not_called()
    assert db_cls.call_args.kwargs["db_engine"] is engine


@pytest.mark.asyncio
async def test_other_db_errors_keep_the_old_behaviour():
    fake, calls = _fake_self([OLD_URI])
    engine = MagicMock(name="engine")
    engine.connect.side_effect = RuntimeError("connection timed out")
    db_cls = MagicMock(name="PostgresDb")
    with patch("xpander_sdk.utils.db.get_or_create_engine", return_value=engine), \
         patch("xpander_sdk.utils.db.discard_engine") as discard, _agno(MagicMock(), db_cls):
        await Agent.aget_db(fake, async_db=False)
    assert calls["n"] == 1
    discard.assert_not_called()
    assert db_cls.call_args.kwargs["db_engine"] is engine


@pytest.mark.asyncio
async def test_the_probe_sees_a_refused_login_through_sqlalchemy():
    engine = MagicMock(name="engine")
    orig = Exception('FATAL:  password authentication failed for user "xpander"')
    orig.sqlstate = "28P01"
    wrapped = Exception("(psycopg.OperationalError) connection failed")
    wrapped.orig = orig
    engine.connect.side_effect = wrapped
    assert await agent_module._db_refuses_login(engine, async_db=False) is True


@pytest.mark.parametrize("exc, expected", [
    (SimpleNamespace(sqlstate="28P01"), True),
    (SimpleNamespace(sqlstate="28000"), True),
    (SimpleNamespace(pgcode="28P01"), True),
    (SimpleNamespace(diag=SimpleNamespace(sqlstate="28P01")), True),
    (Exception('FATAL: password authentication failed for user "x"'), True),
    (Exception("server closed the connection unexpectedly"), False),
    (SimpleNamespace(sqlstate="57P01"), False),
])
def test_is_db_auth_error(exc, expected):
    if isinstance(exc, SimpleNamespace):
        err = Exception("wrapped"); err.orig = exc
        exc = err
    assert is_db_auth_error(exc) is expected


def test_auth_error_found_through_the_cause_chain():
    inner = Exception("password authentication failed for user x")
    try:
        try:
            raise inner
        except Exception as e:
            raise RuntimeError("outer") from e
    except RuntimeError as outer:
        assert is_db_auth_error(outer) is True


def test_discard_engine_removes_and_disposes():
    engine = MagicMock(name="engine")
    key = ("postgresql+psycopg://u:old@host/db", False)
    engine_registry._engines[key] = engine
    try:
        discard_engine(key[0], async_engine=False)
        assert key not in engine_registry._engines
        engine.dispose.assert_called_once()
        discard_engine(key[0], async_engine=False)           # nothing left: no error
    finally:
        engine_registry._engines.pop(key, None)


def test_forget_connection_string_invalidates_the_backend_cache():
    configuration = MagicMock()
    fake = SimpleNamespace(id="agent-1", configuration=configuration, _connection_string="cached")
    with patch.object(agent_module, "scope_token", return_value="tok"), \
         patch.object(agent_module.backend_config_cache, "invalidate") as invalidate:
        agent_module._forget_connection_string(fake)
    assert fake._connection_string is None
    invalidate.assert_called_once_with("agent_db:tok:agent-1")
