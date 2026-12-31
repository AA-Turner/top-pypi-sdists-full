"""Serializable model-input state used to apply revisioned Core updates."""

from enum import StrEnum
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, JsonValue, TypeAdapter, field_validator, model_validator

from ...core import protocol as core_protocol
from ..model import RuntimeModel
from .connector_references import MountedConnector
from .models import CompletionToolDefinition
from .profile import (
    CatalogueEntry,
    InputModality,
    ReasoningControl,
    ReasoningLevel,
    ReasoningSupport,
)
from .profile.bounds import MAXIMUM_IMAGE_LIMIT


def _unset(value: object) -> bool:
    return value is None


def _false(value: bool) -> bool:
    return not value


class ModelInputCache(RuntimeModel):
    """Last complete model input and the Core revisions used to update it."""

    # Commit copies share these messages (see `RuntimeSessionState.copy_for_commit`):
    # replace the list or a message whole, never change a message in place.
    messages: list[core_protocol.Message] = Field(default_factory=list)
    message_revision: int | None = None
    # The two update keys are never set. States saved by older Runtimes carry them; they stay
    # declared so those states read strictly, and reading drops their value.
    message_update_key: str | None = None
    tools: list[core_protocol.ToolDefinition] = Field(default_factory=list)
    tool_revision: int | None = None
    tool_update_key: str | None = None

    @field_validator("message_update_key", "tool_update_key", mode="after")
    @classmethod
    def _drop_update_keys(cls, _value: str | None) -> None:
        return None


class CompletionHistoryMode(StrEnum):
    """Where one model call keeps its completion history."""

    # The activity input carries the full message list, and no store is used.
    OFF = "off"
    # The model gets the full list, the store is written and compared, but not used.
    SHADOW = "shadow"
    # The model gets the list that the activity rebuilds from the store.
    ON = "on"


class CompletionHistoryRef(RuntimeModel):
    """One head of a remotely stored completion history, opaque to the Harness."""

    backend: Annotated[str, Field(min_length=1)]
    data: dict[str, JsonValue]


class CompletionHistoryPrefix(RuntimeModel):
    """Count and rolling digest of the Core messages stored up to a completion history head."""

    message_count: Annotated[int, Field(ge=0)]
    sha256: Annotated[str, Field(min_length=1)]


# How one model call handles `request.tools` against the completion history sequence:
# - "store": `request.tools` travels inline and the activity appends a tool-catalog snapshot.
# - "read": `request.tools` is omitted and the activity restores it from `base`.
type CompletionToolCatalogAction = Literal["store", "read"]


class CompletionHistoryHead(RuntimeModel):
    """The model messages a Session stored outside its state, up to one Core message revision."""

    ref: CompletionHistoryRef
    revision: Annotated[int, Field(ge=0)]
    prefix: CompletionHistoryPrefix | None = Field(default=None, exclude_if=_unset)
    tool_catalog_sha256: Annotated[str, Field(min_length=1)] | None = Field(
        default=None, exclude_if=_unset
    )


class StoredToolCatalogRecord(RuntimeModel):
    """Tagged tool catalog snapshot stored inside a completion history sequence."""

    type: Literal["tool_catalog"] = "tool_catalog"
    tools: list[CompletionToolDefinition]


STORED_COMPLETION_HISTORY_RECORD_ADAPTER: TypeAdapter[
    core_protocol.Message | StoredToolCatalogRecord
] = TypeAdapter(core_protocol.Message | StoredToolCatalogRecord)


class CompletionHistoryRequest(RuntimeModel):
    """The completion history plan of one model call.

    The activity reads the messages up to `base`, renders the request from those and `messages`,
    and, when `append` is set, appends `messages` after `base`.
    """

    # None starts a new sequence: `messages` is then the full list.
    base: CompletionHistoryHead | None
    # The Core messages after `base`.
    messages: list[core_protocol.Message]
    # The Core message revision after this call: the revision of the head it leaves.
    revision: Annotated[int, Field(ge=0)]
    # The connectors the call's capability revision mounts, by connector ID.
    connectors: dict[UUID, MountedConnector]
    sequence_key: str
    # False for messages that do not continue the history (e.g. compaction).
    append: bool
    tool_catalog: CompletionToolCatalogAction | None = Field(default=None, exclude_if=_unset)

    @model_validator(mode="after")
    def _validate_tool_catalog(self) -> Self:
        if self.tool_catalog == "read" and self.base is None:
            raise ValueError("tool_catalog='read' requires a base head")
        return self


