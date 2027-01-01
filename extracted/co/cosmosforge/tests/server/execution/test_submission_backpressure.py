import asyncio
import threading

import httpx
from anyio import CapacityLimiter
from fastapi import FastAPI

from cosmosforge.server.api import _pooled_route


def test_submission_pool_timeout_is_safe_to_retry_but_running_request_finishes():
    app = FastAPI()
    started, release = threading.Event(), threading.Event()

    @_pooled_route(app.post('/submit'), CapacityLimiter(1), wait_timeout=.05)
    def submit():
        started.set()
        assert release.wait(5)
        return {'accepted': True}

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            first = asyncio.create_task(client.post('/submit'))
            assert await asyncio.to_thread(started.wait, 2)
            try:
                second = await client.post('/submit')
                assert second.status_code == 503
                assert second.headers['X-Cosmosforge-Not-Queued'] == 'true'
            finally:
                release.set()
            assert (await first).json() == {'accepted': True}
    asyncio.run(exercise())


def test_handler_timeout_never_claims_submission_was_not_queued():
    app = FastAPI()
    @_pooled_route(app.post('/submit'), CapacityLimiter(1), wait_timeout=1)
    def submit():
        raise TimeoutError('ambiguous downstream failure after handler began')

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            response = await client.post('/submit')
            assert response.status_code == 503
            assert 'X-Cosmosforge-Not-Queued' not in response.headers
    asyncio.run(exercise())
