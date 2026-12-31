"""Portable child identities and prepared commands; no execution handles live here."""

from typing import Annotated, Literal
from uuid import UUID, uuid5

from pydantic import (
    ConfigDict,
    Discriminator,
    Field,
    JsonValue,
    Tag,
    field_validator,
    model_validator,
)

from ...core import protocol as core_protocol
from ...session_values import (
    EXPERIMENTAL,
    MAX_FORKED_TURNS,
    EncryptedValue,
    SubagentContext,
    sealed_variant,
)
from ..model import RuntimeModel
from ..session.definition import SessionDefinition


class SpawnArguments(RuntimeModel):
    name: str = Field(min_length=1)
    message: str = Field(min_length=1)
    config_name: str | None = Field(default=None, min_length=1)
    # A generic child's instructions; Core requires them for a fresh child without
    # `config_name`, and rejects them with one.
    instructions: str | None = Field(default=None, min_length=1)
    context: SubagentContext = "fresh"

    @property
    def replacement_instructions(self) -> str | None:
        """The instructions that replace the parent's, or None to keep the parent's.

        A forked generic child keeps its parent's instructions, so its prompt prefix stays
        the parent's and the parent's cached prefix serves it.
        """
        return self.instructions if self.context == "fresh" else None

    @property
    def first_message(self) -> str:
        """The child's first message: a fork's instructions follow the copied conversation."""
        if self.context == "fresh" or self.instructions is None:
            return self.message
        return f"{self.message}\n\nInstructions for this task:\n{self.instructions}"

    @model_validator(mode="before")
    @classmethod
    def _migrate_saved_fork_turns(cls, value: object) -> object:
        """A saved spawn from before ``context`` selects its Turns with ``fork_turns``."""
        if not isinstance(value, dict) or "context" in value or "fork_turns" not in value:
            return value
        saved = dict(value)
        fork_turns = saved.pop("fork_turns")
        if fork_turns == "none":
            saved["context"] = "fresh"
        elif isinstance(fork_turns, str) and fork_turns.isascii() and fork_turns.isdigit():
            # fork_turns had no upper limit, and Core copied every Turn for a count above it.
            turns = int(fork_turns)
            saved["context"] = {
                "mode": "forked",
                "turns": turns if turns <= MAX_FORKED_TURNS else "all",
            }
        else:
            saved["context"] = {"mode": "forked", "turns": fork_turns}
        return saved

    @field_validator("name")
    @classmethod
    def validate_alias(cls, value: str) -> str:
        if "/" in value or value in {".", ".."}:
            raise ValueError("Agent name must be one path segment other than dot or double-dot")
        return value


def resolve_agent_path(caller_path: str, agent_path: str) -> str:
    """An absolute path is kept; a relative one is resolved below the caller."""
    return agent_path if agent_path.startswith("/") else f"{caller_path}/{agent_path}"


class SendMessageArguments(RuntimeModel):
    agent_path: str = Field(min_length=1)
    message: str = Field(min_length=1)

    def recipient_path(self, caller_path: str) -> str:
        return resolve_agent_path(caller_path, self.agent_path)


class InterruptArguments(RuntimeModel):
    agent_path: str = Field(min_length=1)
    reason: str | None = Field(default=None, min_length=1)

    @model_validator(mode="before")
    @classmethod
    def _migrate_saved_name(cls, value: object) -> object:
        """A saved interrupt from before ``agent_path`` names the direct child."""
        if isinstance(value, dict) and "agent_path" not in value and "name" in value:
            saved = dict(value)
            saved["agent_path"] = saved.pop("name")
            return saved
        return value

    def child_name(self, caller_path: str) -> str | None:
        """The direct child's name, or None when the path names another agent."""
        parent, _, name = resolve_agent_path(caller_path, self.agent_path).rpartition("/")
        return name if parent == caller_path and name not in {"", ".", ".."} else None


class AgentTopology(RuntimeModel):
    session_id: UUID
    root_session_id: UUID
    parent_session_id: UUID | None = None
    agent_path: str


