from __future__ import annotations

import json
import os
import re
import threading
import time
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, NoReturn
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from segmentstream._ontology_credentials import OntologyCredentials, bearer_value, ontology_url
from segmentstream._runtime_context import (
    _MAXIMUM_CONTEXT_BYTES,
    RuntimeContextError,
    RuntimeContextRefusedError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
    _RuntimeConnection,
    _RuntimeContext,
    _RuntimeContextPayload,
    _unique_object,
)

RUNTIME_BROKER_URL_ENV = "SEGMENTSTREAM_RUNTIME_BROKER_URL"
RUNTIME_GRANT_ENV = "SEGMENTSTREAM_RUNTIME_GRANT"
RUNTIME_RUN_ID_ENV = "SEGMENTSTREAM_RUN_ID"
MANAGED_CREDENTIAL_ENVIRONMENT = frozenset(
    {
        RUNTIME_BROKER_URL_ENV,
        RUNTIME_GRANT_ENV,
    }
)

_RUN_ID = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.I,
)
_MAXIMUM_ERROR_BYTES = 65_536
_BROKER_REQUEST_TIMEOUT_SECONDS = 285
#: What a step sees when the request for an evaluation got no answer at all.
EVALUATION_UNAVAILABLE = "Evaluation service is unavailable."


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(
        self,
        req: Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> None:
        del req, fp, code, msg, headers, newurl
        return None


class ManagedExecutionCredentialsProvider:
    """Lazily resolves run-scoped values through the SegmentStream broker."""

    def __init__(
        self,
        *,
        broker_url: str,
        grant: str,
        run_id: str,
    ) -> None:
        self._broker_url = _broker_url(broker_url)
        self._grant = _required_bounded(grant, name="runtime grant", maximum=16_384)
        if _RUN_ID.fullmatch(run_id) is None:
            raise RuntimeContextError("SegmentStream managed runtime configuration is invalid.")
        self._run_id = run_id.lower()
        self._secrets: dict[str, str] = {}
        self._connections: dict[str, _RuntimeConnection] = {}
        self._lock = threading.Lock()
        self._ontology_lock = threading.Lock()
        self._ontology_credentials: OntologyCredentials | None = None
        self._ontology_refresh_at = 0.0
        self._opener = build_opener(_NoRedirectHandler())

    @classmethod
    def from_environment(cls) -> ManagedExecutionCredentialsProvider:
        try:
            return cls(
                broker_url=os.environ[RUNTIME_BROKER_URL_ENV],
                grant=os.environ[RUNTIME_GRANT_ENV],
                run_id=os.environ[RUNTIME_RUN_ID_ENV],
            )
        except (KeyError, ValueError):
            raise RuntimeContextError(
                "SegmentStream managed runtime configuration is invalid."
            ) from None

    def get_secret(self, name: str) -> str:
        current = self._secrets.get(name)
        if current is not None:
            return current
        with self._lock:
            current = self._secrets.get(name)
            if current is None:
                context = self._resolve(connection_keys=(), secret_names=(name,))
                secret = context.secrets.get(name)
                if secret is None or context.connections or len(context.secrets) != 1:
                    raise RuntimeContextError(
                        "SegmentStream credential broker returned an invalid response."
                    )
                current = secret.value
                self._secrets[name] = current
            return current

    def get_connection_configuration(self, key: str) -> _RuntimeConnection:
        current = self._connections.get(key)
        if current is not None:
            return current
        with self._lock:
            current = self._connections.get(key)
            if current is None:
                context = self._resolve(connection_keys=(key,), secret_names=())
                current = context.connections.get(key)
                if current is None or context.secrets or len(context.connections) != 1:
                    raise RuntimeContextError(
                        "SegmentStream credential broker returned an invalid response."
                    )
                self._connections[key] = current
            return current

    def get_connection_request(self, key: str) -> tuple[str, dict[str, str]]:
        self.get_connection_configuration(key)
        return (
            f"{self._broker_url}/pipeline-runs/{self._run_id}/connections/{key}/request",
            {
                "X-SegmentStream-Runtime-Grant": self._grant,
            },
        )

    def get_ontology_credentials(self) -> OntologyCredentials:
        """Share one refresh across synchronous and asynchronous ontology clients."""
        with self._ontology_lock:
            current = self._ontology_credentials
            now = datetime.now(UTC)
            if (
                current is not None
                and current.expires_at is not None
                and now < current.expires_at
                and time.monotonic() < self._ontology_refresh_at
            ):
                return current
            current = self._issue_ontology_credentials()
            assert current.expires_at is not None
            remaining = (current.expires_at - datetime.now(UTC)).total_seconds()
            if remaining <= 0:
                raise RuntimeContextError("SegmentStream ontology credential has expired.")
            self._ontology_credentials = current
            # Short tokens near the run deadline still remain usable. Ordinary
            # five-minute tokens refresh sixty seconds before their expiration.
            self._ontology_refresh_at = time.monotonic() + max(remaining - 60, remaining / 2)
            return current

    def _issue_ontology_credentials(self) -> OntologyCredentials:
        request = Request(
            f"{self._broker_url}/pipeline-runs/{self._run_id}/ontology-token:issue",
            data=b"{}",
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-SegmentStream-Runtime-Grant": self._grant,
            },
        )
        try:
            with self._opener.open(request, timeout=_BROKER_REQUEST_TIMEOUT_SECONDS) as response:
                raw = response.read(65_537)
        except HTTPError as error:
            self._raise_ontology_error(error)
        except (OSError, URLError, TimeoutError) as error:
            raise RuntimeContextUnavailableError(
                "SegmentStream ontology credential broker is temporarily unavailable."
            ) from error
        try:
            if len(raw) > 65_536:
                raise ValueError("response too large")
            payload = json.loads(raw, object_pairs_hook=_unique_object)
            if not isinstance(payload, dict) or not all(
                isinstance(payload.get(key), str)
                for key in ("ontologyUrl", "accessToken", "expiresAt")
            ):
                raise ValueError("invalid response")
            expires_at = datetime.fromisoformat(payload["expiresAt"])
            if expires_at.tzinfo is None:
                raise ValueError("expiration must have a timezone")
            return OntologyCredentials(
                ontology_url(payload["ontologyUrl"], managed=True),
                bearer_value(payload["accessToken"]),
                expires_at.astimezone(UTC),
            )
        except (UnicodeDecodeError, ValueError, TypeError):
            raise RuntimeContextError(
                "SegmentStream ontology credential broker returned an invalid response."
            ) from None

    def _raise_ontology_error(self, error: HTTPError) -> NoReturn:
        payload = _error_payload(error)
        request_id = payload.get("requestId")
        reference = (
            f" (request {request_id})"
            if isinstance(request_id, str) and re.fullmatch(r"[\w-]{1,128}", request_id)
            else ""
        )
        if error.code == 409 and payload.get("error") == "ontology_runtime_upgrade_required":
            raise RuntimeContextRefusedError(
                "Upgrade @segmentstream/ontology to >=0.24.0 (stable) and redeploy "
                f"the workspace ontology before using managed ontology access{reference}."
            ) from None
        if error.code in {408, 429} or error.code >= 500:
            raise RuntimeContextUnavailableError(
                f"SegmentStream ontology credential broker is temporarily unavailable{reference}."
            ) from None
        raise RuntimeContextError(
            f"SegmentStream ontology credential broker rejected this execution{reference}."
        ) from None

    def ga4_request(self, key: str, operation: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        if operation not in {"describe", "query", "query/status"}:
            raise ValueError("Unsupported GA4 operation")
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        if len(body) > 1024 * 1024:
            raise RuntimeContextError("GA4 query request is too large.")
        request = Request(
            f"{self._broker_url}/pipeline-runs/{self._run_id}/connections/{key}/ga4/{operation}",
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-SegmentStream-Runtime-Grant": self._grant,
            },
        )
        try:
            with self._opener.open(request, timeout=_BROKER_REQUEST_TIMEOUT_SECONDS) as response:
                raw = response.read(_MAXIMUM_CONTEXT_BYTES + 1)
        except HTTPError as error:
            self._raise_broker_error(error)
        except (OSError, URLError, TimeoutError) as error:
            raise RuntimeContextUnavailableError("GA4 query service is unavailable.") from error
        if len(raw) > _MAXIMUM_CONTEXT_BYTES:
            raise RuntimeContextError("GA4 query response is too large.")
        try:
            result = json.loads(raw, object_pairs_hook=_unique_object)
        except (ValueError, UnicodeDecodeError) as error:
            raise RuntimeContextError("Invalid GA4 query response.") from error
        if not isinstance(result, dict):
            raise RuntimeContextError("Invalid GA4 query response.")
        return result

    def evaluation_request(self, key: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        request = Request(
            f"{self._broker_url}/pipeline-runs/{self._run_id}/connections/{key}/evaluate",
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-SegmentStream-Runtime-Grant": self._grant,
            },
        )
        try:
            with self._opener.open(request, timeout=_BROKER_REQUEST_TIMEOUT_SECONDS) as response:
                raw = response.read(_MAXIMUM_CONTEXT_BYTES + 1)
        except HTTPError as error:
            raise evaluation_failure(error) from None
        except (OSError, URLError, TimeoutError) as error:
            raise RuntimeContextUnavailableError(EVALUATION_UNAVAILABLE) from error
        return evaluation_answer(raw)

    def _resolve(
        self,
        *,
        connection_keys: tuple[str, ...],
        secret_names: tuple[str, ...],
    ) -> _RuntimeContext:
        body = json.dumps(
            {
                "connectionKeys": list(connection_keys),
                "secretNames": list(secret_names),
            },
            separators=(",", ":"),
        ).encode("utf-8")
        request = Request(
            f"{self._broker_url}/pipeline-runs/{self._run_id}/credentials:resolve",
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-SegmentStream-Runtime-Grant": self._grant,
            },
        )
        try:
            with self._opener.open(
                request,
                timeout=_BROKER_REQUEST_TIMEOUT_SECONDS,
            ) as response:
                payload = response.read(_MAXIMUM_CONTEXT_BYTES + 1)
        except HTTPError as error:
            self._raise_broker_error(error)
        except (OSError, URLError, TimeoutError) as error:
            raise RuntimeContextUnavailableError(
                "SegmentStream credential broker is temporarily unavailable."
            ) from error
        if len(payload) > _MAXIMUM_CONTEXT_BYTES:
            raise RuntimeContextError("SegmentStream credential broker response is too large.")
        try:
            decoded = json.loads(payload, object_pairs_hook=_unique_object)
            return _RuntimeContext(
                _RuntimeContextPayload.model_validate(decoded, by_alias=True, by_name=False)
            )
        except (UnicodeDecodeError, ValueError, TypeError):
            raise RuntimeContextError(
                "SegmentStream credential broker returned an invalid response."
            ) from None

    def _raise_broker_error(self, error: HTTPError) -> NoReturn:
        code = _error_payload(error).get("error")
        if error.code == 403 and code == "runtime_value_not_granted":
            raise RuntimeValueNotGrantedError(
                "The requested value was not granted to this SegmentStream execution."
            ) from None
        if error.code in {408, 429} or error.code >= 500:
            raise RuntimeContextUnavailableError(
                "SegmentStream credential broker is temporarily unavailable."
            ) from None
        raise RuntimeContextError(
            "SegmentStream credential broker rejected this execution."
        ) from None


