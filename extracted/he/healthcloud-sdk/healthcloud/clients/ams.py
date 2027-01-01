import re
from collections.abc import Callable
from typing import Any
from urllib.parse import quote, urlsplit

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, SecretStr, ValidationError

from ..config import Environment
from ..errors import HealthCloudHTTPError, HealthCloudNetworkError
from ..models.ams_v2 import V2OwnedRun, V2PatientBindingRequest, V2PatientBindingResult, V2PublicAgents
from ..models.generated.ams import AmsApplicationAgentsResponse
from .base import TypedClient


class AmsPublicAgent(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)

    id: str = Field(min_length=1)
    name: str
    protocol: str = Field(min_length=1)


class AmsPublicAgentsResponse(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)

    agents: list[AmsPublicAgent] = Field(min_length=1, max_length=1)


def _public_origin(value: str) -> str:
    error = "An exact HTTP(S) Origin is required"
    if not isinstance(value, str) or not value.isascii() or any(mark in value for mark in ("*", ",", "\\")):
        raise ValueError(error)
    try:
        origin = AnyHttpUrl(value)
    except ValueError:
        raise ValueError(error) from None
    if (
        origin.username is not None
        or origin.password is not None
        or origin.path != "/"
        or origin.query is not None
        or origin.fragment is not None
        or value != str(origin).removesuffix("/")
    ):
        raise ValueError(error)
    return value


def _identifier(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 256
        or value != value.strip()
        or value in {".", ".."}
        or re.search(r"[\x00-\x1f\x7f]", value)
    ):
        raise ValueError("Invalid V2 identifier")
    return quote(value, safe="")


def _origin(value: str) -> str:
    valid = False
    if isinstance(value, str) and value.isascii() and not re.search(r"[\s\\\x00-\x1f\x7f]", value):
        try:
            parts = urlsplit(value)
            valid = (
                parts.scheme in {"https", "http"}
                and parts.username is None
                and parts.password is None
                and (parts.port is None or 1 <= parts.port <= 65535)
                and not parts.path
                and "?" not in value
                and "#" not in value
                and str(AnyHttpUrl(value)).removesuffix("/") == value
            )
        except ValueError, ValidationError:
            pass
    if not valid:
        raise ValueError("Invalid V2 origin")
    return value


def _v2_response[T: BaseModel](
    model: type[T], send: Callable[[], Any], *, admission: bool = False, binding: bool = False
) -> T:
    # Raise outside handlers: suppressed tracebacks alone still retain private
    # upstream exceptions through __context__.
    status = None
    network_failed = malformed = False
    try:
        value = send()
    except HealthCloudHTTPError as error:
        status = error.status_code
    except HealthCloudNetworkError:
        network_failed = True
    else:
        try:
            return model.model_validate(value)
        except ValidationError:
            malformed = True
    scope = "V2 patient binding" if binding else "V2 public entry"
    uncertainty = (
        "; binding outcome unknown; reconcile the original operation"
        if binding
        else ("; admission outcome unknown; do not automatically retry" if admission else "")
    )
    if status is not None:
        # The backend can refuse refreshed authority after the commit.
        suffix = uncertainty if binding and status in {401, 503} else ""
        raise HealthCloudHTTPError(status, scope + " unavailable" + suffix)
    if network_failed:
        raise HealthCloudNetworkError(scope + " transport failed" + uncertainty)
    if malformed:
        raise ValueError("Invalid " + scope + " response" + uncertainty)
    raise ValueError(scope + " unavailable")


def _uuid(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", value
    ):
        raise ValueError("Invalid V2 UUID")
    return value


def _patient_token(value: str | SecretStr) -> str:
    token = value.get_secret_value() if isinstance(value, SecretStr) else value
    if not isinstance(token, str) or not re.fullmatch(r"[!-~]{1,4096}", token):
        raise ValueError("Invalid V2 patient token")
    return token


class AmsClient(TypedClient):
    """Public application-agent discovery methods hosted by AMS Services."""

    def __init__(
        self,
        environment: Environment,
        timeout: float = 30.0,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "ams", timeout=timeout, base_url_override=base_url_override)

    def get_agents_for_tenant(self, tenant_id: str) -> AmsApplicationAgentsResponse:
        """GET /application/agents/{tenant_id} (public; no access token required)."""
        if not tenant_id:
            raise ValueError("tenant_id is required")
        tenant_id = quote(tenant_id, safe="")
        return self.get(f"/application/agents/{tenant_id}", auth=False)

    def discover_v2_agents(self, tenant_id: str, *, origin: str) -> V2PublicAgents:
        """Discover the selected V2 public entry; sends no bearer credentials."""
        tenant_id = _identifier(tenant_id)
        origin = _origin(origin)
        return _v2_response(
            V2PublicAgents,
            lambda: self.get(f"/public/tenants/{tenant_id}/agents", auth=False, headers={"Origin": origin}),
        )

    def create_v2_run(self, tenant_id: str, agent_id: str, *, origin: str) -> V2OwnedRun:
        """Issue once. A failed response may leave a committed run with an unknown claim."""
        tenant_id = _identifier(tenant_id)
        agent_id = _identifier(agent_id)
        origin = _origin(origin)
        return _v2_response(
            V2OwnedRun,
            lambda: self.post(
                f"/public/tenants/{tenant_id}/agents/{agent_id}/runs",
                auth=False,
                headers={"Origin": origin},
                json={},
            ),
            admission=True,
        )

    def bind_v2_patient(
        self,
        tenant_id: str,
        agent_id: str,
        run_id: str,
        request: V2PatientBindingRequest,
        *,
        patient_access_token: str | SecretStr,
        origin: str,
    ) -> V2PatientBindingResult:
        """Bind once using explicit patient authority; retry only the original command."""
        tenant_id = _identifier(tenant_id)
        agent_id = _identifier(agent_id)
        run_id = _uuid(run_id)
        origin = _origin(origin)
        token = _patient_token(patient_access_token)
        command = None
        try:
            command = V2PatientBindingRequest.model_validate(request)
        except ValidationError:
            pass
        if command is None:
            raise ValueError("Invalid V2 patient binding request")
        result = _v2_response(
            V2PatientBindingResult,
            lambda: self.post(
                f"/tenants/{tenant_id}/agents/{agent_id}/runs/{run_id}/patient-binding",
                auth=False,
                headers={"Origin": origin, "Authorization": f"Bearer {token}"},
                json={
                    "operation_id": command.operation_id,
                    "run_secret": command.run_secret.get_secret_value(),
                    "expected_last_turn_id": command.expected_last_turn_id,
                },
            ),
            binding=True,
        )
        if (
            result.run_id != run_id
            or result.operation_id != command.operation_id
            or result.last_turn_id != command.expected_last_turn_id
        ):
            raise ValueError("V2 patient binding outcome unknown; reconcile the original operation")
        return result

    def get_public_agents_for_tenant(self, tenant_id: str, *, origin: str) -> AmsPublicAgentsResponse:
        """Discover the eligible V2 public entry using an approved Origin.

        The tenant ID must be a string of 1 to 256 characters. The shared
        transport rejects standalone dot segments.
        """
        if not isinstance(tenant_id, str) or not tenant_id or len(tenant_id) > 256:
            raise ValueError("tenant_id must contain 1 to 256 characters")
        data = self.get(
            f"/public/tenants/{quote(tenant_id, safe='')}/agents",
            auth=False,
            headers={"Origin": _public_origin(origin)},
        )
        return AmsPublicAgentsResponse.model_validate(data)
