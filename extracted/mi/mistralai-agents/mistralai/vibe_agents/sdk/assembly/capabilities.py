"""Resolve Workflow capability bindings."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from mistralai.vibe.harness.runtime.capabilities import (
    CallableRegistration,
    CallbackRegistration,
    CapabilityBindingReference,
    CapabilityRegistration,
    CapabilityRegistrationRegistry,
    McpCapabilityHost,
    MistralConnectorHost,
)
from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import (
    WorkflowCapabilityDefinition,
    WorkflowConnectorDefinition,
    WorkflowHarnessDefinition,
)
from mistralai.vibe_agents.sdk.assembly.activity_inputs import (
    CallableActivityInput,
    ConnectorActivityInput,
    HookActivityInput,
    ToolActivityInput,
    callable_activity_inputs,
    declared_rows,
    missing_activity_input,
)
from mistralai.vibe_agents.sdk.assembly.mocked_tools import MockedConnectorsHost, MockedTool, MockedToolsHost
from mistralai.vibe_agents.sdk.assembly.stateful import StateMap
from mistralai.vibe_agents.sdk.authoring import connector_selection, contracts
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolErrors
from mistralai.workflows.plugins.mistralai.connectors import decorator as connector_decorator

# A tool builder gets the Session sandbox, for a tool that takes a ToolCallbackContext.
type CallableRegistrationBuilder = Callable[[ToolActivityInput, contracts.HookSandbox], CallableRegistration]
# A Hook builder gets the Session's saved values; a stateful Hook reads and updates its own key there.
type HookCallableRegistrationBuilder = Callable[
    [HookActivityInput, contracts.HookSandbox, StateMap], CallableRegistration
]


class CapabilityNotRegisteredError(ValueError):
    """A declared capability has no builder registered under its provider in this worker process."""


class CapabilityRegistrationConflictError(ValueError):
    """A provider already registered a different function under the same binding identifier."""


@dataclass(frozen=True, slots=True)
class _RegisteredMocks:
    mocks: dict[str, MockedTool]
    tool_errors: ToolErrors


@dataclass(frozen=True, slots=True)
class RegisteredBuilder[Builder]:
    builder: Builder
    # Compared with ``==`` to tell the same authored function from a different one; ``None``
    # means the caller gave no fingerprint, so only the same builder object counts as the same.
    fingerprint: object | None
    # Where the row keeps its saved value in a ``StateMap``; ``None`` for a row without state.
    state_key: str | None = None
    # Whether the row's durable activity gets the Session sandbox connection, as a Hook's does.
    reaches_sandbox: bool = False
    # Whether the row is the SDK's ``materialize_resource``, which copies only the skills the user linked.
    materializes_resources: bool = False
    # A tool call Hook row's ``match_tools``: the calls it runs for; ``None`` for every call.
    match_tools: tuple[str, ...] | None = None


class WorkflowCapabilityResolver:
    """Resolve compiler-registered callables for one Workflow Harness definition."""

    def __init__(self) -> None:
        self._callable_builders: dict[tuple[str, str], RegisteredBuilder[CallableRegistrationBuilder]] = {}
        self._hook_callable_builders: dict[tuple[str, str], RegisteredBuilder[HookCallableRegistrationBuilder]] = {}
        self._mocked_tools: dict[str, _RegisteredMocks] = {}

    def register_callable(
        self,
        capability_provider_id: str,
        binding_id: str,
        builder: CallableRegistrationBuilder,
        *,
        fingerprint: object | None = None,
    ) -> None:
        """Register one worker-local builder for a stable capability provider.

        Raises ``CapabilityRegistrationConflictError`` when the provider already registered a
        different function under ``binding_id``.
        """

        self.register_provider(capability_provider_id, callables={binding_id: RegisteredBuilder(builder, fingerprint)})

    def register_hook_callable(
        self,
        capability_provider_id: str,
        binding_id: str,
        builder: HookCallableRegistrationBuilder,
        *,
        fingerprint: object | None = None,
    ) -> None:
        """Register one worker-local Hook builder that reaches the session sandbox.

        Raises ``CapabilityRegistrationConflictError`` when the provider already registered a
        different Hook under ``binding_id``.
        """

        self.register_provider(
            capability_provider_id, hook_callables={binding_id: RegisteredBuilder(builder, fingerprint)}
        )

    def register_provider(
        self,
        capability_provider_id: str,
        *,
        callables: Mapping[str, RegisteredBuilder[CallableRegistrationBuilder]] | None = None,
        hook_callables: Mapping[str, RegisteredBuilder[HookCallableRegistrationBuilder]] | None = None,
    ) -> None:
        """Register every builder of one provider, or none of them if any conflicts.

        Registering the same function again under a binding identifier replaces its builder; a
        different function raises ``CapabilityRegistrationConflictError`` before anything changes.
        """

        staged_callables = {
            (capability_provider_id, binding_id): registered for binding_id, registered in (callables or {}).items()
        }
        staged_hooks = {
            (capability_provider_id, binding_id): registered
            for binding_id, registered in (hook_callables or {}).items()
        }
        for key, incoming in staged_callables.items():
            if key in self._hook_callable_builders or not _same_builder(self._callable_builders.get(key), incoming):
                raise _conflict(key)
        for key, incoming_hook in staged_hooks.items():
            if key in self._callable_builders or not _same_builder(
                self._hook_callable_builders.get(key), incoming_hook
            ):
                raise _conflict(key)
        self._callable_builders.update(staged_callables)
        self._hook_callable_builders.update(staged_hooks)

    def unregister_provider(self, capability_provider_id: str) -> None:
        """Drop every builder this provider registered; a provider with none is left as it is."""

        for builders in (self._callable_builders, self._hook_callable_builders):
            for key in [key for key in builders if key[0] == capability_provider_id]:
                del builders[key]
        self._mocked_tools.pop(capability_provider_id, None)

    def register_mocked_tools(
        self, capability_provider_id: str, mocks: Mapping[str, MockedTool], *, tool_errors: ToolErrors
    ) -> None:
        """Register the MCP and connector tools this provider's Sessions answer with a mock.

        Raises ``CapabilityRegistrationConflictError`` when the provider already has other mocks, or has
        mocks and gets none: a Session of the provider would call other tools than its agent declared.
        """

        incoming = _RegisteredMocks(dict(mocks), tool_errors) if mocks else None
        known = self._mocked_tools.get(capability_provider_id)
        if known is not None and known != incoming:
            raise CapabilityRegistrationConflictError(
                f"Capability provider {capability_provider_id!r} already registered other mocked tools in this "
                "process; give the mocked agent its own Session"
            )
        if incoming is not None:
            self._mocked_tools[capability_provider_id] = incoming

    def mocked_tools_host(self, capability_provider_id: str | None, host: McpCapabilityHost) -> McpCapabilityHost:
        """``host`` as a Session of this provider calls it: wrapped when the provider mocks tools."""

        mocks = self._mocks_of(capability_provider_id)
        return MockedToolsHost(host, mocks.mocks, tool_errors=mocks.tool_errors) if mocks else host

    def mocked_connectors_host(
        self, capability_provider_id: str | None, host: MistralConnectorHost
    ) -> MistralConnectorHost:
        """The connector ``host`` as a Session of this provider lists it: checked when the provider mocks tools."""

        mocks = self._mocks_of(capability_provider_id)
        return MockedConnectorsHost(host, mocks.mocks) if mocks else host

    def mocked_tools_of(self, capability_provider_id: str) -> dict[str, MockedTool]:
        """The mocks this provider's Sessions answer with, by tool ID; empty when it mocks none."""

        mocks = self._mocks_of(capability_provider_id)
        return dict(mocks.mocks) if mocks else {}

    def _mocks_of(self, capability_provider_id: str | None) -> _RegisteredMocks | None:
        return self._mocked_tools.get(capability_provider_id) if capability_provider_id is not None else None

    def build_capability_registrations(
        self,
        definition: WorkflowHarnessDefinition,
        *,
        sandbox: contracts.HookSandbox | None = None,
        values: StateMap | None = None,
    ) -> CapabilityRegistrationRegistry:
        """Build capability registrations for one durable Harness definition.

        ``values`` holds the saved values of the Session's stateful rows; give one map per Session.
        Raises ``CapabilityNotRegisteredError`` when any active row has no builder in this worker.
        """

        active = _active_binding_ids(definition)
        inputs = callable_activity_inputs(definition)
        hook_sandbox = sandbox or contracts.HookSandbox()
        session_values = values if values is not None else StateMap()
        registrations: list[CapabilityRegistration] = []
        for capability in definition.capabilities:
            if capability.binding_id not in active:
                continue
            if capability.kind == "callback":
                registrations.append(
                    CallbackRegistration(reference=CapabilityBindingReference(id=capability.binding_id))
                )
                continue
            if capability.kind not in {"tool", "hook"}:
                raise AssertionError(f"Unhandled capability kind {capability.kind!r}")
            if (row := inputs.get(capability.binding_id)) is None:
                raise missing_activity_input(definition, capability)
            registrations.append(self.build_capability_registration(row, sandbox=hook_sandbox, values=session_values))
        return CapabilityRegistrationRegistry(registrations)

    def build_capability_registration(
        self,
        row: CallableActivityInput,
        *,
        sandbox: contracts.HookSandbox | None = None,
        values: StateMap | None = None,
    ) -> CallableRegistration:
        """Build the registration of the one tool or Hook row ``row`` describes.

        Only the requested row is built, so a row whose function this worker lacks cannot fail a
        call to another one. Raises ``CapabilityNotRegisteredError`` when the row has no builder
        in this worker. A stateful row reads and updates its value in ``values``.
        """

        # The builder is picked by ``binding_id`` and built from the row: they must name the same row.
        row_binding = row.hook if isinstance(row, HookActivityInput) else row.tool
        if row_binding.binding_reference.id != row.binding_id:
            raise ValueError(f"binding_id {row.binding_id!r} does not name the input's row")
        key = (row.capability_provider_id, row.binding_id)
        hook_sandbox = sandbox or contracts.HookSandbox()
        if isinstance(row, HookActivityInput) and (hook_builder := self._hook_callable_builders.get(key)) is not None:
            registration = hook_builder.builder(row, hook_sandbox, values if values is not None else StateMap())
        elif isinstance(row, ToolActivityInput) and (tool_builder := self._callable_builders.get(key)) is not None:
            registration = tool_builder.builder(row, hook_sandbox)
        else:
            raise CapabilityNotRegisteredError(
                f"Capability {row.binding_id!r} is not registered for "
                f"provider {row.capability_provider_id!r} in this worker process"
            )
        if registration.reference.id != row.binding_id:
            raise ValueError(f"Capability builder registered {registration.reference.id!r} for {row.binding_id!r}")
        return registration

    def state_key(self, capability_provider_id: str | None, binding_id: str) -> str | None:
        """Return where the row bound to ``binding_id`` keeps its saved value, or None without state."""

        if capability_provider_id is None:
            return None
        key = (capability_provider_id, binding_id)
        registered = self._hook_callable_builders.get(key) or self._callable_builders.get(key)
        return registered.state_key if registered is not None else None

    def hook_match_tools(self, definition: WorkflowHarnessDefinition, binding_id: str) -> tuple[str, ...] | None:
        """The ``match_tools`` of the tool call Hook row bound to ``binding_id``; ``None`` for every call."""

        if definition.capability_provider_id is None:
            return None
        registered = self._hook_callable_builders.get((definition.capability_provider_id, binding_id))
        return registered.match_tools if registered is not None else None

    def reaches_sandbox(self, definition: WorkflowHarnessDefinition, binding_id: str) -> bool:
        """Whether the tool bound to ``binding_id`` runs with the Session sandbox; Hooks always do.

        Only tools marked with ``resources.tools._mark_reaches_sandbox`` do: any other authored tool
        keeps an unbound ``ctx.sandbox`` on the durable host.
        """

        if definition.capability_provider_id is None:
            return False
        registered = self._callable_builders.get((definition.capability_provider_id, binding_id))
        return registered is not None and registered.reaches_sandbox

    def materializes_resources(self, definition: WorkflowHarnessDefinition, binding_id: str) -> bool:
        """Whether the tool bound to ``binding_id`` is the SDK's ``materialize_resource``."""

        if definition.capability_provider_id is None:
            return False
        registered = self._callable_builders.get((definition.capability_provider_id, binding_id))
        return registered is not None and registered.materializes_resources

    def bound_capabilities(self, definition: WorkflowHarnessDefinition) -> tuple[WorkflowCapabilityDefinition, ...]:
        """Return the active capability rows, checking only what the definition itself decides.

        No worker function is built, so a row whose function this worker lacks does not fail the
        Session that binds it: only calls to that row fail, when the capability activity builds it.
        Raises ``ValueError`` for a definition no worker can serve (no capability provider ID, an
        unsupported permission mode).
        """

        active = _active_binding_ids(definition)
        rows = tuple(capability for capability in definition.capabilities if capability.binding_id in active)
        for capability in rows:
            if capability.kind in {"tool", "hook"} and definition.capability_provider_id is None:
                raise _missing_provider_id()
            elif capability.kind not in {"callback", "tool", "hook"}:
                raise AssertionError(f"Unhandled capability kind {capability.kind!r}")
        return rows

    def requires_connector_host(
        self,
        definition: WorkflowHarnessDefinition | ConnectorActivityInput,
        credential_connector_names: Sequence[str] = (),
    ) -> bool:
        """Whether authored, discovered or HTTP connectors need a host."""

        return bool(
            definition.connector_resources or definition.connector_discovery is not None or credential_connector_names
        )

    def build_connector_slots(
        self,
        definition: WorkflowHarnessDefinition | ConnectorActivityInput,
    ) -> tuple[connector_decorator.ConnectorSlot, ...]:
        """Build connector slots from their Vibe-owned durable fields."""

        return tuple(_connector_slot(resource) for resource in definition.connector_resources)

    def build_connector_discovery(
        self,
        definition: WorkflowHarnessDefinition | ConnectorActivityInput,
    ) -> connector_selection.AllConnectors | None:
        """Build the run-time connector selection from its durable fields."""

        discovery = definition.connector_discovery
        if discovery is None:
            return None
        return connector_selection.AllConnectors(
            exclude=tuple(discovery.exclude),
            max_connectors=discovery.max_connectors,
            auto_auth=discovery.auto_auth,
            allow_mcp_ui=discovery.allow_mcp_ui,
        )


