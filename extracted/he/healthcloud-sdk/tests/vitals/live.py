import os

import pytest

from .scenario import owned_clients, run_scenario


@pytest.fixture
def fixture(request):
    if not request.config.getoption("--vitals-live"):
        pytest.fail("Select --vitals-live explicitly")
    with owned_clients(os.environ) as clients:
        yield clients


def test_vitals_configured_write_readback(fixture):
    run_scenario(*fixture, os.environ)