class CompletionCatalogueSnapshot(RuntimeModel):
    """What the provider's catalogue said about the Session's model.

    Saved in the Session state so a restored Session keeps the facts it opened with;
    only its image limit is asked for again (`resolve_completion_catalogues`). All
    catalogue fields `None` means the catalogue had no usable entry.
    """

    endpoint: str
    model: str
    context_window: int | None = None
    max_output_tokens: int | None = None
    input_modalities: list[InputModality] | None = None
    reasoning_levels: list[ReasoningLevel] | None = None
    reasoning_can_turn_off: bool = False
    reasoning_control: ReasoningControl = ReasoningControl.EFFORT
    # Written only when the catalogue said, so a snapshot without it reads as before.
    structured_output: bool | None = Field(default=None, exclude_if=_unset)
    name: str | None = Field(default=None, exclude_if=_unset)
    # A restore replaces it with the card's value now, unless the card has no usable
    # answer (`_agent_catalogue`).
    max_images: int | None = Field(default=None, exclude_if=_unset)
    # The limit a refusal for too many images named (`SessionTransaction.lower_image_limit`).
    # Not the catalogue's: it holds the Session's image limit, and that of a compaction
    # model on the same route, over the card and a `max_images` setting, on every open.
    refused_max_images: int | None = Field(
        default=None, gt=0, le=MAXIMUM_IMAGE_LIMIT, exclude_if=_unset
    )
    # True when created solely to persist a refused image limit without a catalogue
    # lookup, distinguishing it from an empty lookup saved when `/v1/models` failed.
    refusal_only: bool = Field(default=False, exclude_if=_false)

    @classmethod
    def refusal(cls, endpoint: str, model: str, limit: int) -> "CompletionCatalogueSnapshot":
        """Snapshot holding only a refused image limit, without a catalogue lookup."""
        return cls(endpoint=endpoint, model=model, refused_max_images=limit, refusal_only=True)

    @classmethod
    def of(
        cls, endpoint: str, model: str, entry: CatalogueEntry | None
    ) -> "CompletionCatalogueSnapshot":
        """Snapshot one lookup's entry."""
        if entry is None:
            return cls(endpoint=endpoint, model=model)
        reasoning = entry.reasoning
        return cls(
            endpoint=endpoint,
            model=model,
            context_window=entry.context_window,
            max_output_tokens=entry.max_output_tokens,
            input_modalities=(
                list(entry.input_modalities) if entry.input_modalities is not None else None
            ),
            reasoning_levels=list(reasoning.levels) if reasoning is not None else None,
            reasoning_can_turn_off=reasoning.can_turn_off if reasoning is not None else False,
            reasoning_control=(
                reasoning.control if reasoning is not None else ReasoningControl.EFFORT
            ),
            structured_output=entry.structured_output,
            name=entry.name,
            max_images=entry.max_images,
        )

    def entry(self) -> CatalogueEntry:
        """The catalogue entry this snapshot holds."""
        return CatalogueEntry(
            context_window=self.context_window,
            max_output_tokens=self.max_output_tokens,
            input_modalities=(
                tuple(self.input_modalities) if self.input_modalities is not None else None
            ),
            reasoning=(
                ReasoningSupport(
                    tuple(self.reasoning_levels),
                    can_turn_off=self.reasoning_can_turn_off,
                    control=self.reasoning_control,
                )
                if self.reasoning_levels is not None
                else None
            ),
            structured_output=self.structured_output,
            name=self.name,
            max_images=self.max_images,
        )


__all__ = [
    "STORED_COMPLETION_HISTORY_RECORD_ADAPTER",
    "CompletionCatalogueSnapshot",
    "CompletionHistoryHead",
    "CompletionHistoryMode",
    "CompletionHistoryPrefix",
    "CompletionHistoryRef",
    "CompletionHistoryRequest",
    "CompletionToolCatalogAction",
    "ModelInputCache",
    "StoredToolCatalogRecord",
]
