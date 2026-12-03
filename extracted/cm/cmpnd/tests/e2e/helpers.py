"""Pure helpers for the e2e tests, free of import-time side effects.

These live apart from ``test_dataset_auto_creation.py`` on purpose: that module
imports ``tests.e2e.conftest``, which monkey-patches ``BatchExporter.export_trace``
at module load and only restores it in an e2e-only fixture teardown. Importing a
helper from the test module would leak that patch into any process that merely
wants the helper — e.g. the non-e2e ``test_dataset_polling.py`` unit test. Keep
this module's imports limited to the stdlib (plus a lazy ``cmpnd`` import) so it
is safe to import from anywhere.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import time
from collections.abc import Callable, Generator
from typing import Any, TypeVar

T = TypeVar("T")


def poll_until(
    predicate: Callable[[], T],
    timeout: float = 60.0,
    interval: float = 2.0,
) -> T:
    """Call ``predicate`` until it returns something truthy or ``timeout`` elapses.

    Returns the last value produced — truthy on success, falsy on timeout — so
    a failing caller still has the value to put in its assertion message.

    This is the shape every assertion on the ingest-visibility seam needs. A
    backend makes trace and optimization writes visible asynchronously (serve's
    completion watcher runs on its own cadence; the SDK exporter batches), so
    "sleep a fixed few seconds, then assert once" holds only while the backend
    stays inside that constant: the whole tolerance is spent up front and none
    of it on retrying, so a slow review app fails the assertion outright rather
    than a moment later. Bound the wait instead of guessing it — CMP-843, and
    CMP-150 for the dataset-creation analogue below.

    ``timeout`` bounds when the last evaluation may *start*, so the sleep is
    clipped to whatever is left of it: an unclipped ``interval`` would step past
    the deadline and buy one more evaluation on the far side of it, and a
    predicate that is itself slow (an HTTP call, or one with its own retries)
    turns that into real overshoot on a test that already reruns.
    """
    deadline = time.monotonic() + timeout
    while True:
        last = predicate()
        remaining = deadline - time.monotonic()
        if last or remaining <= 0:
            return last
        time.sleep(min(interval, remaining))


def retry_while_trace_arrives(call: Callable[[], T], timeout: float = 60.0) -> T:
    """Call ``call`` again while serve answers ``trace_still_arriving``.

    Serve refuses to assess a trace whose start has not folded yet, because the
    start carries the trace's program. The refusal is a retryable 409 with
    ``Retry-After``, so a test that assesses a trace it just ran waits the time
    serve asks for and tries again. No attempt starts after ``timeout`` seconds.
    """
    from cmpnd import _http

    deadline = time.monotonic() + timeout
    while True:
        try:
            return call()
        except _http.ApiError as err:
            remaining = deadline - time.monotonic()
            if err.error_code != "trace_still_arriving" or remaining <= 0:
                raise
            time.sleep(min(err.retry_after or 2.0, remaining))
            if time.monotonic() >= deadline:
                raise


def find_dataset_by_hash(
    server_client,
    dataset_hash: str,
    timeout: float = 30.0,
    interval: float = 2.0,
) -> dict | None:
    """Look up a dataset by its hash via the check endpoint, then fetch it.

    Rails creates datasets asynchronously (Sidekiq), so under parallel test
    execution the dataset is often not yet visible immediately after the
    fixture's ``flush_and_wait``. Poll the check endpoint for up to ``timeout``
    seconds (every ``interval`` seconds) before giving up, so the test
    tolerates async backend processing instead of flaking on whichever xdist
    worker happens to query first. Returns ``None`` if the dataset never
    appears within the window. See CMP-150.
    """

    def _fetch() -> dict | None:
        resp = server_client._client.get(f"/api/v1/datasets/check/{dataset_hash}")
        if resp.status_code != 200:
            return None
        data = resp.json()
        if not data.get("exists"):
            return None
        resp = server_client._client.get(f"/api/v1/datasets/{data['dataset_id']}")
        resp.raise_for_status()
        return resp.json()

    return poll_until(_fetch, timeout=timeout, interval=interval)


def get_dataset_examples(server_client, dataset_id: str) -> list[dict]:
    """Fetch examples for a dataset."""
    resp = server_client._client.get(f"/api/v1/datasets/{dataset_id}/examples")
    resp.raise_for_status()
    return resp.json().get("examples", [])


def compute_expected_hash(devset: list) -> str:
    """Compute the expected dataset hash using the SDK's algorithm."""
    from cmpnd.identity import compute_valset_hash

    return compute_valset_hash(devset)


def cli_args(*, default_limit: int = 50, **overrides: object) -> argparse.Namespace:
    """A CLI handler's arguments, carrying the defaults argparse would have applied.

    A handler reads more than the arguments a test cares about: every list verb
    calls ``pagination.wire``, which reads ``--limit`` and ``--offset``. Building
    the namespace from keywords alone leaves those unset, and the handler fails on
    an attribute the real CLI always supplies.

    So take the defaults from ``pagination.add_args`` itself rather than restating
    them here. A flag added there arrives in these fixtures with its production
    default, instead of reaching the handler only once a test happens to exercise
    the path that reads it.
    """
    from cmpnd.cli import pagination

    parser = argparse.ArgumentParser()
    pagination.add_args(parser, with_page_aliases=False, default_limit=default_limit)
    args = parser.parse_args([])
    for name, value in overrides.items():
        setattr(args, name, value)
    return args


def platform_client() -> Any:
    """A ``cmpnd.Client`` on the account and endpoint the session configured."""
    import cmpnd

    config = cmpnd.require_config()
    return cmpnd.Client(api_key=config.api_key, endpoint=config.endpoint)


