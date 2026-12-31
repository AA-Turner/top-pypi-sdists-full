"""Entra ID の認証で、プールが後から張る接続にも有効なトークンを使うこと。"""
from datetime import datetime, timedelta, timezone

import pytest

asyncpg = pytest.importorskip("asyncpg")

from agenticstar_platform.db.config import AzureADConfig, PostgreSQLConfig  # noqa: E402
from agenticstar_platform.db.manager import PostgreSQLManager  # noqa: E402


async def test_pool_gets_a_function_that_returns_the_current_token(monkeypatch):
    seen = {}

    async def _create_pool(**kwargs):
        seen.update(kwargs)

    monkeypatch.setattr(asyncpg, "create_pool", _create_pool)
    manager = PostgreSQLManager(PostgreSQLConfig(host="h", database="d", use_azure_ad=True,
                                                 azure_ad=AzureADConfig(tenant_id="t", client_id="c", client_secret="s")))
    tokens = iter(["first", "second"])

    async def _token():
        return next(tokens)

    monkeypatch.setattr(manager, "_get_azure_ad_token", _token)
    await manager.initialize()
    assert await seen["password"]() == "second"
