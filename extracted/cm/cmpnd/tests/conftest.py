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
    yield
