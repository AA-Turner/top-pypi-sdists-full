"""Narrow HTTP adapter for the Session control-plane procedures."""

import functools
from collections.abc import Mapping
from dataclasses import dataclass
from types import TracebackType
from typing import Any, Final, Self

import httpx
from pydantic import BaseModel, ConfigDict, JsonValue, TypeAdapter, ValidationError

from ..agents.control_plane import (
    SendAgentMessageEncryptedRequest,
    SendAgentMessageRequest,
    SendAgentTaskEncryptedRequest,
    SendAgentTaskRequest,
    SendSessionCommandRequest,
    SessionControlPlaneError,
    SessionLoss,
)
from ..agents.models import ChildSessionStartRequest, StartSessionRequest, StartSessionResult
from ..completion.retry import provider_error_detail
from ..http import build_ssl_context
from ..logging import get_logger
from ..session.commands import SessionCommandResult

logger = get_logger(__name__)

_COMMAND_RESULT_ADAPTER: TypeAdapter[SessionCommandResult] = TypeAdapter(SessionCommandResult)


class _TurnLineageRefusedError(SessionControlPlaneError):
    """A Session API before the Turn lineage refused a request for it: a 422 validation error
    whose ``loc`` names ``turn_lineage``. It changed nothing."""


@dataclass(frozen=True)
class SessionControlPlaneProcedure:
    """A procedure of the Session control plane, posted to ``{procedure root}/{name}``.

    Each procedure is a module-level constant of the code that sends it, as ``START_SESSION``
    and ``SEND_COMMAND`` below, and ``SessionControlPlaneClient.post_procedure`` is the only
    way to send one.
    """

    name: str


START_SESSION: Final = SessionControlPlaneProcedure("start_session")
SEND_COMMAND: Final = SessionControlPlaneProcedure("send_command")


class SessionControlPlaneClient:
    """An HTTP client on a Session control plane's procedure root, such as
    ``https://api.example/v2/agents/session-control-plane``. Its one send is ``post_procedure``.
    """

    def __init__(
        self,
        *,
        base_url: str,
        timeout: float,
        headers: Mapping[str, str] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._http = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=timeout,
            verify=build_ssl_context(),
            transport=transport,
        )

    async def __aenter__(self) -> Self:
        await self._http.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._http.__aexit__(exc_type, exc, traceback)

    async def post_procedure(
        self, procedure: SessionControlPlaneProcedure, **kwargs: Any
    ) -> httpx.Response:
        """Post ``procedure``; ``kwargs`` go to ``httpx.AsyncClient.post``."""

        return await self._http.post(f"/{procedure.name}", **kwargs)


class _ProcedureError(BaseModel):
    model_config = ConfigDict(extra="ignore")
    code: str
    message: str
    retryable: bool = False
    # Read apart from the code, so a loss shape this worker does not know keeps the code.
    session_loss: JsonValue = None


class _ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    detail: _ProcedureError


def _session_loss(value: JsonValue) -> SessionLoss | None:
    if value is None:
        return None
    try:
        return SessionLoss.model_validate(value, extra="ignore")
    except ValidationError as error:
        logger.warning(
            "Ignoring unreadable Session loss in a procedure error",
            error=str(error),
            error_type=type(error).__name__,
        )
        return None


def procedure_body(request: BaseModel) -> dict[str, JsonValue]:
    """The JSON body of a Session procedure, without the fields that hold an empty default.

    The Session API refuses fields it does not know. Leaving out a field that holds None,
    False or an empty value lets an older Session API read a request whose newer fields are
    unused, and read each left-out field as the same default. A field whose default is not
    empty is always written, so a Session API with another default never applies its own.
    So never change a field's default to or from an empty value: add a new field instead.
    """
    body = request.model_dump(mode="json")
    _drop_empty_defaults(request, body)
    return body


def _drop_empty_defaults(value: object, dumped: JsonValue) -> None:
    # One pass over the dumped body: a Pydantic exclude with one entry per list item costs
    # time quadratic in the list, such as a forked child's copied conversation.
    if isinstance(value, BaseModel):
        if isinstance(dumped, dict):
            _drop_empty_model_fields(value, dumped)
        return
    if isinstance(value, list | tuple) and isinstance(dumped, list):
        for item, dumped_item in zip(value, dumped, strict=True):
            _drop_empty_defaults(item, dumped_item)
        return
    if isinstance(value, dict) and isinstance(dumped, dict):
        for key, item in value.items():
            if key in dumped:
                _drop_empty_defaults(item, dumped[key])


def _drop_empty_model_fields(model: BaseModel, dumped: dict[str, JsonValue]) -> None:
    model_type = type(model)
    empty_defaults = _empty_defaults(model_type)
    by_alias = model_type.model_config.get("serialize_by_alias", False)
    for name, field in model_type.model_fields.items():
        key = (field.serialization_alias or name) if by_alias else name
        if key not in dumped:
            continue
        value = getattr(model, name)
        if name in empty_defaults and value == empty_defaults[name]:
            del dumped[key]
            continue
        _drop_empty_defaults(value, dumped[key])


