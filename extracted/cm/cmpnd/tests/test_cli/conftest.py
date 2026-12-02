"""Shared fixtures for CLI tests."""

from __future__ import annotations

from unittest import mock

import pytest

from cmpnd.cli.api_client import ApiClient


@pytest.fixture
def mock_client():
    """Return a mock ApiClient."""
    return mock.create_autospec(ApiClient, instance=True)
