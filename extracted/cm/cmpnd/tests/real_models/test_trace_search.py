"""The ``q=`` search inside one program returns the trace whose span carries the term.

This is a release gate for the trace-search read path: it runs against a
just-released staging deployment, ingests one trace of the gate's program carrying
a token no other trace holds, then asserts ``POST /api/v1/traces/search`` finds
exactly that trace by the token inside the program. If the search read path
breaks, the trace is not found and the required staging check fails — the last
point that feedback can happen before production.

The server runs ``q`` only inside one program. The gate gets its program by
resolving one fixed name through ``PUT /api/v1/programs/by-name/{name}``, marked as
a name the client generated, as the SDK names a program its user did not. Every
run shares that one program, so the gate adds no program to the organization after
its first run, and the program never counts toward the plan's program limit.

The test reaches no worker and calls no LM: it is server-side ingest + search,
so it gates on the server key alone (``PLATFORM_API_KEY``), never on a provider
credential. Gating it on an LM key would let it skip — and miss a search
regression — on a run where the provider token was unavailable.

Hermetic on shared staging: a token and a project tag unique to the run isolate
the ingested trace from every other org's data and from prior runs, so the
assertions read one specific trace, not "some trace matched".
"""

from __future__ import annotations

import datetime
import json
import typing
import urllib.error
import urllib.parse
import urllib.request
import uuid

import pytest

from cmpnd_ingest.endpoints import Endpoints
from tests.real_models import _provider, _readiness

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT

pytestmark = [
    pytest.mark.worker_independent,
    pytest.mark.skipif(
        not PLATFORM_API_KEY,
        reason="PLATFORM_API_KEY unset — no server to ingest into or search",
    ),
]


def _iso(dt: datetime.datetime | None = None) -> str:
    return (dt or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")


# The gate's program: one name every run resolves, so the runs share one program.
PROGRAM_NAME = "release-gate-trace-search"


def _post(path: str, body: object, *, timeout: float = 30.0, method: str = "POST") -> tuple[int, typing.Any]:
    # The platform states where each route answers: ingest routes on its ingest
    # address, the rest on its API address.
    url = Endpoints(PLATFORM_ENDPOINT, PLATFORM_API_KEY).url(method, path)
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        method=method,
        headers={"Content-Type": "application/json", "X-API-Key": PLATFORM_API_KEY or ""},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise AssertionError(f"{method} {path} -> HTTP {e.code}: {e.read().decode()[:300]}") from e


def _program_id() -> str:
    """The gate program's ``p_`` id, made on the first run and found on every later one."""
    path = "/api/v1/programs/by-name/" + urllib.parse.quote(PROGRAM_NAME, safe="")
    _, resp = _post(path, {"generated": True}, method="PUT")
    return resp["program_id"]


def _search(program_id: str, token: str, tag: str, *, timeout: float = 30.0) -> list[typing.Any]:
    # Search inside the gate's program, scope by the run's tag so the result set
    # is this test's trace alone, then match the token through q=. The filters AND
    # together, so a q= that silently ignored its argument would return the tagged
    # trace for ANY token, which the negative assertion below rejects.
    body = {"q": token, "program_id": program_id, "tags": [tag]}
    _, resp = _post("/api/v1/traces/search", body, timeout=timeout)
    return resp.get("traces", [])


def test_q_search_inside_a_program_finds_the_span_token():
    program_id = _program_id()
    run = uuid.uuid4().hex[:12]
    token = f"qprobe{run}"  # lowercase, no separators -> one lexeme, matched whole by q=
    tag = f"q-search-probe-{run}"
    trace_id = str(uuid.uuid4())
    span_id = str(uuid.uuid4())

    # One trace of the gate's program, one span whose name carries the unique
    # token. The write path indexes that name in the span transaction, and the
    # read below waits for the projected search collection to publish it. Both
    # records are self-contained submissions: the trace states its facts and
    # its project label, and the span carries its own tags and program rather than
    # inheriting the trace's.
    trace = {
        "schema_version": 1,
        "trace_id": trace_id,
        "started_fact": {"fact_id": str(uuid.uuid4()), "start_time": _iso(), "program_id": program_id},
        "completion_fact": {
            "fact_id": str(uuid.uuid4()),
            "producer_sequence": 1,
            "end_time": _iso(),
            "status": "ok",
            "duration_ns": 1_000_000,
        },
        "metadata_facts": [{"fact_id": str(uuid.uuid4()), "labels": {"set": {"project": [tag]}}}],
        "spans": [
            {
                "schema_version": 1,
                "span_id": span_id,
                "trace_id": trace_id,
                "program_id": program_id,
                "project_tags": [tag],
                "tags": {},
                "name": token,
                "span_type": "tool",
                "start_time": _iso(),
                "end_time": _iso(),
                "duration_ns": 1_000_000,
                "status": "ok",
            }
        ],
    }
    status, _ = _post("/api/v1/traces", [trace])
    assert status // 100 == 2, f"ingest returned HTTP {status}"

    def search_published_trace(remaining_timeout: _readiness.RemainingTimeout) -> list[typing.Any]:
        timeout = remaining_timeout()
        if timeout is None:
            return []
        return _search(program_id, token, tag, timeout=timeout)

    # The projected search reader can finish a request before it folds this
    # trace. Poll the same scoped read without writing another trace. A slow or
    # unresponsive search read on a loaded staging box is "not published yet",
    # not a failure: read_tolerating_timeout retries it to the deadline rather
    # than letting one timed-out request eject the run.
    publication = _readiness.wait_for_publication(
        _readiness.read_tolerating_timeout(search_published_trace, []),
        lambda traces: [trace["trace_id"] for trace in traces] == [trace_id],
    )
    found = publication.value or []
    assert publication.published, (
        f"trace {trace_id} did not become searchable within 90 seconds; "
        f"last scoped trace ids={[trace.get('trace_id') for trace in found]}"
    )
    assert [t["trace_id"] for t in found] == [trace_id], (
        f"q={token!r} did not return the ingested trace through the search read path. Got: {found}"
    )

    # A token no span carries returns nothing under the same tag — proof the match
    # is real token filtering, not the tag scope handing back every tagged trace.
    # Bound it like the positive poll so a slow staging read cannot eject the lane
    # with an uncaught timeout. Sentinel None (not []) marks a timed-out read,
    # since [] is the success value; any real response ends the poll, and a
    # deadline of only-timeouts fails readably rather than falsely confirming
    # absence.
    def search_absent_token(remaining_timeout: _readiness.RemainingTimeout) -> list[typing.Any] | None:
        timeout = remaining_timeout()
        if timeout is None:
            return None
        return _search(program_id, f"nomatch{run}", tag, timeout=timeout)

    negative = _readiness.wait_for_publication(
        _readiness.read_tolerating_timeout(search_absent_token, None),
        lambda result: result is not None,
    )
    assert negative.published, (
        "negative-token search did not return within 90 seconds (search read timed "
        "out under load); token absence could not be confirmed"
    )
    assert negative.value == [], f"q= matched a token no span carries: {negative.value}"