def evaluation_failure(error: HTTPError) -> Exception:
    """The error a step sees for an evaluation SegmentStream answered with ``error``, the same
    for a managed run and a step of the deployed SegmentStream engine: a rejected request, a key
    not declared as an evaluation connection, one not granted, a refusing service (no retry can
    succeed) and a service briefly unavailable stay apart, each with SegmentStream's request
    reference."""
    payload = _error_payload(error)
    request_id = payload.get("requestId")
    reference = (
        f" (request {request_id})"
        if isinstance(request_id, str) and re.fullmatch(r"[\w-]{1,128}", request_id)
        else ""
    )
    if payload.get("error") == "connection_provider_refused":
        return RuntimeContextRefusedError(
            "Evaluation service is refusing requests, so retrying will not succeed; "
            f"contact SegmentStream support{reference}."
        )
    if error.code == 400:
        return ValueError(f"The evaluation was rejected; check its state and questions{reference}.")
    if error.code == 409:
        return RuntimeContextError(
            f"Declare this key as an EvaluationConnection and redeploy the workspace{reference}."
        )
    if error.code == 403:
        return RuntimeValueNotGrantedError(
            f"The evaluation connection was not granted to this SegmentStream execution{reference}."
        )
    if error.code in {408, 429} or error.code >= 500:
        return RuntimeContextUnavailableError(
            f"Evaluation service is temporarily unavailable{reference}."
        )
    return RuntimeContextError(f"Evaluation service rejected this execution{reference}.")


