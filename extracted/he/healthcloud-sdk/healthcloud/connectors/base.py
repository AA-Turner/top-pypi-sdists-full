from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Literal, TypeVar

import httpx

from ..clients.base import TypedClient
from ..config import join_service_url
from ..errors import HealthCloudHTTPError, HealthCloudNetworkError
from ..models.base import ApiModel, to_api_dict, to_snake_case
from .models import ConnectorListResponse, ConnectorResponse

T = TypeVar("T", bound=ApiModel)

RequestEncoding = Literal["json", "form"]


class ConnectorClient(TypedClient):
    """Base class for all connector gateway clients.

    Extends TypedClient so all connector clients share the same ``model()``
    helper and ``body()`` serialiser used by first-party clients.

    Unlike the first-party APIClient, connector clients:
    - target a configurable gateway URL (not a resolved service URL)
    - carry per-connector constructor credentials in the POST body of every
      request — the gateway pops constructor-matching keys to instantiate
      the connector, then forwards the rest as method arguments.
    - authenticate the SDK caller via Bearer token (the gateway JWT) by
      default. Connector-specific credentials are never substituted for the
      HealthCloud bearer token in the gateway Authorization header.

    **Mode semantics** — the ``mode`` field in the POST body selects the
    upstream connector environment (``"sandbox"`` or ``"live"``).  When omitted the
    backend defaults to ``"sandbox"``.  Never force ``mode="live"`` inside
    the SDK; let callers opt in explicitly.

    **Base URL convention** — ``gateway_url`` always comes from
    ``resolve_base_url(environment, "connectors")`` (e.g.
    ``https://dev-api-connectors.health.cloud``), or from the
    ``connectors_gateway_url`` override on ``HCSDK``.  No connector client
    hard-codes a connector service hostname.

    **Error handling** — HTTP 4xx/5xx responses raise ``HealthCloudHTTPError``
    with ``status_code``, ``response_text``, and ``parsed_body`` (the parsed
    JSON dict if the body was valid JSON, ``None`` otherwise).  Transport
    failures (DNS, connection refused, timeout) raise ``HealthCloudNetworkError``
    with a descriptive message and the original exception as ``cause``.
    """

    #: Override in subclasses that require form-encoding (e.g. Athena Health).
    _request_encoding: RequestEncoding = "json"

    def __init__(
        self,
        gateway_url: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__("dev", "connectors", access_token, timeout, gateway_url)

    @staticmethod
    def _require_credentials(connector: str, **credentials: Any) -> None:
        """Fail fast when a required connector credential is missing.

        Credential values are never included in the exception message.
        """
        missing = [
            name
            for name, value in credentials.items()
            if value is None or (isinstance(value, str) and not value.strip())
        ]
        if missing:
            fields = ", ".join(sorted(missing))
            raise ValueError(f"Missing required credentials for {connector}: {fields}")

    @staticmethod
    def _validate_mode(mode: str) -> None:
        if mode not in {"sandbox", "live"}:
            raise ValueError('mode must be either "sandbox" or "live"')

    _SENSITIVE_CREDENTIAL_KEYS = frozenset(
        {
            "api_key",
            "auth_token",
            "basic_token",
            "client_secret",
            "password",
            "private_key",
            "secret",
            "secret_key",
            "token",
        }
    )

    def _sensitive_values(self) -> list[str]:
        values: list[str] = []
        creds = getattr(self, "_creds", {})
        for key, value in creds.items():
            if key in self._SENSITIVE_CREDENTIAL_KEYS and isinstance(value, str) and value:
                values.append(value)
        if self.access_token:
            values.append(self.access_token)
        return values

    def _redact_text(self, value: str) -> str:
        redacted = value
        for secret in self._sensitive_values():
            redacted = redacted.replace(secret, "[REDACTED]")
        return redacted

    def _redact_value(self, value: Any, key: str | None = None) -> Any:
        if key in self._SENSITIVE_CREDENTIAL_KEYS:
            return "[REDACTED]"
        if isinstance(value, dict):
            return {k: self._redact_value(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [self._redact_value(item) for item in value]
        if isinstance(value, str):
            return self._redact_text(value)
        return value

    # ------------------------------------------------------------------
    # Request helpers
    # ------------------------------------------------------------------

    def _headers(self, extra: Mapping[str, str] | None = None) -> dict[str, str]:
        out: dict[str, str] = {"Accept": "application/json"}
        if self.access_token:
            out["Authorization"] = f"Bearer {self.access_token}"
        if self._request_encoding == "json":
            out["Content-Type"] = "application/json"
        # form-encoded: let httpx set the correct Content-Type automatically
        if extra:
            out.update(dict(extra))
        return out

    def _merge(self, creds: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
        """Merge constructor credentials with extra per-call arguments.

        Configured connector values are used as defaults. Non-``None`` per-call
        arguments may override non-secret configuration values, which supports
        operations such as Athena department/provider overrides. Scoped secrets
        cannot be replaced through operation kwargs. ``None`` values are omitted.
        """
        merged = dict(creds)
        for key, value in extra.items():
            if value is None:
                continue
            if key in self._SENSITIVE_CREDENTIAL_KEYS and key in creds:
                # Operation kwargs must never replace scoped secrets.
                continue
            merged[key] = value
        normalized = to_snake_case(merged)
        return normalized if isinstance(normalized, dict) else merged

    def _merge_request(self, creds: dict[str, Any], request: ApiModel) -> dict[str, Any]:
        """Serialise a typed request model and merge constructor credentials.

        Always includes creds so gateway constructor-key routing works even
        when the caller passes a typed request object rather than kwargs.
        """
        serialised = to_api_dict(request) or {}
        if isinstance(serialised, dict):
            # ``extra`` is the documented vendor-opaque passthrough (see
            # models/base.py): when it is a mapping its keys are flattened into
            # the top level rather than nested, mirroring the TS SDK request
            # models' ``[key: string]: JsonValue`` index signatures.
            #
            # Precedence: opaque ``extra`` keys are applied FIRST, then the
            # declared (typed) request fields on top, so an explicit typed
            # field can never be silently clobbered by an ``extra`` collision.
            extra = serialised.pop("extra", None)
            if isinstance(extra, dict):
                merged_fields = dict(extra)
                merged_fields.update(serialised)
                serialised = merged_fields
        # Creds override matching fields in the serialised request so the
        # gateway always gets the constructor keys it needs.
        merged = dict(serialised)
        merged.update({k: v for k, v in creds.items() if v is not None})
        normalized = to_snake_case(merged)
        return normalized if isinstance(normalized, dict) else merged

    def _post_raw(self, path: str, body: dict[str, Any]) -> Any:
        """POST to the gateway and return the raw JSON/text response.

        Raises
        ------
        HealthCloudHTTPError
            On HTTP 4xx or 5xx responses.  ``parsed_body`` is set to the
            parsed JSON dict when the body is valid JSON, ``None`` otherwise.
            The ``{"error": "..."}`` gateway error format is preserved in
            ``parsed_body``.
        HealthCloudNetworkError
            On transport-level failures: DNS resolution errors, connection
            refused, or request timeouts.
        """
        url = join_service_url(self.base_url, path)
        headers = self._headers()
        try:
            if self._request_encoding == "form":
                resp = self._client.post(url, data=body, headers=headers)
            else:
                resp = self._client.post(url, json=body, headers=headers)
        except httpx.TimeoutException as exc:
            raise HealthCloudNetworkError(f"Request timed out: POST {url}", cause=exc) from exc
        except httpx.ConnectError as exc:
            raise HealthCloudNetworkError(f"Connection error: POST {url}", cause=exc) from exc
        except httpx.TransportError as exc:
            raise HealthCloudNetworkError(f"Transport error: POST {url}", cause=exc) from exc

        if 300 <= resp.status_code < 400:
            raise HealthCloudHTTPError(resp.status_code, "Service redirects are not allowed")
        if resp.status_code >= 400:
            parsed: Any = None
            try:
                parsed = to_snake_case(resp.json())
            except Exception:
                pass
            safe_text = self._redact_text(resp.text)
            safe_parsed = self._redact_value(parsed) if parsed is not None else None
            detail = safe_parsed if safe_parsed is not None else safe_text
            raise HealthCloudHTTPError(
                resp.status_code,
                f"Connector gateway error {resp.status_code}: {detail}",
                response_text=safe_text,
                parsed_body=safe_parsed,
            )
        if not resp.content:
            return None
        try:
            return to_snake_case(resp.json())
        except Exception:
            return resp.text

    @staticmethod
    def _make_path(connector_slug: str, method_slug: str) -> str:
        """Build the canonical gateway path for a connector method.

        Both slugs must use kebab-case (e.g. ``"google-places"``,
        ``"nearby-search"``).  The resulting path conforms to the
        Connectors API contract: ``/connectors/{connector-slug}/{method-slug}``.

        Examples::

            ConnectorClient._make_path("anthropic", "message")
            # → "/connectors/anthropic/message"

            ConnectorClient._make_path("google-places", "nearby-search")
            # → "/connectors/google-places/nearby-search"

            ConnectorClient._make_path("sendgrid", "send-email")
            # → "/connectors/sendgrid/send-email"
        """
        return f"/connectors/{connector_slug}/{method_slug}"

    def _post_one(self, path: str, body: dict[str, Any]) -> ConnectorResponse:
        """POST and wrap the result in a ConnectorResponse."""
        raw = self._post_raw(path, body)
        return ConnectorResponse.from_dict(raw)

    def _post_list(self, path: str, body: dict[str, Any]) -> ConnectorListResponse:
        """POST and wrap the result in a ConnectorListResponse."""
        raw = self._post_raw(path, body)
        return ConnectorListResponse.from_dict(raw)