@functools.cache
def _empty_defaults(model_type: type[BaseModel]) -> dict[str, object]:
    # A model with its own serializer decides which of its fields it writes, such as a partial
    # layer that keeps an explicit null to tell it from an inherited value.
    if model_type.__pydantic_decorators__.model_serializers:
        return {}
    return {
        name: default
        for name, field in model_type.model_fields.items()
        if not field.is_required()
        and _is_empty(default := field.get_default(call_default_factory=True))
    }


def _is_empty(value: object) -> bool:
    if value is None or value is False:
        return True
    return isinstance(value, str | bytes | list | tuple | dict | set | frozenset) and not value


def project_start_session_request(request: StartSessionRequest) -> StartSessionRequest:
    definition = request.definition
    sandbox = definition.sandbox
    if sandbox is not None:
        sandbox = sandbox.model_copy(
            update={
                "options": {
                    key: value
                    for key, value in sandbox.options.items()
                    if key != "vibe.connector_auth.v1"
                }
            }
        )
    return request.model_copy(
        update={"definition": definition.model_copy(update={"sandbox": sandbox})}
    )


class HttpSessionControlPlane:
    """Construct inside the Host's I/O boundary; retain no client in Session state.

    ``base_url`` is the procedure root, such as
    ``https://api.example/v2/agents/session-control-plane``; each procedure is
    posted below it. Responses come from a Session API that may be newer than this
    worker, so fields it does not know are ignored. Requests stay strict.

    The Session API has no count procedure: its Turn-starting procedures enforce
    the tree's child Turn limit themselves, so this adapter offers no
    ``count_active``.
    """

    def __init__(self, *, base_url: str, headers: Mapping[str, str]) -> None:
        self._base_url = base_url.rstrip("/")
        self._headers = dict(headers)

    async def start_session(self, request: ChildSessionStartRequest) -> StartSessionResult:
        return StartSessionResult.model_validate(
            await self._post(START_SESSION, request), extra="ignore"
        )

    async def send_command(self, request: SendSessionCommandRequest) -> SessionCommandResult:
        try:
            answer = await self._post(SEND_COMMAND, request)
        except _TurnLineageRefusedError:
            # A Session API before the Turn lineage refuses the request whole, as one it cannot
            # read, and changes nothing: send it again without the lineage, which is telemetry only.
            # Any other refusal is the caller's to read.
            if (
                not isinstance(
                    request,
                    SendAgentMessageRequest
                    | SendAgentTaskRequest
                    | SendAgentMessageEncryptedRequest
                    | SendAgentTaskEncryptedRequest,
                )
                or request.turn_lineage is None
            ):
                raise
            logger.warning(
                "Session API refused the Turn lineage; sending the request again without it",
                request_type=request.type,
                command_id=str(request.command_id),
            )
            answer = await self._post(
                SEND_COMMAND, request.model_copy(update={"turn_lineage": None})
            )
        return _COMMAND_RESULT_ADAPTER.validate_python(answer, extra="ignore")

    async def _post(self, procedure: SessionControlPlaneProcedure, request: BaseModel) -> object:
        if isinstance(request, StartSessionRequest):
            request = project_start_session_request(request)
        async with SessionControlPlaneClient(
            base_url=self._base_url, headers=self._headers, timeout=60
        ) as client:
            response = await client.post_procedure(procedure, json=procedure_body(request))
        if 400 <= response.status_code < 500:
            try:
                error = _ErrorResponse.model_validate(response.json()).detail
            except ValueError:
                # Not a procedure error, such as a request validation error. Its
                # reason, without echoed request values, says what was wrong.
                message = f"Session API rejected {procedure.name} (HTTP {response.status_code})"
                if detail := provider_error_detail(response.text):
                    message = f"{message}: {detail}"
                if _refuses_turn_lineage(response):
                    raise _TurnLineageRefusedError(
                        "session_procedure_rejected", message, settled=True
                    ) from None
                raise SessionControlPlaneError(
                    "session_procedure_rejected", message, settled=True
                ) from None
            # The Session API answered, so even a retryable refusal changed nothing.
            raise SessionControlPlaneError(
                error.code,
                error.message,
                retryable=error.retryable,
                settled=True,
                session_loss=_session_loss(error.session_loss),
            )
        response.raise_for_status()
        return response.json()


def _refuses_turn_lineage(response: httpx.Response) -> bool:
    """Whether a 4xx is a validation error, as FastAPI answers one, that names ``turn_lineage`` in
    a ``loc``."""
    if response.status_code != httpx.codes.UNPROCESSABLE_ENTITY:
        return False
    try:
        body = response.json()
    except ValueError:
        return False
    match body:
        case {"detail": [*errors]}:
            return any(
                isinstance(error, dict)
                and isinstance(loc := error.get("loc"), list)
                and "turn_lineage" in loc
                for error in errors
            )
        case _:
            return False
