from __future__ import annotations

from collections.abc import Mapping

from ..config import Environment, ServiceName, normalize_overrides, resolve_base_url
from ..models.base import JsonValue
from ..models.generated.common import ConnectResponse
from .base import TypedClient


class ConnectivityClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_overrides: Mapping[ServiceName, str] | None = None,
    ):
        self._base_url_overrides = normalize_overrides(base_url_overrides)
        super().__init__(environment, "patient", access_token, timeout, self._base_url_overrides.get("patient"))

    def connect(self, service: ServiceName) -> ConnectResponse | None:
        original_service = self.service
        original_base_url = self.base_url
        self.service = service
        self.base_url = self._base_url_overrides.get(service) or resolve_base_url(self.environment, service)
        try:
            return self.model(ConnectResponse, self.get("/connect", auth=False))
        finally:
            self.service = original_service
            self.base_url = original_base_url


class StubServiceClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        service: ServiceName,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, service, None, timeout, base_url_override)

    def connect(self) -> ConnectResponse | None:
        return self.model(ConnectResponse, self.get("/connect", auth=False))

    def swagger_json(self) -> JsonValue:
        # The Swagger/OpenAPI document has no fixed SDK schema; it is returned
        # as-is under the documented ``JsonValue`` fallback in models/base.py.
        return self.get("/swagger.json", auth=False)

    @property
    def docs_url(self) -> str:
        return f"{self.base_url}/docs"