def _active_binding_ids(definition: WorkflowHarnessDefinition) -> set[str]:
    # Rows a layer does not declare belong to other agents of the tree and are never bound here.
    tools, hooks = declared_rows(definition)
    return {*tools, *hooks}


def _missing_provider_id() -> ValueError:
    return ValueError(
        "Workflow Harness definition has no capability provider ID; "
        "deploy the Workflow again before executing capabilities"
    )


def _same_builder[Builder](known: RegisteredBuilder[Builder] | None, incoming: RegisteredBuilder[Builder]) -> bool:
    if known is None or known.builder is incoming.builder:
        return True
    if known.fingerprint is None or incoming.fingerprint is None:
        return False
    return known.fingerprint == incoming.fingerprint


def _conflict(key: tuple[str, str]) -> CapabilityRegistrationConflictError:
    provider, binding_id = key
    return CapabilityRegistrationConflictError(
        f"Capability provider {provider!r} already registered a different function for {binding_id!r} "
        "in this worker process; give each agent its own Workflow name or rename one of the tools"
    )


workflow_capability_resolver = WorkflowCapabilityResolver()


__all__ = [
    "CapabilityNotRegisteredError",
    "CapabilityRegistrationConflictError",
    "WorkflowCapabilityResolver",
    "workflow_capability_resolver",
]


def _connector_slot(resource: WorkflowConnectorDefinition) -> connector_decorator.ConnectorSlot:
    slot = connector_decorator.connector(
        resource.connector_name,
        run_as=resource.run_as,
        auto_auth=resource.auto_auth,
        credentials_name=resource.credentials_name,
        allow_mcp_ui=resource.allow_mcp_ui,
    )
    if resource.gateway:
        setattr(slot, "gateway", True)
    return slot
