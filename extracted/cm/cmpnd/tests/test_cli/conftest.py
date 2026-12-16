"""Shared fixtures for CLI tests."""

from __future__ import annotations

from unittest import mock

import pytest

from cmpnd.cli.api_client import ApiClient
from cmpnd_ingest.endpoints import Endpoints


@pytest.fixture
def mock_client():
    """Return a mock ApiClient.

    Tests set the platform's address as ``_endpoint``. Its ``endpoints`` are that
    address as a caller states it.
    """
    client = mock.create_autospec(ApiClient, instance=True)
    type(client).endpoints = mock.PropertyMock(side_effect=lambda: Endpoints(client._endpoint))
    return client
