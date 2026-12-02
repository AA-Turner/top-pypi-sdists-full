"""完了の知らせ（/webhook/notify）に付ける実行ごとのトークンの検証 (#2652)。

create_marketplace_handler は token_provider を省略すると env ASTER_NOTIFY_TOKEN を読み、
値があれば Webhook に Authorization: Bearer <値> を付ける。env が無い・空なら付けない。
token_provider を明示したらそちらだけを使う。実 aiohttp サーバーで受信したヘッダーで確かめる。
"""

from typing import Callable, Dict, List, Optional

import pytest

from agenticstar_platform.events import EventType, StreamingEvent
from agenticstar_platform.events.handlers import (
    NOTIFY_TOKEN_ENV,
    WebhookEventHandler,
    create_marketplace_handler,
)

aiohttp = pytest.importorskip("aiohttp")
from aiohttp import web  # noqa: E402


async def _received_headers(
    token_provider: Optional[Callable[[], Optional[str]]] = None,
) -> List[Dict[str, str]]:
    """実 HTTP サーバーを起動し、create_marketplace_handler の Webhook から 1 件送って受信ヘッダーを返す"""
    received: List[Dict[str, str]] = []

    async def notify(request):
        received.append(dict(request.headers))
        return web.json_response({"ok": True})

    app = web.Application()
    app.router.add_post("/webhook/notify", notify)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]

    try:
        composite = create_marketplace_handler(
            data_access=object(),  # DB ハンドラーは使わない（Webhook だけを駆動する）
            webhook_url=f"http://127.0.0.1:{port}/webhook/notify",
            user_id="user-1",
            conversation_id="conv-1",
            message_id="msg-1",
            token_provider=token_provider,
        )
        webhooks = [h for h in composite.handlers if isinstance(h, WebhookEventHandler)]
        assert len(webhooks) == 1
        await webhooks[0](StreamingEvent(EventType.COMPLETION_SUCCESS, "e1", "最終回答です"))
    finally:
        await runner.cleanup()
    return received


async def test_env_token_is_sent_as_bearer(monkeypatch):
    monkeypatch.setenv(NOTIFY_TOKEN_ENV, "notify-token-1")

    headers = await _received_headers()

    assert len(headers) == 1
    assert headers[0]["Authorization"] == "Bearer notify-token-1"


async def test_no_env_sends_no_authorization(monkeypatch):
    monkeypatch.delenv(NOTIFY_TOKEN_ENV, raising=False)

    headers = await _received_headers()

    assert len(headers) == 1
    assert "Authorization" not in headers[0]


async def test_empty_env_sends_no_authorization(monkeypatch):
    monkeypatch.setenv(NOTIFY_TOKEN_ENV, "")

    headers = await _received_headers()

    assert len(headers) == 1
    assert "Authorization" not in headers[0]


async def test_explicit_token_provider_takes_precedence(monkeypatch):
    monkeypatch.setenv(NOTIFY_TOKEN_ENV, "notify-token-1")

    headers = await _received_headers(token_provider=lambda: "caller-token")

    assert len(headers) == 1
    assert headers[0]["Authorization"] == "Bearer caller-token"


async def test_explicit_token_provider_returning_none_does_not_fall_back_to_env(monkeypatch):
    """明示した token_provider が None を返したら、env があっても付けない（今の動きを変えない）"""
    monkeypatch.setenv(NOTIFY_TOKEN_ENV, "notify-token-1")

    headers = await _received_headers(token_provider=lambda: None)

    assert len(headers) == 1
    assert "Authorization" not in headers[0]
