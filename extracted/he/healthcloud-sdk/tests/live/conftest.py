import os
from pathlib import Path

import pytest
from appointments.fixtures import load_config, owned_appointment

from healthcloud.clients.appointments import AppointmentsClient


@pytest.fixture
def appointment(request, tmp_path):
    if not request.config.getoption("--appointments-live"):
        pytest.skip("Select the appointments live suite explicitly")
    config = load_config(os.environ)
    directory = Path(os.environ.get("HC_INTEGRATION_REPORT_DIR", str(tmp_path)))
    client = AppointmentsClient("dev", access_token=os.environ["HC_APPOINTMENTS_ACCESS_TOKEN"])
    try:
        with owned_appointment(client, config, directory / "owned-fixtures.json") as fixture:
            yield fixture
    finally:
        client.close()
