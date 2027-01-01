"""Lambda: GPU instances for the GPU test, through the Lambda Cloud API.

Lambda has no object store, so it is a GPU provider only. The API key comes from
``LAMBDA_API_KEY``. Lambda requires an SSH key registered with the account
(``gpu_test.lambda_cloud.ssh_key_name``); Lazaret logs in with its own session key,
added through cloud-init, and checks the machine's host key.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx

from lazaret_ml.gpu.machine import GpuSetupError

if TYPE_CHECKING:
    from lazaret_ml.config import LambdaGpu, Secrets

API = "https://cloud.lambda.com/api/v1"


class LambdaInstances:
    def __init__(
        self, config: LambdaGpu, secrets: Secrets, client: httpx.Client | None = None
    ) -> None:
        self.config = config
        self.ssh_user = config.ssh_user
        if client is None:
            key = secrets.get("LAMBDA_API_KEY")
            if not key:
                raise GpuSetupError("the GPU test on Lambda needs LAMBDA_API_KEY")
            client = httpx.Client(
                base_url=API, headers={"Authorization": f"Bearer {key}"}, timeout=60
            )
        self.client = client

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:  # noqa: ANN401
        response = self.client.request(method, path, json=body)
        if response.status_code >= 400:
            try:
                error = response.json().get("error", {})
                message = f"{error.get('code', '')}: {error.get('message', '')}".strip(": ")
            except ValueError:
                message = ""
            raise GpuSetupError(f"Lambda API {response.status_code} {message}".strip())
        return response.json().get("data")

    def create(self, name: str, user_data: str) -> str:
        data = self._call(
            "POST",
            "/instance-operations/launch",
            {
                "region_name": self.config.region,
                "instance_type_name": self.config.instance_type,
                "ssh_key_names": [self.config.ssh_key_name],
                "name": name,
                "user_data": user_data,
            },
        )
        return str(data["instance_ids"][0])

    def address(self, machine_id: str) -> str | None:
        data = self._call("GET", f"/instances/{machine_id}")
        if data.get("status") != "active":
            return None
        return str(data["ip"]) if data.get("ip") else None

    def destroy(self, machine_id: str) -> None:
        self._call("POST", "/instance-operations/terminate", {"instance_ids": [machine_id]})
