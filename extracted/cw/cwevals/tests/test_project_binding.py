import asyncio
from threading import Event
from concurrent.futures import ThreadPoolExecutor

import httpx

from coreweave_evaluations import Client, AsyncClient

RESOLVE = "/v1/namespaces/wandb/projects/resolve"
DATASETS = "/v1/namespaces/wandb/scopes/original/datasets"


def test_sync_project_binding_shares_one_lookup_with_copies() -> None:
    paths: list[str] = []
    lookup_started = Event()
    release_lookup = Event()
    current_scope = "original"

    def respond(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        paths.append(path)
        if path == RESOLVE:
            assert request.url.params["project"] == "team/project"
            lookup_started.set()
            assert release_lookup.wait(timeout=5)
            return httpx.Response(200, json={"scope_id": current_scope})
        assert path == DATASETS
        return httpx.Response(200, json={"dataset_id": "test"})

    with httpx.Client(transport=httpx.MockTransport(respond)) as http, ThreadPoolExecutor(2) as pool:
        client = Client(project="team/project", api_key="test-key", http_client=http)
        copy = client.with_options(max_retries=0)
        assert not paths
        one = pool.submit(client.datasets.create, name="one")
        assert lookup_started.wait(timeout=5)
        two = pool.submit(copy.datasets.create, name="two")
        release_lookup.set()
        one.result(timeout=5)
        two.result(timeout=5)
        current_scope = "replacement"
        client.datasets.create(name="three")
    assert paths == [RESOLVE, DATASETS, DATASETS, DATASETS]


def test_async_project_binding_can_be_awaited_and_reused() -> None:
    async def check() -> None:
        paths: list[str] = []
        current_scope = "original"

        async def respond(request: httpx.Request) -> httpx.Response:
            paths.append(request.url.path)
            if request.url.path == RESOLVE:
                assert request.url.params["project"] == "team/project"
                await asyncio.sleep(0)
                return httpx.Response(200, json={"scope_id": current_scope})
            assert request.url.path == DATASETS
            return httpx.Response(200, json={"dataset_id": "test"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            client = AsyncClient(project="team/project", api_key="test-key", http_client=http)
            assert not paths
            await asyncio.gather(client.datasets.create(name="one"), client)
            current_scope = "replacement"
            await client.with_options(max_retries=0).datasets.create(name="two")
        assert paths == [RESOLVE, DATASETS, DATASETS]

    asyncio.run(check())