def named_program(base: str, module: Any) -> Any:
    """``module`` as a ``cmpnd.Program`` under a fresh program name, on the configured LM.

    A fresh name gives each deploy its own program, so one run's deployments and
    traces never mix with another run's on a shared server.
    """
    import uuid

    import dspy

    import cmpnd

    return cmpnd.Program(f"{base}-{uuid.uuid4().hex[:8]}", module=module, lm=dspy.settings.lm)


def program_id_for(name: str) -> str:
    """The id of the program named ``name``, which the platform makes on first use.

    Uses the configured credentials. The lookup is the one a deploy by name makes, so
    a later deploy of a ``cmpnd.Program`` with this name lands on this program.
    """
    from cmpnd import _http, configuration, programs

    config = configuration.require_config()
    answer = programs.send_resolve(_http.ApiClient(config.api_key, config.endpoint), name)
    assert answer is not None, "this server has no program names"
    return answer["program_id"]


@contextlib.contextmanager
def declaring_program(base: str, *, name: str | None = None) -> Generator[str]:
    """Make a program under a fresh program name and declare it on every trace the block starts; yield its id.

    ``name`` gives the program name to use instead of a fresh one made from ``base``.

    The platform addresses a program by the id it issued. A signature hash
    resolves only through a map entry, and a minted program has none, so a test
    that reads its traces back by program must declare the id on them. The
    previous configuration is restored on exit, so the declaration does not leak
    into the next test.
    """
    import uuid

    from cmpnd import configuration

    previous = configuration.get_config()
    assert previous is not None, "cmpnd is not configured"
    program_id = program_id_for(name or f"{base}-{uuid.uuid4().hex[:8]}")
    # The SDK takes a program id only as a worker passes it, so bind it on the config
    # the way the kernel does.
    with configuration._config_lock:
        configuration._config = dataclasses.replace(previous, program_id=program_id)
    try:
        yield program_id
    finally:
        with configuration._config_lock:
            configuration._config = previous


# The credentials this process has sealed, as (endpoint, target, api_base, key digest).
# A digest rather than the key, so the set holds nothing worth reading.
_SEALED: set[tuple[str, str, str, str]] = set()


def seal_lm_credential(*, endpoint: str, platform_key: str, model: str, api_key: str, api_base: str | None) -> str:
    """Seal ``api_key`` as the org's default credential for ``model``'s provider, and return its name.

    A test that deploys seals its provider key here first and then deploys with no key,
    because a deploy seals nothing. It posts to ``POST /api/v1/org/credentials``,
    which an org owner's key and a key granted ``credentials:write`` may both call. That is
    how the release stress lanes' machine tenant seals the Bedrock token it mints for each
    run.

    It then makes the credential the org's default through
    ``PUT /api/v1/org/credentials/default``, because a deploy or an optimization that names
    no credential spends the default, and an org with none is refused. Every caller seals
    one provider per run, so the default is that run's credential. A serve that predates
    defaults answers the route with a bare 404 or a 405, and resolves a credential by the
    model's prefix, so there is nothing to set.

    The target is the model's provider prefix, as a deploy derives it, so ``bedrock`` for
    ``bedrock/us.amazon.nova-micro-v1:0``. The body carries only ``target``, ``api_base``
    and ``api_key``, which every serve release accepts. ``api_base`` is left out when
    there is none, so serve fills in the provider's own endpoint.

    Each credential is sealed once per process: the key and the base stay the same for a
    whole run, so one seal covers every deploy in it. A refused seal raises and is tried
    again on the next call.

    A serve with no credential service, such as ``just serve dev-wasm``, answers 503 with
    ``no credential service is configured``. It spends its own operator key and holds no
    org credential, so there is nothing to seal, and this returns as if it had sealed.
    Any other 503, such as a load balancer's, still raises.
    """
    import hashlib

    import httpx

    target, _, found = model.strip().partition("/")
    if not found or not target:
        raise ValueError(f"the model {model!r} names no provider, so there is no credential to seal for it")
    endpoint = endpoint.rstrip("/")
    sealed = (endpoint, target, api_base or "", hashlib.sha256(api_key.encode()).hexdigest())
    if sealed in _SEALED:
        return target

    body = {"target": target, "api_key": api_key}
    if api_base:
        body["api_base"] = api_base
    response = httpx.post(
        f"{endpoint}/api/v1/org/credentials",
        json=body,
        headers={"X-API-Key": platform_key},
        timeout=30.0,
    )
    if response.status_code == 503 and "no credential service is configured" in response.text:
        _SEALED.add(sealed)
        return target
    if not response.is_success:
        # Serve's answer names the field or the permission at fault, and never echoes the key.
        raise RuntimeError(
            f"sealing the {target} credential at {endpoint} failed with {response.status_code}: {response.text}"
        )
    set_default_credential(endpoint=endpoint, platform_key=platform_key, name=target)
    _SEALED.add(sealed)
    return target


def set_default_credential(*, endpoint: str, platform_key: str, name: str) -> None:
    """Make ``name`` the org's default credential, which a call that names none spends.

    A serve that predates defaults has no such route: its mux answers a bare 404 or a 405,
    and that serve resolves a credential by the model's prefix, so this returns. A serve
    that has the route answers a 404 as JSON when the org holds no credential under the
    name, and that raises with serve's reason, as does every other refusal.
    """
    import httpx

    response = httpx.put(
        f"{endpoint.rstrip('/')}/api/v1/org/credentials/default",
        json={"name": name},
        headers={"X-API-Key": platform_key},
        timeout=30.0,
    )
    if response.status_code == 405 or (response.status_code == 404 and "page not found" in response.text):
        return
    if not response.is_success:
        raise RuntimeError(
            f"making {name} the default credential at {endpoint} failed with {response.status_code}: {response.text}"
        )
