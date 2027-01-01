import os

import pytest

from .scenario import owned_clients, run_scenario


@pytest.fixture
def graph_fixture(request):
    if not request.config.getoption("--graph-live"):
        pytest.fail("Select --graph-live explicitly")
    with owned_clients(os.environ) as fixture:
        yield fixture


def test_graph_configured_reference_lookup(graph_fixture):
    run_scenario(*graph_fixture, os.environ)
