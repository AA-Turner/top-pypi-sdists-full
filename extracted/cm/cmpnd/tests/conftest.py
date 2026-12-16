"""Shared pytest configuration for the cmpnd SDK test suite."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

# litellm imports openai._models during test collection. Initialize openai
# first to avoid the circular import in openai 1.109.1 when that module loads
# before openai's own __init__ has finished.
import openai  # noqa: F401  (imported for its import-order side effect)
import pytest

from cmpnd_ingest import endpoints as platform_endpoints

REAL_DISCOVER = platform_endpoints._discover
REAL_REFRESH_LATER = platform_endpoints._refresh_later


@pytest.fixture(autouse=True)
def _no_developer_login(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Keep the developer's own ``cmpnd login`` out of every test.

    The SDK falls back to the key the CLI stored, so a test that expects no key
    would pass or fail by whoever runs it. A test that sets ``CMPND_CONFIG_DIR``
    still gets that directory. Without it, the store is an empty directory, even
    under ``mock.patch.dict(os.environ, clear=True)``, which also drops ``HOME``.
    """
    from cmpnd.cli import credentials

    empty = tmp_path_factory.mktemp("cmpnd-config")

    def config_dir() -> Path:
        override = os.environ.get("CMPND_CONFIG_DIR")
        return Path(override).expanduser() if override else empty

    monkeypatch.setattr(credentials, "config_dir", config_dir)
    monkeypatch.setattr(platform_endpoints, "config_dir", config_dir)
    # A child process, such as the authored-source check, reads the variable.
    if "CMPND_CONFIG_DIR" not in os.environ:
        monkeypatch.setenv("CMPND_CONFIG_DIR", str(empty))
    yield


@pytest.fixture(autouse=True, scope="session")
def _single_address_platforms() -> Iterator[None]:
    """A test's own platform serves its API and ingest on its one address, with no lookup.

    The SDK asks a platform for its addresses, and the servers and transports
    tests stand up do not answer that route. Session-scoped, so a module- or
    session-scoped fixture's exporter gets the same answer. Tests of the lookup
    itself take the ``platform_discovery`` fixture, which restores it.

    A live platform answers the route, so the SDK asks it as it would anywhere:
    while a test under ``tests/e2e/`` runs, and whenever the address is the one
    ``PLATFORM_ENDPOINT`` names, which the real-model suite runs against. Pytest
    names the running test in ``PYTEST_CURRENT_TEST``, and a session fixture
    cannot see the test that uses it, so the patched functions read that name.
    """
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(platform_endpoints, "_discover", _discover_unless_live)
        patch.setattr(platform_endpoints, "_refresh_later", _refresh_later_only_live)
        yield


def _against_a_live_platform(app: str) -> bool:
    if os.environ.get("PYTEST_CURRENT_TEST", "").startswith("tests/e2e/"):
        return True
    live = os.environ.get("PLATFORM_ENDPOINT")
    return bool(live) and app.rstrip("/") == live.rstrip("/")


def _discover_unless_live(app: str, api_key: str | None) -> platform_endpoints.Addresses:
    return REAL_DISCOVER(app, api_key) if _against_a_live_platform(app) else _one_address(app, api_key)


def _refresh_later_only_live(app: str, api_key: str | None) -> None:
    if _against_a_live_platform(app):
        REAL_REFRESH_LATER(app, api_key)


@pytest.fixture(autouse=True)
def _no_kept_addresses(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Each test starts with no platform answer kept in memory."""
    monkeypatch.setattr(platform_endpoints, "_known", {})
    monkeypatch.setattr(platform_endpoints, "_asking", set())
    monkeypatch.setattr(platform_endpoints, "_failed_at", {})
    yield


def _one_address(app: str, api_key: str | None) -> platform_endpoints.Addresses:
    if app == platform_endpoints.HOSTED_APP:
        return platform_endpoints.HOSTED
    return platform_endpoints.Addresses(app=app, api=app, ingest=app)


@pytest.fixture
def platform_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    """Restore the SDK's lookup of a platform's addresses, which the suite otherwise answers itself.

    Background lookups run at once on the caller's thread, so a test sees their effect.
    """
    monkeypatch.setattr(platform_endpoints, "_discover", REAL_DISCOVER)
    monkeypatch.setattr(platform_endpoints, "_refresh_later", _refresh_now)


def _refresh_now(app: str, api_key: str | None) -> None:
    try:
        platform_endpoints._ask(app, api_key)
    except platform_endpoints.PlatformAddressesUnavailable:
        pass
