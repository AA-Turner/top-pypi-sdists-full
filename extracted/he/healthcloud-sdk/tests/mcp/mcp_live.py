"""Explicit configured MCP patient-read smoke; never collected by ordinary CI."""

import os

import pytest

from .scenario import owned_sdk, run_scenario


@pytest.fixture
def mcp_fixture(request):
    if not request.config.getoption("--mcp-live"):
        pytest.fail("Select --mcp-live explicitly", pytrace=False)
    with owned_sdk(dict(os.environ)) as fixture:
        yield fixture


def test_mcp_patient_read_protocol(mcp_fixture):
    sdk, config = mcp_fixture
    run_scenario(sdk, config, dict(os.environ))
