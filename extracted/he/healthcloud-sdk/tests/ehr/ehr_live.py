import os

import pytest

from .scenario import owned_clients, run_observations_split_scenario, run_scenario


@pytest.fixture
def ehr_fixture(request):
    if not request.config.getoption("--ehr-live"):
        pytest.fail("Select --ehr-live explicitly")
    with owned_clients(os.environ) as fixture:
        yield fixture


def test_ehr_known_record(ehr_fixture):
    run_scenario(*ehr_fixture, os.environ)


def test_ehr_observations_split(ehr_fixture):
    """Observations/vitals split readback; raw responses land in a JSON file."""
    run_observations_split_scenario(*ehr_fixture, os.environ)
