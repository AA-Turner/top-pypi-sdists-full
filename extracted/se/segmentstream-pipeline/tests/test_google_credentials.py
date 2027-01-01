import json
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest
from google.auth.exceptions import RefreshError
from test_managed_credentials import BROKER_URL, RUN_ID, Response

from segmentstream._google_credentials import RuntimeGoogleCredentials
from segmentstream._managed_credentials import ManagedExecutionCredentialsProvider


def test_refresh_requests_new_scoped_token_and_fails_after_cancellation():
    provider = ManagedExecutionCredentialsProvider(
        broker_url=BROKER_URL, grant="grant", run_id=RUN_ID
    )
    expiry = datetime.now(UTC) + timedelta(minutes=10)
    provider._opener = Mock()
    provider._opener.open.side_effect = [
        Response(json.dumps({"accessToken": token, "expiresAt": expiry.isoformat()}).encode())
        for token in ("first", "second")
    ] + [HTTPError(BROKER_URL, 401, "Unauthorized", {}, None)]
    credential = RuntimeGoogleCredentials(provider)
    for token in ("first", "second"):
        credential.refresh(None)
        assert credential.token == token
        assert credential.expiry.tzinfo is None
    with pytest.raises(RefreshError):
        credential.refresh(None)
    assert credential.token is None
    for call in provider._opener.open.call_args_list:
        request = call.args[0]
        assert request.full_url == f"{BROKER_URL}/pipeline-runs/{RUN_ID}/google-token:issue"
        assert request.get_header("Authorization") is None
        assert request.get_header("X-segmentstream-runtime-grant") == "grant"
        assert request.data == b"{}"
