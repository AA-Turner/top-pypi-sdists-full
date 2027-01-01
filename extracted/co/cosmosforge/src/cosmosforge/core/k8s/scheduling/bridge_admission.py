"""Bound buffered model requests before reading HTTP bodies."""

import asyncio


class BoundedBridge:
    def __init__(self, app, limit=2):
        self.app = app
        self.slots = asyncio.Semaphore(limit)

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        # Hold admission through streaming completion and cancellation cleanup.
        # Uvicorn applies transport backpressure while receive is not called.
        async with self.slots:
            return await self.app(scope, receive, send)
