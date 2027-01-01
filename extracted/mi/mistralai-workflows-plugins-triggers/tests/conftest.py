import json
from collections.abc import Callable
from functools import partial
from typing import Any

import pytest
from _events import FIXTURES

pytest_plugins = ["mistralai.workflows.testing.fixtures"]

FIXTURES_DIR = FIXTURES


@pytest.fixture
def github_push_input() -> dict[str, Any]:
    return json.loads((FIXTURES_DIR / "trigger_input_github_push.json").read_text())


def _provider_body(provider: str, name: str) -> dict[str, Any]:
    body: dict[str, Any] = json.loads((FIXTURES_DIR / provider / f"{name}.json").read_text())
    return body


@pytest.fixture
def github_body() -> Callable[[str], dict[str, Any]]:
    """Loads a real GitHub delivery's body from ``fixtures/github``, such as ``github_body("issues_opened")``."""

    return partial(_provider_body, "github")


@pytest.fixture
def linear_body() -> Callable[[str], dict[str, Any]]:
    """Loads a Linear webhook body from ``fixtures/linear``, such as ``linear_body("comment_create")``."""

    return partial(_provider_body, "linear")
