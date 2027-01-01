import os

import pytest

from healthcloud.clients.stub import StubServiceClient

from .smoke import assert_connect, assert_swagger, load_environment


@pytest.fixture
def rppg_client(request):
    if not request.config.getoption("--rppg-live"):
        pytest.fail("Select --rppg-live explicitly")
    environment = load_environment(os.environ)
    client = StubServiceClient(environment, "rppg")
    try:
        yield client
    finally:
        client.close()


def test_rppg_connectivity(rppg_client):
    assert_connect(rppg_client.connect())
    assert_swagger(rppg_client.swagger_json())
