"""The remote API token rides next to the robot token, never in its place."""

from standardbots import StandardBotsRobot


def test_remote_token_goes_on_its_own_header() -> None:
    client = StandardBotsRobot(
        url="https://cb1234.sb.app",
        token="robot-token",
        remote_token="remote-token",
    )

    headers = client._request_manager.json_headers()

    assert headers["Authorization"] == "Bearer robot-token"
    assert headers["sb-remote-token"] == "remote-token"


def test_no_remote_token_sends_no_remote_header() -> None:
    client = StandardBotsRobot(url="http://192.168.1.10:3000", token="robot-token")

    headers = client._request_manager.json_headers()

    assert headers["Authorization"] == "Bearer robot-token"
    assert "sb-remote-token" not in headers
