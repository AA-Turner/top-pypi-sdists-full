import os

import pytest

from healthcloud.clients.stub import StubServiceClient

from .smoke import assert_connect, assert_swagger, load_environment


@pytest.fixture
def session_client(request):
    if not request.config.getoption("--session-live"):
        pytest.fail("Select --session-live explicitly")
    environment = load_environment(os.environ)
    client = StubServiceClient(environment, "session")
    try:
        yield client
    finally:
        client.close()


def test_session_connectivity(session_client):
    assert_connect(session_client.connect())
    assert_swagger(session_client.swagger_json())
