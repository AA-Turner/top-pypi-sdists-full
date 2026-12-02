"""Shared helpers for tests that inspect exporter HTTP traffic.

The exporter gzips every payload and tags it ``Content-Encoding: gzip``
(CMP-314). Tests that read captured request bodies decode them the way
the server does, so the gzip contract lives in one place here rather
than being copy-pasted into every exporter test module.
"""

import asyncio
import gzip
import json

import httpx


def decode_body(request: httpx.Request) -> dict:
    """Decode a captured request body the way the server does — inflate
    when the exporter tagged it ``Content-Encoding: gzip``, else read plain."""
    raw = request.content
    if request.headers.get("content-encoding") == "gzip":
        raw = gzip.decompress(raw)
    return json.loads(raw)


# The routes a whole trace goes to: one trace alone to /traces, several as a list to
# /traces/batch.
WHOLE_TRACE_PATHS = ("/api/v1/traces", "/api/v1/traces/batch")


def decode_records(request: httpx.Request) -> list[dict]:
    """The records one captured request carries: each trace of a ``/traces/batch``
    list, or the one body any other route takes."""
    body = decode_body(request)
    return body if isinstance(body, list) else [body]


def send_now(exporter, method: str, *args) -> None:
    """Run one of the exporter's async send methods to completion, as the sender would.

    The send methods take a route first: the sender's async client and the permits.
    This builds one from the exporter's own settings, so its injected transport answers.
    """
    from cmpnd_ingest.exporter_http import _Route

    async def run() -> None:
        async with httpx.AsyncClient(**exporter._client_kwargs(asynchronous=True)) as client:
            await getattr(exporter, method)(_Route(client, asyncio.Semaphore(4)), *args)

    asyncio.run(run())
