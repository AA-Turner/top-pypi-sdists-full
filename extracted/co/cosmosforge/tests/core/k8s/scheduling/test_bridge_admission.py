import asyncio

from cosmosforge.core.k8s.scheduling.bridge_admission import BoundedBridge


def test_body_read_waits_and_cancellation_releases_slot():
    async def exercise():
        entered = asyncio.Queue()
        release = asyncio.Event()
        bodies = []

        async def app(scope, receive, send):
            await receive()
            await entered.put(scope['id'])
            await release.wait()
            await send({'type': 'http.response.body', 'body': b'ok'})

        bridge = BoundedBridge(app, 2)

        async def call(index):
            async def receive():
                bodies.append(index)
                return {'type': 'http.request', 'body': b'large request'}
            async def send(message):
                pass
            await bridge({'type': 'http', 'id': index}, receive, send)

        first = asyncio.create_task(call(1))
        second = asyncio.create_task(call(2))
        assert {await entered.get(), await entered.get()} == {1, 2}
        third = asyncio.create_task(call(3))
        await asyncio.sleep(.01)
        assert bodies == [1, 2]
        first.cancel()
        await asyncio.gather(first, return_exceptions=True)
        assert await asyncio.wait_for(entered.get(), 1) == 3
        release.set()
        await asyncio.gather(second, third)

    asyncio.run(exercise())


def test_lifespan_does_not_consume_request_slots():
    async def exercise():
        seen = []
        async def app(scope, receive, send):
            seen.append(scope['type'])
        bridge = BoundedBridge(app, 1)
        await bridge.slots.acquire()
        await asyncio.wait_for(bridge({'type': 'lifespan'}, None, None), 1)
        assert seen == ['lifespan']
    asyncio.run(exercise())