class KoyebRootSandboxReference(RuntimeModel):
    """Borrowed environment identity, never provisioning configuration or credentials."""

    provider: Literal["koyeb"] = "koyeb"
    sandbox_id: str = Field(min_length=1)
    service_id: UUID
    workdir: str = Field(min_length=1)
    # Proves the root owns a pool sandbox, as its name cannot; omitted when unset for older readers.
    claim_id: str | None = Field(default=None, min_length=1, exclude_if=lambda value: value is None)


class BlokhusRootSandboxReference(RuntimeModel):
    """Borrowed Blokhus environment identity: Blokhus names a sandbox by its ID alone."""

    provider: Literal["blokhus"]
    sandbox_id: str = Field(min_length=1)
    workdir: str = Field(min_length=1)
    # Blokhus serves a sandbox only to the identity that created it, so a child attaches as this
    # one. Left out at "deployment", the identity of every root before "auto", for older readers.
    run_as: Literal["deployment", "auto"] = Field(
        default="deployment", exclude_if=lambda value: value == "deployment"
    )


def _root_sandbox_provider(value: object) -> str:
    # A Koyeb reference serialized before this union existed may omit its provider.
    if isinstance(value, dict):
        return str(value.get("provider", "koyeb"))
    return str(getattr(value, "provider", "koyeb"))


RootSandboxReference = Annotated[
    Annotated[KoyebRootSandboxReference, Tag("koyeb")]
    | Annotated[BlokhusRootSandboxReference, Tag("blokhus")],
    Discriminator(_root_sandbox_provider),
]


class ChildLayer(RuntimeModel):
    """One spawn on the path from the root: what a parent chose for the child it spawned."""

    config_name: str | None = Field(default=None, min_length=1)
    instructions: str | None = Field(default=None, min_length=1)


class ChildLineage(RuntimeModel):
    """How a Session's definition derives from its tree's root definition.

    A definition crosses process boundaries inside a request that its sender wrote. A Host that
    runs a child in another process derives the child's definition again from its own root
    definition and this lineage, and runs that: from the request it takes only the state the
    parent's runtime settled at open, never configuration. The lineage holds only choices a
    parent makes at spawn, never configuration either.

    ``root_customization`` is the Host's own per-Session customization of the root, opaque to
    the Runtime, so that a child derives from the same root its tree started with.
    """

    root_customization: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    root_enabled_tools: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    layers: tuple[ChildLayer, ...] = ()

    def then(self, *, config_name: str | None, instructions: str | None) -> "ChildLineage":
        """The lineage of a child this Session spawns."""
        return self.model_copy(
            update={
                "layers": (
                    *self.layers,
                    ChildLayer(config_name=config_name, instructions=instructions),
                )
            }
        )


class ChildStartIdentity(RuntimeModel):
    """The identity of a new child Session and its place in the tree.

    A child start request starts with these fields, plain or encrypted.
    """

    session_id: UUID
    parent_session_id: UUID
    root_session_id: UUID
    agent_path: str
    name: str
    config_name: str | None = None


class StartSessionRequest(ChildStartIdentity):
    """Saved once before submission; service verifies lineage against the parent.

    ``session_inputs`` are the parent's journaled Session inputs. The child
    starts with them exactly as a root starts with its caller's inputs; control
    planes pass them to that start and never store them.

    ``lineage`` is None only in a request saved before it was recorded; a Host that derives
    the child's definition refuses such a request.
    """

    context: SubagentContext | None = None
    """What the child started from; None in a request saved before it was recorded."""
    operation_id: UUID
    command_id: UUID
    turn_id: UUID
    message: str
    configuration_revision: Annotated[int, Field(ge=0)]
    definition: SessionDefinition
    conversation: core_protocol.ConversationSeed = Field(
        default_factory=core_protocol.ConversationSeed
    )
    sandbox: RootSandboxReference | None = None
    concurrent_child_turn_limit: Annotated[int, Field(gt=0)]
    session_inputs: dict[str, JsonValue] = Field(default_factory=dict)
    # Written only when set, so a peer on an older Runtime still reads requests without it.
    lineage: ChildLineage | None = Field(default=None, exclude_if=lambda value: value is None)