def evaluation_answer(raw: bytes) -> dict[str, Any]:
    """An evaluation's answer from the body SegmentStream returned, read no further than one
    byte past :data:`_MAXIMUM_CONTEXT_BYTES`, once it is a valid one: the same for a managed run
    and a step of the deployed SegmentStream engine."""
    if len(raw) > _MAXIMUM_CONTEXT_BYTES:
        raise RuntimeContextError("Evaluation response is too large.")
    try:
        result = json.loads(raw, object_pairs_hook=_unique_object)
    except (ValueError, UnicodeDecodeError) as error:
        raise RuntimeContextError("Invalid evaluation response.") from error
    if not isinstance(result, dict) or not isinstance(result.get("answers"), dict):
        raise RuntimeContextError("Invalid evaluation response.")
    return result


def _error_payload(error: HTTPError) -> Mapping[str, Any]:
    raw = error.read(_MAXIMUM_ERROR_BYTES + 1)
    if len(raw) > _MAXIMUM_ERROR_BYTES:
        return {}
    try:
        payload = json.loads(raw)
    except (UnicodeDecodeError, ValueError):
        return {}
    return payload if isinstance(payload, Mapping) else {}


def _broker_url(value: str) -> str:
    normalized = value.strip().rstrip("/")
    try:
        parsed = urlsplit(normalized)
        port = parsed.port
    except ValueError as error:
        raise ValueError("invalid broker URL") from error
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or (port is not None and not 1 <= port <= 65_535)
    ):
        raise ValueError("invalid broker URL")
    return normalized


def _required_bounded(value: str, *, name: str, maximum: int) -> str:
    if not value or len(value.encode("utf-8")) > maximum or "\0" in value:
        raise ValueError(f"invalid {name}")
    return value


__all__ = [
    "MANAGED_CREDENTIAL_ENVIRONMENT",
    "ManagedExecutionCredentialsProvider",
    "RUNTIME_BROKER_URL_ENV",
    "RUNTIME_GRANT_ENV",
]
