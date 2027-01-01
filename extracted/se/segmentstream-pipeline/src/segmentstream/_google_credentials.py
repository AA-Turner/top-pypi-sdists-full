"""Refreshable credentials for SDK-managed BigQuery and GCS clients."""

import json
import os
import threading
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request

from google.auth.credentials import Credentials
from google.auth.exceptions import RefreshError

from segmentstream._deployment_credentials import (
    DeploymentGoogleCredentials,
    DeploymentIdentity,
    deployment_identity_configured,
)
from segmentstream._managed_credentials import (
    MANAGED_CREDENTIAL_ENVIRONMENT,
    ManagedExecutionCredentialsProvider,
)
from segmentstream._runtime_context import RuntimeContextError


class RuntimeGoogleCredentials(Credentials):
    def __init__(self, provider: ManagedExecutionCredentialsProvider) -> None:
        super().__init__()
        self._provider = provider
        self._refresh_lock = threading.Lock()

    def refresh(self, request: object) -> None:
        del request
        with self._refresh_lock:
            provider = self._provider
            call = Request(
                f"{provider._broker_url}/pipeline-runs/{provider._run_id}/google-token:issue",
                data=b"{}",
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-SegmentStream-Runtime-Grant": provider._grant,
                },
            )
            try:
                with provider._opener.open(call, timeout=30) as response:
                    data = response.read(32_769)
                if len(data) > 32_768:
                    raise ValueError("Response too large")
                payload = json.loads(data)
                token = payload["accessToken"]
                expiry = datetime.fromisoformat(payload["expiresAt"])
                now = datetime.now(UTC)
                if (
                    not isinstance(token, str)
                    or not token
                    or len(token) > 16_384
                    or not now + timedelta(seconds=30) < expiry <= now + timedelta(seconds=630)
                ):
                    raise ValueError("Invalid token")
                self.token = token
                # google-auth compares expiry with a naive UTC clock.
                self.expiry = expiry.astimezone(UTC).replace(tzinfo=None)
            except (
                HTTPError,
                URLError,
                OSError,
                ValueError,
                KeyError,
                TypeError,
                RuntimeContextError,
            ) as error:
                self.token = None
                self.expiry = None
                raise RefreshError(
                    "SegmentStream could not refresh workspace Google credentials."
                ) from error


GOOGLE_CREDENTIALS_ENV = "SEGMENTSTREAM_GOOGLE_CREDENTIALS"
_GCLOUD_TOKEN_LIFETIME = timedelta(minutes=50)


class GcloudCredentials(Credentials):
    """Tokens from the developer's own ``gcloud`` login, for local engine runs.

    Selected with ``SEGMENTSTREAM_GOOGLE_CREDENTIALS=gcloud``. Each refresh runs
    ``gcloud auth print-access-token``, as the ``bq`` tool does, so a session needs no
    application-default credentials file.
    """

    def __init__(self) -> None:
        super().__init__()
        self._refresh_lock = threading.Lock()

    def refresh(self, request: object) -> None:
        del request
        import shutil
        import subprocess

        with self._refresh_lock:
            executable = shutil.which("gcloud")
            if executable is None:
                raise RefreshError("gcloud is not installed; sign in with gcloud or use ADC.")
            try:
                completed = subprocess.run(
                    (executable, "auth", "print-access-token"),
                    capture_output=True,
                    check=True,
                    text=True,
                    timeout=60,
                )
            except (OSError, subprocess.SubprocessError) as error:
                raise RefreshError(f"gcloud could not issue an access token: {error}") from error
            token = completed.stdout.strip()
            if not token or len(token) > 16_384:
                raise RefreshError("gcloud returned no access token.")
            self.token = token
            self.expiry = (datetime.now(UTC) + _GCLOUD_TOKEN_LIFETIME).replace(tzinfo=None)


def managed_google_credentials() -> Credentials | None:
    """The Google credentials SDK-managed clients use; ``None`` leaves them to ADC.

    In order: the developer's ``gcloud`` login when a local session asks for it, a managed run's
    per-run broker, then a deployed engine service's own identity. Each source is selected only by
    the variables its environment carries.
    """
    if os.environ.get(GOOGLE_CREDENTIALS_ENV) == "gcloud":
        return GcloudCredentials()
    if MANAGED_CREDENTIAL_ENVIRONMENT.intersection(os.environ):
        return RuntimeGoogleCredentials(ManagedExecutionCredentialsProvider.from_environment())
    if deployment_identity_configured():
        return DeploymentGoogleCredentials(DeploymentIdentity.from_environment())
    return None