class EncryptedStartSessionRequest(ChildStartIdentity):
    """A ``StartSessionRequest`` of an encrypted Session, with the child's content sealed.

    The parent's worker sends it instead of the request. ``encrypted`` holds the whole
    ``StartSessionRequest`` as JSON. Only the fields that the control plane reads stay in plain
    text: the child's identity and place in the tree, its first operation, command and Turn ids, and
    its child Turn limit. Every other field, such as the message, definition, conversation, Session
    inputs, context, sandbox and lineage, is only in ``encrypted``. The plain-text fields repeat the
    sealed ones. The control plane sets ``concurrent_child_turn_limit`` from the tree's policy, so
    the child uses its plain-text value.

    This model is experimental: a minor release can change it without a compatibility path.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    operation_id: UUID
    command_id: UUID
    turn_id: UUID
    concurrent_child_turn_limit: Annotated[int, Field(gt=0)]
    encrypted: EncryptedValue


type ChildSessionStartRequest = Annotated[
    Annotated[StartSessionRequest, Tag("plain")]
    | Annotated[EncryptedStartSessionRequest, Tag("encrypted")],
    Discriminator(sealed_variant),
]
"""A child Session start: a ``StartSessionRequest``, or, in an encrypted Session, an
``EncryptedStartSessionRequest`` (experimental)."""


class StartSessionResult(RuntimeModel):
    session_id: UUID


class ProvisioningChild(RuntimeModel):
    type: Literal["provisioning"] = "provisioning"
    action_id: str
    request: StartSessionRequest
    # Set when the host said the child Session ended before the spawn settled. The spawn's
    # admission then makes the child unavailable instead of running. Written only when set.
    session_end_error: str | None = Field(default=None, exclude_if=lambda error: error is None)


class RunningChild(RuntimeModel):
    type: Literal["running"] = "running"
    name: str
    config_name: str | None = None
    session_id: UUID
    agent_path: str
    turn_id: str


class IdleChild(RuntimeModel):
    type: Literal["idle"] = "idle"
    name: str
    config_name: str | None = None
    session_id: UUID
    agent_path: str
    turn_id: str


class FailedChild(RuntimeModel):
    """A failed Turn does not close the child Session to later work."""

    type: Literal["turn_failed"] = "turn_failed"
    name: str
    config_name: str | None = None
    session_id: UUID
    agent_path: str
    turn_id: str
    error: str


class UnavailableChild(RuntimeModel):
    """Authoritative Session loss, separate from the last known Turn outcome."""

    type: Literal["unavailable"] = "unavailable"
    name: str
    config_name: str | None = None
    session_id: UUID
    agent_path: str
    turn_id: str
    error: str


class PendingChildMessage(RuntimeModel):
    """Exact candidate and observed Turn identities for one unfinished send."""

    action_id: str
    child_name: str
    observed_turn_id: str
    proposed_turn_id: str


class PendingChildInterrupt(RuntimeModel):
    """An exact target retained until its Action or abandonment settles."""

    action_id: str
    child_name: str
    session_id: UUID
    turn_id: str
    command_id: UUID


type AgentMutationPhase = Literal["start_session", "send_command"]


class ChildTerminalFact(RuntimeModel):
    session_id: UUID
    turn_id: str
    outcome: Literal["completed", "failed", "cancelled"]
    parent_interruption_id: UUID | None = None
    error: str | None = None


class UnconfirmedChild(RuntimeModel):
    """An ended spawn whose alias cannot safely be reused; no request payload remains."""

    type: Literal["unconfirmed"] = "unconfirmed"
    name: str
    session_id: UUID
    # The first Turn the spawn asked the child to run, kept when the spawn failed because of
    # its child (`_spawn_failed_because_of_child` in child_operations/state.py decides it): the
    # child's end fails it as it fails a running child's Turn. Written only when set.
    lost_turn_id: str | None = Field(default=None, exclude_if=lambda turn_id: turn_id is None)
    # Set once this Session learned that the child Session ended; no later end fails a Turn.
    # Written only when set.
    session_end_error: str | None = Field(default=None, exclude_if=lambda error: error is None)


class DeliveredAgentResult(RuntimeModel):
    status: Literal["delivered"] = "delivered"


class UndeliverableAgentResult(RuntimeModel):
    status: Literal["undeliverable"] = "undeliverable"
    reason: Literal["admission_rejected", "host_delivery_failed", "capacity_exceeded"]


type AgentResultDeliveryOutcome = Annotated[
    DeliveredAgentResult | UndeliverableAgentResult, Field(discriminator="status")
]


type ChildRecord = Annotated[
    ProvisioningChild
    | RunningChild
    | IdleChild
    | FailedChild
    | UnavailableChild
    | UnconfirmedChild,
    Field(discriminator="type"),
]


class InitialCommandIdentity(RuntimeModel):
    """Command and Turn identities of a child's first task."""

    command_id: UUID
    turn_id: UUID


