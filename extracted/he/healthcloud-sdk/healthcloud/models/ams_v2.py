"""Native V2 public entry receipts; ownership claims stay private."""

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, SecretStr, TypeAdapter, field_validator, model_validator

_UUIDString = Annotated[str, Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")]


class _V2Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, hide_input_in_errors=True)


class V2PublicAgent(_V2Model):
    id: str = Field(min_length=1, max_length=256)
    name: str = Field(min_length=1, max_length=1024)
    protocol: str = Field(min_length=1, max_length=128)


class V2PublicAgents(_V2Model):
    agents: list[V2PublicAgent]


class V2OwnedRun(_V2Model):
    # The server adds fields over time (guest_session_id, services #2035); the
    # admission receipt must not fail on them after the run was committed.
    model_config = ConfigDict(extra="ignore")

    run_id: str = Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
    run_secret: SecretStr = Field(repr=False)
    protocol: str = Field(min_length=1, max_length=128)
    guest_session_id: str | None = Field(default=None, min_length=1, max_length=256)

    @field_validator("run_secret")
    @classmethod
    def private_claim(cls, value: SecretStr) -> SecretStr:
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", value.get_secret_value()):
            raise ValueError("Invalid V2 ownership claim")
        return value


class V2PatientBindingRequest(_V2Model):
    model_config = ConfigDict(revalidate_instances="always")

    operation_id: _UUIDString
    run_secret: SecretStr = Field(repr=False)
    expected_last_turn_id: _UUIDString | None

    @field_validator("run_secret")
    @classmethod
    def private_claim(cls, value: SecretStr) -> SecretStr:
        return V2OwnedRun.private_claim(value)


class V2PatientBindingResult(_V2Model):
    status: Literal["bound"]
    run_id: _UUIDString
    operation_id: _UUIDString
    patient_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,160}$", repr=False)
    last_turn_id: _UUIDString | None


class V2SocketEvent(_V2Model):
    type: str = Field(min_length=1, max_length=128, repr=False)
    payload: dict[str, JsonValue] = Field(repr=False)


class V2SocketAuth(_V2Model):
    runtime: Literal["dbos"]
    run_id: _UUIDString = Field(repr=False)
    patient_id: str | None = Field(repr=False)
    protocol: str
    signin_outcome: JsonValue = Field(repr=False)
    booking_outcome: JsonValue = Field(default=None, repr=False)
    insurance_outcome: JsonValue = Field(default=None, repr=False)
    pharmacy_outcome: JsonValue = Field(default=None, repr=False)
    response_suggestions: JsonValue = Field(default=None, repr=False)
    last_turn_id: _UUIDString | None = Field(repr=False)
    last_event_seq: int = Field(ge=0, le=2**63 - 1)
    pending_actions: list[dict[str, JsonValue]] = Field(repr=False)
    agent_ids: list[str] = Field(repr=False)
    agent_names: dict[str, str] = Field(repr=False)


class V2SocketHistory(_V2Model):
    messages: list[dict[str, JsonValue]] = Field(repr=False)
    complete: bool


class V2SocketReplay(_V2Model):
    events: list[V2SocketEvent] = Field(repr=False)
    complete: bool


class V2SocketBootstrap(_V2Model):
    auth: V2SocketAuth = Field(repr=False)
    history: V2SocketHistory = Field(repr=False)
    replay: V2SocketReplay = Field(repr=False)


class _V2CommandModel(_V2Model):
    model_config = ConfigDict(revalidate_instances="always")


class V2SocketCapabilities(_V2CommandModel):
    """Only actions the caller's terminal host actually renders and handles."""

    supported_actions: tuple[Literal["login", "slot_picker", "confirm"], ...] = Field(min_length=1, max_length=3)

    @model_validator(mode="after")
    def unique(self):
        if len(set(self.supported_actions)) != len(self.supported_actions):
            raise ValueError("Duplicate V2 action capability")
        return self


class V2CTAConfirmation(_V2CommandModel):
    offer_id: str = Field(pattern=r"^[0-9a-f]{32}$", repr=False)
    action: str = Field(pattern=r"^[a-z0-9_-]{1,128}$", repr=False)
    option_id: str = Field(repr=False)

    @model_validator(mode="after")
    def exact_choice(self):
        if self.option_id not in {self.offer_id + ":yes", self.offer_id + ":no"}:
            raise ValueError("Invalid V2 CTA choice")
        return self


class V2ChatPayload(_V2CommandModel):
    content: str = Field(min_length=1, max_length=16384, repr=False)
    turn_id: _UUIDString = Field(repr=False)
    previous_turn_id: _UUIDString | None = Field(default=None, repr=False)
    cta_confirmation: V2CTAConfirmation | None = Field(default=None, repr=False)

    @model_validator(mode="after")
    def ordered(self):
        if self.turn_id == self.previous_turn_id or (
            self.cta_confirmation is not None and self.previous_turn_id is None
        ):
            raise ValueError("Invalid V2 command predecessor")
        return self


class V2ChatCommand(_V2CommandModel):
    type: Literal["chat"] = "chat"
    payload: V2ChatPayload = Field(repr=False)


class V2ActionPayload(_V2CommandModel):
    action_id: _UUIDString = Field(repr=False)
    status: Literal["completed", "cancelled", "failed"]
    data: dict[str, JsonValue] = Field(repr=False)
    operation: Literal["confirm", "status"] | None = None
    turn_id: _UUIDString = Field(repr=False)
    previous_turn_id: _UUIDString = Field(repr=False)

    @model_validator(mode="after")
    def selected_terms(self):
        if self.turn_id == self.previous_turn_id:
            raise ValueError("Invalid V2 command predecessor")
        if "proposal_id" in self.data:
            if set(self.data) != {"proposal_id", "approved"}:
                raise ValueError("Invalid V2 booking terms")
            TypeAdapter(_UUIDString).validate_python(self.data["proposal_id"], strict=True)
            approval = self.data["approved"]
            if self.operation == "status":
                if self.status != "completed" or approval is not None:
                    raise ValueError("Invalid V2 booking status lookup")
            elif type(approval) is not bool or (self.status != "completed" and approval):
                raise ValueError("Invalid V2 booking consent")
        elif (
            self.operation is not None
            or (
                self.status == "completed"
                and (
                    set(self.data) != {"slot_id"}
                    or not isinstance(self.data["slot_id"], str)
                    or not 1 <= len(self.data["slot_id"]) <= 256
                )
            )
            or (self.status != "completed" and self.data)
        ):
            raise ValueError("Invalid V2 slot terms")
        return self


class V2ActionCommand(_V2CommandModel):
    type: Literal["action_result"] = "action_result"
    payload: V2ActionPayload = Field(repr=False)


class V2TurnAck(_V2CommandModel):
    turn_id: _UUIDString = Field(repr=False)
    event_seq: int = Field(ge=0, le=2**63 - 1)
