"""cmpnd-serve API conformance tests — black-box HTTP probes.

These are black-box HTTP tests that exercise the cmpnd-serve API
contract end to end. The Python integration suite (tests/integration/)
covers the SDK-driven happy paths; this suite covers the breadth of the
API surface — status codes, wire shapes, scoping, validation — as
independent HTTP scenarios. Each scenario is one case; the contract IS
the case list.

Historical note: these tests were originally ported from the Rails
request specs (preserved at `rails-final:observe/spec/requests/api/v1/`),
which used ActionDispatch::IntegrationTest and dispatched in-process —
they couldn't be pointed at an external host, so they were re-expressed
here as backend-agnostic HTTP probes that could run against either the
Rails app or cmpnd-serve. Rails is now retired; this is a cmpnd-serve
conformance suite.

Usage:

    CMPND_ENDPOINT=http://localhost:18080 \
      CMPND_API_KEY=<...> \
      python -m pytest tests/parity/

Skipping rules: the suite skips entirely if CMPND_ENDPOINT is
unreachable. Individual tests skip when the endpoint announces a
known-missing capability — these skips are diagnostic, not aspirational.

**Important: the API key must be valid against the target cmpnd-serve
backend.** Seed one with `tests.parity.seed_parity`, which writes an
api_key row into the cmpnd-serve dev Postgres and prints the raw token:

    python -m tests.parity.seed_parity > /tmp/parity-key
    export CMPND_API_KEY=$(cat /tmp/parity-key)
"""

from __future__ import annotations

import os

import httpx
import pytest

#: No default endpoint, deliberately. This suite used to fall back to
#: ``http://localhost:3000`` — a port nothing in this repo serves — so every run
#: probed a dead address, skipped all of it, and reported green. A suite that can
#: only skip reads as coverage, which is worse than no suite: it answers "is the
#: API contract still met?" with silence that looks like yes.
#:
#: So the two cases are now told apart. Unset means nobody asked for these tests
#: and they skip, saying how to run them. Set means somebody did ask, and an
#: endpoint that does not answer is a FAILURE, not a skip — the run was meant to
#: exercise a backend and did not.
CMPND_ENDPOINT = os.environ.get("CMPND_ENDPOINT")
CMPND_API_KEY = os.environ.get("CMPND_API_KEY")

#: How to run the suite, quoted wherever it is refused so the reader does not
#: have to find this file.
_HOWTO = (
    "Set CMPND_ENDPOINT to a running cmpnd-serve (the dev supervisor serves "
    "http://localhost:8081) and CMPND_API_KEY to a key valid against it:\n"
    "    python -m tests.parity.seed_parity > /tmp/parity-key\n"
    "    CMPND_ENDPOINT=http://localhost:8081 CMPND_API_KEY=$(cat /tmp/parity-key) \\\n"
    "        python -m pytest tests/parity/"
)

#: Set when the suite declined to run, so the terminal summary can say so once
#: rather than leaving 64 skip dots to be read as passes.
_did_not_run: str | None = None


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "parity: black-box HTTP test runnable against any cmpnd-compatible backend",
    )


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    """Say once, at the end, that this suite tested nothing.

    Skips scroll past as dots. The whole point of the change above is that
    "no backend" stops being invisible, and that has to survive the summary.
    """
    if _did_not_run is not None:
        terminalreporter.write_sep("=", "parity suite DID NOT RUN", red=True, bold=True)
        terminalreporter.write_line(_did_not_run)
        terminalreporter.write_line(_HOWTO)


@pytest.fixture(scope="session")
def endpoint() -> str:
    global _did_not_run
    if not CMPND_ENDPOINT:
        _did_not_run = "CMPND_ENDPOINT is unset, so no backend was probed and no API contract was checked."
        pytest.skip("CMPND_ENDPOINT is unset — this suite needs a running backend. " + _HOWTO)
    return CMPND_ENDPOINT


@pytest.fixture(scope="session")
def backend_alive(endpoint: str) -> None:
    """Probe the health route; FAIL — not skip — when the named backend is dead.

    Reaching here means CMPND_ENDPOINT was set, so someone asked for this suite
    against that address. Skipping would report success for a run that checked
    nothing, which is the failure mode this whole file is arranged against.
    """
    try:
        resp = httpx.get(f"{endpoint}/api/v1/health", timeout=2.0)
        resp.raise_for_status()
    except Exception as exc:  # noqa: BLE001
        pytest.fail(
            f"CMPND_ENDPOINT={endpoint} was set but does not answer /api/v1/health: {exc}\n"
            f"Nothing in this suite ran. Start the backend, or unset CMPND_ENDPOINT to skip "
            f"deliberately.\n{_HOWTO}",
            pytrace=False,
        )


@pytest.fixture(scope="session")
def anon_client(endpoint: str, backend_alive: None) -> httpx.Client:
    """Unauthenticated httpx client for public endpoints."""
    client = httpx.Client(base_url=endpoint, timeout=10.0)
    yield client
    client.close()


@pytest.fixture(scope="session")
def auth_client(endpoint: str, backend_alive: None) -> httpx.Client:
    """Authenticated httpx client. Skips when CMPND_API_KEY isn't seeded.

    A key that the backend REJECTS is checked here, once, rather than left to
    each test. A stale key — one seeded against a different checkout's dev
    database, which is the ordinary way to acquire one — otherwise produces
    dozens of `assert 401 == 201` failures spread across every module, none of
    which names the actual problem. Same principle as the endpoint probe above:
    say what is wrong, at the point it is knowable.
    """
    if not CMPND_API_KEY:
        pytest.skip("CMPND_API_KEY required for authenticated parity tests. " + _HOWTO)
    client = httpx.Client(
        base_url=endpoint,
        headers={"X-API-Key": CMPND_API_KEY},
        timeout=10.0,
    )
    probe = client.get("/api/v1/auth/me")
    if probe.status_code == 401:
        client.close()
        pytest.fail(
            f"CMPND_API_KEY is set but {endpoint} rejects it (401 on /api/v1/auth/me).\n"
            f"A key is only valid against the database its backend reads, so a key seeded "
            f"for another checkout will not work here. Seed one against this backend:\n{_HOWTO}",
            pytrace=False,
        )
    yield client
    client.close()