def initial_command_identity(operation_id: UUID) -> InitialCommandIdentity:
    """Derive the first task's identities from the child's spawn operation.

    Producers and control planes both call this, so a control plane can verify
    the first task without storing the start request.
    """

    return InitialCommandIdentity(
        command_id=uuid5(operation_id, "command"),
        turn_id=uuid5(operation_id, "turn"),
    )


def prepare_child_spawn(
    *,
    topology: AgentTopology,
    action_id: str,
    arguments: SpawnArguments,
    definition: SessionDefinition,
    revision: int,
    determinism: core_protocol.DeterminismContext,
    previous_child_id: UUID | None,
    sandbox: RootSandboxReference | None,
    concurrent_child_turn_limit: int,
    conversation: core_protocol.ConversationSeed | None = None,
    session_inputs: dict[str, JsonValue] | None = None,
    lineage: ChildLineage | None = None,
) -> StartSessionRequest:
    """Choose replay-safe UUIDv7 ordering without a second ordering counter."""

    operation_id = uuid5(topology.session_id, action_id)
    random_bits = uuid5(operation_id, str(determinism.random_seed)).int & ((1 << 74) - 1)
    timestamp = determinism.time_unix_ms
    if previous_child_id is not None:
        previous_timestamp = previous_child_id.int >> 80
        previous_random = ((previous_child_id.int >> 64) & 0xFFF) << 62 | (
            previous_child_id.int & ((1 << 62) - 1)
        )
        if timestamp <= previous_timestamp:
            timestamp = previous_timestamp
            random_bits = max(random_bits, previous_random + 1)
            if random_bits >= 1 << 74:
                timestamp += 1
                random_bits = 0
    child_id = uuid7(timestamp, random_bits)
    initial_command = initial_command_identity(operation_id)
    return StartSessionRequest(
        session_id=child_id,
        parent_session_id=topology.session_id,
        root_session_id=topology.root_session_id,
        agent_path=f"{topology.agent_path}/{arguments.name}",
        name=arguments.name,
        config_name=arguments.config_name,
        context=arguments.context,
        operation_id=operation_id,
        command_id=initial_command.command_id,
        turn_id=initial_command.turn_id,
        message=arguments.first_message,
        configuration_revision=revision,
        definition=definition.for_session(str(child_id)),
        conversation=_without_turn_ids(conversation or core_protocol.ConversationSeed()),
        sandbox=sandbox,
        concurrent_child_turn_limit=concurrent_child_turn_limit,
        session_inputs=dict(session_inputs) if session_inputs is not None else {},
        lineage=(lineage or ChildLineage()).then(
            config_name=arguments.config_name, instructions=arguments.replacement_instructions
        ),
    )


def _without_turn_ids(
    conversation: core_protocol.ConversationSeed,
) -> core_protocol.ConversationSeed:
    """Copy a child's seed without the parent's Turn IDs and instructions keys.

    The start request reaches a control plane and a child worker that may be older than this
    Runtime, and a model built before Turn IDs or instructions keys refuses the field. The child
    needs no labels: nothing forks it at its parent's Turns, and its own Turns label what they
    add. A child's Session holds no instructions keys either: it reads the parent's notes as
    text.
    """

    return conversation.model_copy(
        update={
            "messages": [
                message.model_copy(update={"turn_id": None, "instructions": None})
                for message in conversation.messages
            ]
        }
    )


def uuid7(timestamp_ms: int, random_bits: int) -> UUID:
    """Build an RFC 9562 UUIDv7 from a Unix millisecond timestamp and 74 random bits."""
    return UUID(
        int=(timestamp_ms << 80)
        | (7 << 76)
        | ((random_bits >> 62) << 64)
        | (2 << 62)
        | (random_bits & ((1 << 62) - 1))
    )
