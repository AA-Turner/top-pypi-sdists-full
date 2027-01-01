import copy
import datetime
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, TypeAlias, Union

import structlog

from rasa.mantle.state.provenance import PROVENANCE_METADATA_KEY
from rasa.privacy._detected_pii_spans import (
    detection_scope,
    mask_detected_spans,
    remember_detected_span,
)
from rasa.privacy._payload_anonymization import anonymize_payload_string
from rasa.privacy.constants import (
    DEFAULT_PII_MODEL,
    ENTITIES_KEY,
    ENTITY_LABEL_KEY,
    GLINER_LABELS,
    GLINER_MODEL_PATH_ENV_VAR_NAME,
    HUGGINGFACE_CACHE_DIR_ENV_VAR_NAME,
    TEXT_KEY,
    VALUE_KEY,
)
from rasa.privacy.privacy_config import AnonymizationMethod, AnonymizationType
from rasa.shared.constants import ASSISTANT_ID_KEY
from rasa.shared.core.constants import BARGE_IN_VERDICT_METADATA_KEY
from rasa.shared.core.events import (
    BotUttered,
    Event,
    MemorySet,
    SlotSet,
    ToolExecuted,
    UnsupportedRequestClassified,
    UserBargeIn,
    UserInputSuppressed,
    UserUttered,
)
from rasa.shared.nlu.constants import (
    COMMANDS,
    ENTITY_ATTRIBUTE_TYPE,
    INTENT,
    METADATA_DEFAULT_LANGUAGE,
    METADATA_MODEL_ID,
    METADATA_MODEL_NAME,
    METADATA_SESSION_ID,
    PREDICTED_COMMANDS,
)

structlogger = structlog.get_logger(__name__)

# Injected onto events and later used to group tracker-store anonymization
# runs. Rewriting a value here can split one session into two.
_METADATA_KEYS_LEFT_UNCHANGED = frozenset(
    {
        METADATA_SESSION_ID,
        METADATA_MODEL_ID,
        METADATA_MODEL_NAME,
        METADATA_DEFAULT_LANGUAGE,
        ASSISTANT_ID_KEY,
        "langfuse_trace_id",
        "langfuse_trace_url",
        "langfuse_session_url",
    }
)

# Structural entity fields that hold metadata/offsets rather than user text.
_ENTITY_STRUCTURAL_KEYS_LEFT_UNCHANGED = frozenset(
    {
        ENTITY_ATTRIBUTE_TYPE,
        "start",
        "end",
        "confidence",
        "confidence_entity",
        "confidence_role",
        "confidence_group",
        "extractor",
        "role",
        "group",
        "processors",
    }
)

# Duckling's structured copy of an entity's normalized value.
_ENTITY_ADDITIONAL_INFO_KEY = "additional_info"


def _number_text(value: float) -> str:
    """Return a number as the digits a person would write.

    A JSON payload can carry an account number as ``2715500356.0``. Its
    ``str()`` keeps the ``.0``, which would leave ``[MASK].0`` after masking
    and stop GLiNER from seeing the number as written in the message.
    """
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _scalar_leaves(value: Any) -> Iterator[Any]:
    """Yield the strings and numbers nested in `value`, skipping bools and None."""
    if isinstance(value, dict):
        for item in value.values():
            yield from _scalar_leaves(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _scalar_leaves(item)
    elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
        yield value


def _shares_a_leaf(container: Any, value: Any) -> bool:
    """Return whether any string or number in `value` also appears in `container`.

    A Duckling interval's value is ``{"from": ..., "to": ...}`` while its
    ``additional_info`` nests each bound as ``from.value`` and ``to.value``,
    so the two are compared leaf by leaf rather than as whole values.
    """
    value_leaves = set(_scalar_leaves(value))
    return any(leaf in value_leaves for leaf in _scalar_leaves(container))


# parse_data keys a text-less user event keeps; each is anonymized below. Any
# other key, such as CALM's ``prompts``, may quote the conversation verbatim.
_TEXT_LESS_PARSE_DATA_KEYS = frozenset(
    {
        TEXT_KEY,
        INTENT,
        ENTITIES_KEY,
        COMMANDS,
        PREDICTED_COMMANDS,
        "metadata",
        "message_id",
    }
)

# Fixed vocabulary in command dicts; every other field is anonymized.
_COMMAND_STRUCTURAL_KEYS_LEFT_UNCHANGED = frozenset({"command", "extractor"})
_CORRECTED_SLOTS_KEY = "corrected_slots"
_COMMAND_NAME_KEY = "name"

# Rule-keyed writes: CALM v1 (and historical Mantle trackers) use SlotSet;
# Mantle writes MemorySet. MemoryCleared has no plaintext value and is left as-is.
SensitiveWrite: TypeAlias = SlotSet | MemorySet


class PrivacyFilter:
    """A class to anonymise sensitive information."""

    def __init__(self, anonymization_rules: Dict[str, AnonymizationMethod]) -> None:
        """Initialise the PrivacyFilter."""
        self.anonymization_rules = anonymization_rules
        self.labels = GLINER_LABELS
        self.model = self._load_gliner_model()

    def anonymize(
        self, events: List[Event], prior_sensitive_slot_events: List[Event]
    ) -> List[Event]:
        """Anonymize sensitive information in the events of the current turn.

        The order of priority for PII detection is:
        - firstly, the slot-based approach i.e. identify any defined slots in
        the anonymization rules that could have been set in this turn and
        anonymise the plaintext slot values in all 3 event types
        (UserUttered, BotUttered, SlotSet / MemorySet)
        - secondly, the GLiNER model based approach i.e. identify any PII entities
         and anonymise the text in UserUttered events or values of
         SlotSet / MemorySet events that fill from_text slots.

        A span GLiNER masks anywhere in these events is also masked in every
        later value of the same call, such as the slot, entity or command value
        a user message produced. GLiNER often misses such a value on its own.
        """
        anonymized_events: List[Event] = []
        anonymized_slots = self._anonymize_sensitive_slots(
            (events + prior_sensitive_slot_events)
        )

        with detection_scope():
            for event in events:
                # Callers pass live tracker events; Mantle re-invokes tools with
                # the raw provenance arguments, so the originals must stay
                # untouched.
                anonymized_event = self._anonymize_event(
                    copy.deepcopy(event), anonymized_slots
                )
                anonymized_events.append(anonymized_event)

        return anonymized_events

    @staticmethod
    def _load_gliner_model() -> Optional[Any]:
        """Load the GLiNER model for PII detection."""
        local_model_path = os.getenv(GLINER_MODEL_PATH_ENV_VAR_NAME)
        cache_dir_env_value = os.getenv(HUGGINGFACE_CACHE_DIR_ENV_VAR_NAME)
        cache_dir = Path(cache_dir_env_value).resolve() if cache_dir_env_value else None
        model_path = (
            Path(local_model_path).resolve() if local_model_path else DEFAULT_PII_MODEL
        )
        local_files_only = isinstance(model_path, Path) and model_path.exists()

        structlogger.debug(
            "rasa.privacy.privacy_filter.loading_gliner_model",
            local_files_only=local_files_only,
        )

        try:
            from gliner import GLiNER

            return GLiNER.from_pretrained(
                model_path,
                cache_dir=cache_dir,
                local_files_only=local_files_only,
            )
        except ImportError:
            structlogger.warning(
                "rasa.privacy.privacy_filter.gliner_import_error",
                event_info="Optional GLiNER library is not installed. "
                "Please install it if you wish to use additional "
                "PII detection to the slot based approach.",
            )
            return None

    def _anonymize_sensitive_slots(
        self, events: List[Event]
    ) -> Dict[str, SensitiveWrite]:
        """Identify and anonymize sensitive slot events.

        Returns a dictionary of anonymized write events keyed so a ``SlotSet``
        and ``MemorySet`` with the same slot key and value (as found on
        historical Mantle trackers) do not overwrite each other.
        """
        sensitive_slots = self._find_sensitive_slots(events)

        if not sensitive_slots:
            structlogger.debug("rasa.privacy.privacy_filter.no_sensitive_slots_found")
            return {}

        anonymized_slots = {}
        for slot in sensitive_slots:
            # Key before redacting: assignment evaluates the right-hand side first.
            lookup_key = _sensitive_write_lookup_key(slot)
            anonymized_slots[lookup_key] = self._anonymize_sensitive_slot_event(slot)

        return anonymized_slots

    def _find_sensitive_slots(
        self, processed_events: List[Event]
    ) -> List[SensitiveWrite]:
        """Find the sensitive writes whose values are replaced in other events.

        A write is sensitive when its key is in the anonymization rules (CALM
        slot rules, or Mantle fields with ``pii: true``). ``None`` is a reset
        and is not copied onto other events.
        """
        return [
            copy.deepcopy(slot_event)
            for slot_event in processed_events
            if isinstance(slot_event, (SlotSet, MemorySet))
            and slot_event.key in self.anonymization_rules
            and slot_event.value is not None
        ]

    def _anonymize_sensitive_slot_event(
        self,
        slot_event: SensitiveWrite,
    ) -> SensitiveWrite:
        """Anonymize the sensitive slot event if it contains sensitive information.

        A sensitive write is a SlotSet or MemorySet whose key is in the
        anonymization rules and whose value is not ``None``.
        """
        if slot_event.value is None:
            return slot_event

        anonymized_value = self._anonymize_value(slot_event)
        slot_event.value = anonymized_value

        return slot_event

    def _anonymize_event(
        self, event: Event, anonymized_slots: Dict[str, SensitiveWrite]
    ) -> Event:
        anonymized_event = self._anonymize_event_fields(event, anonymized_slots)
        if isinstance(
            anonymized_event, (UserUttered, UserInputSuppressed, UserBargeIn)
        ):
            anonymized_event.metadata = self._anonymize_message_metadata(
                anonymized_event.metadata, anonymized_slots
            )
        return anonymized_event

    def _anonymize_message_metadata(
        self,
        metadata: Dict[str, Any],
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Dict[str, Any]:
        """Anonymize user-message metadata values and keep every key.

        Keys stay so the published event keeps its shape, including
        client-supplied keys that may themselves contain plaintext. Only
        values are anonymized. String values get known sensitive replacement
        and then GLiNER, including transcripts. Rasa-owned identifier keys
        are copied through. The barge-in verdict keeps its own pass so its
        accepted flag is not value-matched.
        """
        if not metadata:
            return metadata
        return self._anonymize_metadata_mapping(metadata, anonymized_slots)

    def _anonymize_metadata_mapping(
        self,
        mapping: Dict[str, Any],
        anonymized_slots: Dict[str, SensitiveWrite],
        value_owner_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Return a metadata mapping with values anonymized and keys kept.

        Args:
            mapping: Dict whose values should be anonymized.
            anonymized_slots: Lookup table of anonymized sensitive writes.
            value_owner_key: Optional enclosing entity type or slot name
                (e.g. ``"age"``) used to match nested ``"value"`` keys for
                low-cardinality values; ``None`` for top-level user metadata.
        """
        return {
            key: self._anonymize_metadata_entry(
                key, value, anonymized_slots, value_owner_key
            )
            for key, value in mapping.items()
        }

    def _anonymize_metadata_entry(
        self,
        key: str,
        value: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
        value_owner_key: Optional[str] = None,
    ) -> Any:
        """Return one metadata entry, skipping identifiers and the verdict.

        Args:
            key: Mapping key for this entry.
            value: Entry value to anonymize.
            anonymized_slots: Lookup table of anonymized sensitive writes.
            value_owner_key: Optional enclosing entity type or slot name
                (e.g. ``"age"``). When set and ``key == "value"``, low-cardinality
                matching uses ``value_owner_key`` instead of the literal key
                ``"value"``.
        """
        if key in _METADATA_KEYS_LEFT_UNCHANGED:
            return value
        if key == BARGE_IN_VERDICT_METADATA_KEY:
            if isinstance(value, dict):
                return self._anonymize_barge_in_verdict(value, anonymized_slots)
            return value
        metadata_key = (
            value_owner_key if key == VALUE_KEY and value_owner_key is not None else key
        )
        return self._anonymize_message_metadata_value(
            value,
            anonymized_slots,
            metadata_key=metadata_key,
            value_owner_key=value_owner_key,
        )

    def _anonymize_barge_in_verdict(
        self,
        verdict: Dict[str, Any],
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Dict[str, Any]:
        """Anonymize the verdict text that copies what the user said.

        ``description`` and nested ``metadata`` follow the structured-value
        path. ``accepted`` and ``reason`` stay as stored: a sensitive ``True``
        must not turn the verdict flag into a mask string.
        """
        return {
            **verdict,
            **{
                key: self._anonymize_structured_value(verdict[key], anonymized_slots)
                for key in ("description", "metadata")
                if key in verdict
            },
        }

    def _anonymize_message_metadata_value(
        self,
        value: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
        metadata_key: Optional[str] = None,
        value_owner_key: Optional[str] = None,
    ) -> Any:
        """Return a metadata value with sensitive text replaced and keys kept.

        A bool or a short number is replaced only when ``metadata_key`` names
        that sensitive slot. A longer number is replaced by value. A list item
        takes the key of its list. A dict or list equal to a whole sensitive
        write takes that write's anonymized value before it is walked. When
        ``value_owner_key`` is set, a ``value`` key at any depth below is matched
        against it instead, so a nested ``{"value": 25}`` is masked under the
        slot or entity type that owns the field.
        """
        if isinstance(value, str):
            return self._anonymize_free_text(value, anonymized_slots)
        if isinstance(value, bool):
            return self._mask_low_cardinality_metadata_value(
                value, anonymized_slots, metadata_key
            )
        if isinstance(value, (int, float)):
            if _is_low_cardinality_number(value):
                matched = self._mask_low_cardinality_metadata_value(
                    value, anonymized_slots, metadata_key
                )
            else:
                matched = self._anonymize_number(value, anonymized_slots)
            if matched != value:
                return matched
            number_text = _number_text(value)
            anonymized_text = self._anonymize_edge_cases(number_text, anonymized_slots)
            return value if anonymized_text == number_text else anonymized_text
        if isinstance(value, (dict, list)):
            matched = self._mask_whole_structured_value(
                value, anonymized_slots, metadata_key
            )
            if matched is not value:
                return matched
        if isinstance(value, dict):
            return self._anonymize_metadata_mapping(
                value, anonymized_slots, value_owner_key
            )
        if isinstance(value, list):
            return [
                self._anonymize_message_metadata_value(
                    item,
                    anonymized_slots,
                    metadata_key=metadata_key,
                    value_owner_key=value_owner_key,
                )
                for item in value
            ]
        return value

    def _mask_whole_structured_value(
        self,
        value: Union[Dict[str, Any], List[Any]],
        anonymized_slots: Dict[str, SensitiveWrite],
        metadata_key: Optional[str],
    ) -> Any:
        """Return the anonymized write whose whole value equals a dict or list.

        Walking the structure field by field never compares it to a write whose
        value is itself a dict or list, so such a copy would stay plaintext.
        Values are compared as canonical JSON, so dict key order does not matter
        and ``[true]`` does not equal ``[1]``. A structure with no string or
        long number, such as ``[]`` or ``[25]``, is too common to match by
        value and matches only when ``metadata_key`` names the write's slot,
        like a bool or a short number. Returns ``value`` unchanged otherwise.

        Only a copy of the whole write matches. A structure that holds part of
        the write, or the write with a field changed, is walked as usual: its
        leaves are matched against string and scalar writes, not against the
        fields of a structured write.
        """
        value_json = _canonical_json(value)
        if value_json is None:
            return value
        requires_key_match = not _has_high_cardinality_leaf(value)
        for lookup_key, slot in anonymized_slots.items():
            original_plaintext = _original_plaintext_from_lookup_key(lookup_key)
            if _canonical_structured_plaintext(original_plaintext) != value_json:
                continue
            if requires_key_match and (
                metadata_key is None
                or not _metadata_key_matches_slot(
                    metadata_key, _slot_key_from_lookup_key(lookup_key)
                )
            ):
                continue
            return slot.value
        return value

    def _mask_low_cardinality_metadata_value(
        self,
        value: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
        metadata_key: Optional[str],
    ) -> Any:
        """Return the mask for a bool or short number under its own slot key.

        Matching by value alone would put one slot's mask on every other field
        that holds the same ``true`` or short number. A list item is matched
        under the key of its list.
        """
        if metadata_key is None:
            return value
        token = json.dumps(value) if isinstance(value, bool) else None
        for lookup_key, slot in anonymized_slots.items():
            # Lookup key keeps the original write. ``slot.value`` is already masked.
            original_plaintext = _original_plaintext_from_lookup_key(lookup_key)
            if isinstance(value, bool):
                if original_plaintext != token:
                    continue
            elif _parse_number(original_plaintext) != value:
                continue
            if _metadata_key_matches_slot(
                metadata_key, _slot_key_from_lookup_key(lookup_key)
            ):
                return slot.value
        return value

    def _anonymize_event_fields(
        self, event: Event, anonymized_slots: Dict[str, SensitiveWrite]
    ) -> Event:
        if isinstance(event, (SlotSet, MemorySet)):
            return self._anonymize_slot_event(event, anonymized_slots)
        elif isinstance(event, UserUttered):
            return self._anonymize_user_event(event, anonymized_slots)
        elif isinstance(event, BotUttered):
            return self._anonymize_bot_event(event, anonymized_slots)
        elif isinstance(event, ToolExecuted):
            return self._anonymize_tool_executed_event(event, anonymized_slots)
        elif isinstance(event, UserInputSuppressed):
            return self._anonymize_user_input_suppressed_event(event, anonymized_slots)
        elif isinstance(event, UnsupportedRequestClassified):
            return self._anonymize_unsupported_request_event(event, anonymized_slots)
        else:
            return event

    def _anonymize_free_text(
        self, text: str, anonymized_slots: Dict[str, SensitiveWrite]
    ) -> str:
        """Replace known sensitive values, then run GLiNER over the result."""
        if not text:
            return text
        text = self._loop_through_anonymized_slots(anonymized_slots, text)
        return self._anonymize_edge_cases(text, anonymized_slots)

    def _anonymize_structured_value(
        self,
        value: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
        metadata_key: Optional[str] = None,
    ) -> Any:
        """Return a copy of a JSON-like value with string keys and leaves anonymized.

        A short number is masked only under its containing key. List items take
        the key of their list.
        """
        if isinstance(value, str):
            return self._anonymize_free_text(value, anonymized_slots)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return self._anonymize_structured_number(
                value, anonymized_slots, metadata_key
            )
        if isinstance(value, dict):
            return {
                self._anonymize_structured_value(
                    key, anonymized_slots
                ): self._anonymize_structured_value(
                    item,
                    anonymized_slots,
                    metadata_key=key if isinstance(key, str) else None,
                )
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [
                self._anonymize_structured_value(item, anonymized_slots, metadata_key)
                for item in value
            ]
        return value

    def _anonymize_structured_number(
        self,
        value: float,
        anonymized_slots: Dict[str, SensitiveWrite],
        metadata_key: Optional[str],
    ) -> Any:
        """Return the mask for a number inside a structured payload.

        A short number is too common to match by value, so it is masked only
        under a key that names its sensitive slot. A longer number is matched
        by value. A number GLiNER masked earlier in the call, for example in
        the user's message, takes that mask.
        """
        if _is_low_cardinality_number(value):
            anonymized = self._mask_low_cardinality_metadata_value(
                value, anonymized_slots, metadata_key
            )
        else:
            anonymized = self._anonymize_number(value, anonymized_slots)
        if anonymized is not value:
            return anonymized
        number_text = _number_text(value)
        masked_text = mask_detected_spans(number_text)
        return value if masked_text == number_text else masked_text

    def _anonymize_number(
        self, value: float, anonymized_slots: Dict[str, SensitiveWrite]
    ) -> Any:
        """Return the anonymized value of the sensitive write equal to ``value``."""
        for lookup_key, slot in anonymized_slots.items():
            plaintext = _original_plaintext_from_lookup_key(lookup_key)
            if not _should_substring_replace_plaintext(plaintext):
                continue
            if _parse_number(plaintext) == value:
                return slot.value
        return value

    def _anonymize_provenance_metadata(
        self,
        metadata: Optional[Dict[str, Any]],
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Optional[Dict[str, Any]]:
        """Anonymize the tool arguments recorded as provenance on a memory write."""
        provenance = (metadata or {}).get(PROVENANCE_METADATA_KEY)
        if not isinstance(provenance, dict) or "arguments" not in provenance:
            return metadata
        return {
            **metadata,  # type: ignore[dict-item]
            PROVENANCE_METADATA_KEY: {
                **provenance,
                "arguments": self._anonymize_structured_value(
                    provenance["arguments"], anonymized_slots
                ),
            },
        }

    def _anonymize_tool_executed_event(
        self,
        tool_event: ToolExecuted,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> ToolExecuted:
        """Anonymize tool arguments, result, and error message."""
        tool_event.arguments = self._anonymize_structured_value(
            tool_event.arguments, anonymized_slots
        )
        tool_event.result = self._anonymize_structured_value(
            tool_event.result, anonymized_slots
        )
        if tool_event.error_message:
            tool_event.error_message = self._anonymize_free_text(
                tool_event.error_message, anonymized_slots
            )
        return tool_event

    def _anonymize_user_input_suppressed_event(
        self,
        suppressed_event: UserInputSuppressed,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> UserInputSuppressed:
        """Anonymize the transcript of user input that was not routed."""
        suppressed_event.text = self._anonymize_free_text(
            suppressed_event.text, anonymized_slots
        )
        return suppressed_event

    def _anonymize_unsupported_request_event(
        self,
        unsupported_event: UnsupportedRequestClassified,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> UnsupportedRequestClassified:
        """Anonymize the quoted user message and the model-written reason."""
        unsupported_event.user_message = self._anonymize_free_text(
            unsupported_event.user_message, anonymized_slots
        )
        unsupported_event.reason = self._anonymize_free_text(
            unsupported_event.reason, anonymized_slots
        )
        return unsupported_event

    def _anonymize_slot_event(
        self,
        event: SensitiveWrite,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> SensitiveWrite:
        """Anonymize the slot event if it contains sensitive information.

        A write with a ``None`` value is a reset and keeps its ``None`` value.
        """
        slot_event = anonymized_slots.get(_sensitive_write_lookup_key(event))
        if slot_event is None:
            legacy_key = f"{event.key}:{_plaintext_write_value(event.value)}"
            slot_event = anonymized_slots.get(legacy_key, event)
        if slot_event is event and event.key in self.anonymization_rules:
            slot_event = self._anonymize_sensitive_slot_event(copy.deepcopy(event))

        slot_event.value = self._anonymize_slot_leaf_values(
            slot_event.value, anonymized_slots
        )
        slot_event.metadata = self._anonymize_provenance_metadata(  # type: ignore[assignment]
            slot_event.metadata, anonymized_slots
        )
        slot_event.anonymized_at = datetime.datetime.now(datetime.timezone.utc)
        return slot_event

    def _anonymize_slot_leaf_values(
        self, value: Any, anonymized_slots: Dict[str, SensitiveWrite]
    ) -> Any:
        """Run GLiNER edge-case anonymization on the string leaves of a slot value.

        Dict keys, booleans and ``None`` are kept as they are, so a structured
        value such as ``session_started_metadata`` keeps its shape. A number is
        replaced by its masked string only when GLiNER flags it, e.g. a phone
        number stored as an int. Tuples come back as lists, as they would after
        a JSON round trip.
        """
        if isinstance(value, str):
            return self._anonymize_edge_cases(value, anonymized_slots)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            number_text = _number_text(value)
            anonymized_text = self._anonymize_edge_cases(number_text, anonymized_slots)
            return value if anonymized_text == number_text else anonymized_text
        if isinstance(value, dict):
            return {
                key: self._anonymize_slot_leaf_values(item, anonymized_slots)
                for key, item in value.items()
            }
        if isinstance(value, (list, tuple)):
            return [
                self._anonymize_slot_leaf_values(item, anonymized_slots)
                for item in value
            ]
        return value

    def _anonymize_user_event(
        self,
        user_event: UserUttered,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> UserUttered:
        """Anonymize the user event if it contains sensitive information."""
        if not user_event.text:
            structlogger.debug(
                "rasa.privacy.privacy_filter.user_event_no_text",
            )
            self._mask_sensitive_parse_data_values(user_event, anonymized_slots)
            user_event.anonymized_at = datetime.datetime.now(datetime.timezone.utc)
            return user_event

        original_parse_data_entities = (
            user_event.parse_data.get(ENTITIES_KEY) if user_event.parse_data else None
        )
        user_event.text = self._anonymize_free_text(user_event.text, anonymized_slots)
        user_event.parse_data = self._anonymize_text_user_parse_data(  # type: ignore[assignment]
            user_event.parse_data,
            user_event.text,
            anonymized_slots,
        )
        user_event.entities = self._anonymize_top_level_entities(
            user_event.entities,
            original_parse_data_entities,
            user_event.parse_data.get(ENTITIES_KEY),
            anonymized_slots,
        )
        user_event.anonymized_at = datetime.datetime.now(datetime.timezone.utc)

        return user_event

    def _anonymize_top_level_entities(
        self,
        entities: Any,
        original_parse_data_entities: Any,
        anonymized_parse_data_entities: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Any:
        """Anonymize ``UserUttered.entities`` the way ``parse_data`` entities are.

        Live events carry the same entities in both places, and tracker
        consumers such as ``get_latest_entity_values`` read the top-level list.
        When both lists match, the already anonymized ``parse_data`` entities
        are reused, so each value goes through GLiNER once.
        """
        if not isinstance(entities, list) or not entities:
            return entities
        if entities == original_parse_data_entities and isinstance(
            anonymized_parse_data_entities, list
        ):
            return copy.deepcopy(anonymized_parse_data_entities)
        return [
            self._anonymize_parse_data_entity(entity, anonymized_slots)
            for entity in entities
        ]

    def _anonymize_text_user_parse_data(
        self,
        original_parse_data: Optional[Dict[str, Any]],
        anonymized_text: str,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Dict[str, Any]:
        """Rebuild parse_data for a text user event using an allowlist of safe keys.

        Allowlisting avoids leaking PII from CALM-internal keys such as
        ``prompts``, ``predicted_commands``, or ``llm_commands``.
        """
        anonymized_parse_data: Dict[str, Any] = {TEXT_KEY: anonymized_text}
        if not original_parse_data:
            return anonymized_parse_data
        if INTENT in original_parse_data:
            anonymized_parse_data[INTENT] = copy.deepcopy(original_parse_data[INTENT])
        entities = original_parse_data.get(ENTITIES_KEY)
        if isinstance(entities, list):
            anonymized_parse_data[ENTITIES_KEY] = [
                self._anonymize_parse_data_entity(entity, anonymized_slots)
                for entity in entities
            ]
        commands = original_parse_data.get(COMMANDS)
        if isinstance(commands, list):
            anonymized_parse_data[COMMANDS] = [
                self._anonymize_parse_data_command(command, anonymized_slots)
                for command in commands
            ]
        return anonymized_parse_data

    def _mask_sensitive_parse_data_values(
        self,
        user_event: UserUttered,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> None:
        """Anonymize the entity values and commands in parse_data.

        Values follow the same path as user-message metadata: known sensitive
        values first, then GLiNER. Keys, entity labels and offsets are kept, so
        the published event keeps its shape. Commands carry slot values, for
        example the set-slot commands an A2A client sends without any text.
        Keys outside `_TEXT_LESS_PARSE_DATA_KEYS`, such as `prompts`, are
        dropped, as the text path drops them.
        """
        parse_data = user_event.parse_data
        if isinstance(user_event.entities, list) and user_event.entities:
            user_event.entities = [
                self._anonymize_parse_data_entity(entity, anonymized_slots)
                for entity in user_event.entities
            ]
        if not parse_data:
            return
        parse_data_text = parse_data.get(TEXT_KEY)
        if isinstance(parse_data_text, str) and parse_data_text:
            parse_data[TEXT_KEY] = self._anonymize_free_text(
                parse_data_text, anonymized_slots
            )
        parse_data_metadata = parse_data.get("metadata")
        if isinstance(parse_data_metadata, dict):
            parse_data["metadata"] = self._anonymize_message_metadata(
                parse_data_metadata, anonymized_slots
            )
        entities = parse_data.get(ENTITIES_KEY)
        if isinstance(entities, list):
            parse_data[ENTITIES_KEY] = [
                self._anonymize_parse_data_entity(entity, anonymized_slots)
                for entity in entities
            ]
        if COMMANDS in parse_data and isinstance(parse_data[COMMANDS], list):
            parse_data[COMMANDS] = [
                self._anonymize_parse_data_command(command, anonymized_slots)
                for command in parse_data[COMMANDS]
            ]
        if PREDICTED_COMMANDS in parse_data:
            parse_data[PREDICTED_COMMANDS] = self._anonymize_predicted_commands(
                parse_data[PREDICTED_COMMANDS], anonymized_slots
            )
        for key in list(parse_data):
            if key not in _TEXT_LESS_PARSE_DATA_KEYS:
                del parse_data[key]

    def _anonymize_predicted_commands(
        self,
        predicted_commands: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Any:
        """Anonymize ``parse_data.predicted_commands`` (dict-by-component or list)."""
        if isinstance(predicted_commands, list):
            return [
                self._anonymize_parse_data_command(command, anonymized_slots)
                for command in predicted_commands
            ]
        if isinstance(predicted_commands, dict):
            return {
                component: (
                    [
                        self._anonymize_parse_data_command(command, anonymized_slots)
                        for command in commands
                    ]
                    if isinstance(commands, list)
                    else self._anonymize_message_metadata_value(
                        commands, anonymized_slots
                    )
                )
                for component, commands in predicted_commands.items()
            }
        return self._anonymize_message_metadata_value(
            predicted_commands, anonymized_slots
        )

    def _anonymize_parse_data_entity(
        self,
        entity: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Any:
        """Anonymize an entity's value and extra fields, keeping structural keys."""
        if not isinstance(entity, dict):
            return self._anonymize_message_metadata_value(entity, anonymized_slots)
        entity_type = entity.get(ENTITY_ATTRIBUTE_TYPE)
        metadata_key = entity_type if isinstance(entity_type, str) else None
        result: Dict[str, Any] = {}
        for key, item in entity.items():
            if key in _ENTITY_STRUCTURAL_KEYS_LEFT_UNCHANGED:
                result[key] = item
            elif key == VALUE_KEY:
                result[key] = self._anonymize_message_metadata_value(
                    item,
                    anonymized_slots,
                    metadata_key=metadata_key,
                    value_owner_key=metadata_key,
                )
            else:
                result[key] = self._anonymize_message_metadata_value(
                    item,
                    anonymized_slots,
                    metadata_key=key if isinstance(key, str) else None,
                    value_owner_key=metadata_key,
                )
        return self._mask_normalized_entity_value(entity, result)

    @staticmethod
    def _mask_normalized_entity_value(
        entity: Dict[str, Any], anonymized_entity: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Hide an extractor's normalized value once its surface text is masked.

        Duckling reports "14 March 1985" as `text`, and
        "1985-03-14T00:00:00.000+00:00" as `value` and again in
        `additional_info`. The normalized form never appears in the message,
        so neither the slot rules nor GLiNER spans can match it. When the
        surface text was masked but `value` still holds any of its original
        strings or numbers, `value` takes the masked surface text, and
        `additional_info` is dropped if it still holds any of them, such as one
        bound of a date interval.
        """
        surface_text = entity.get(TEXT_KEY)
        if not isinstance(surface_text, str):
            return anonymized_entity
        masked_text = anonymized_entity.get(TEXT_KEY)
        if masked_text == surface_text or VALUE_KEY not in entity:
            return anonymized_entity
        original_value = entity[VALUE_KEY]
        # Part of a structured value, such as one bound of a date interval,
        # may already be masked by a slot rule; the rest is still plaintext.
        if not _shares_a_leaf(anonymized_entity.get(VALUE_KEY), original_value):
            return anonymized_entity
        anonymized_entity[VALUE_KEY] = masked_text
        if _shares_a_leaf(
            anonymized_entity.get(_ENTITY_ADDITIONAL_INFO_KEY), original_value
        ):
            anonymized_entity.pop(_ENTITY_ADDITIONAL_INFO_KEY)
        return anonymized_entity

    def _anonymize_parse_data_command(
        self,
        command: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Any:
        """Anonymize every field of a command except its fixed structural keys.

        ``value`` is keyed by the slot ``name`` so a short number or boolean is
        masked only under its own slot. A string ``name`` is an identifier and
        is masked only when it equals a sensitive value. ``corrected_slots``
        entries are commands too, each keyed by its own slot name.
        """
        if not isinstance(command, dict):
            return self._anonymize_message_metadata_value(command, anonymized_slots)
        slot_name = command.get(_COMMAND_NAME_KEY)
        slot_key = slot_name if isinstance(slot_name, str) else None
        anonymized: Dict[str, Any] = {}
        for key, item in command.items():
            if key in _COMMAND_STRUCTURAL_KEYS_LEFT_UNCHANGED:
                anonymized[key] = item
            elif key == _COMMAND_NAME_KEY and isinstance(item, str):
                anonymized[key] = self._anonymize_parse_data_slot_name(
                    item, anonymized_slots
                )
            elif key == VALUE_KEY:
                anonymized[key] = self._anonymize_message_metadata_value(
                    item,
                    anonymized_slots,
                    metadata_key=slot_key,
                    value_owner_key=slot_key,
                )
            elif key == _CORRECTED_SLOTS_KEY and isinstance(item, list):
                anonymized[key] = [
                    self._anonymize_parse_data_command(entry, anonymized_slots)
                    for entry in item
                ]
            else:
                anonymized[key] = self._anonymize_message_metadata_value(
                    item,
                    anonymized_slots,
                    metadata_key=key if isinstance(key, str) else None,
                    value_owner_key=slot_key,
                )
        return anonymized

    def _anonymize_parse_data_slot_name(
        self,
        slot_name: str,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> Any:
        """Return a slot name masked only when it equals a sensitive value.

        Slot names come from the domain config, so substring replacement and
        GLiNER never run on them: either could rewrite a real slot. A name that
        equals a sensitive value is a leak, not a slot the engine can use.
        """
        for lookup_key, slot in anonymized_slots.items():
            if _original_plaintext_from_lookup_key(lookup_key) == slot_name:
                return slot.value
        return slot_name

    def _anonymize_bot_event(
        self,
        bot_event: BotUttered,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> BotUttered:
        """Anonymize the bot event if it contains sensitive information."""
        if bot_event.text:
            bot_event.text = self._anonymize_free_text(bot_event.text, anonymized_slots)
        else:
            structlogger.debug(
                "rasa.privacy.privacy_filter.bot_event_no_text",
            )
        self._anonymize_payload_in_place(bot_event.data, anonymized_slots)
        bot_event.anonymized_at = datetime.datetime.now(datetime.timezone.utc)
        return bot_event

    def _anonymize_payload_in_place(
        self,
        payload: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> None:
        """Recursively redact slot values and anonymize free-text PII in a payload."""
        if isinstance(payload, dict):
            for k, value in payload.items():
                self._update_payload(payload, k, value, anonymized_slots)
        elif isinstance(payload, list):
            for i, item in enumerate(payload):
                self._update_payload(payload, i, item, anonymized_slots)

    def _loop_through_anonymized_slots(
        self, anonymized_slots: Dict[str, SensitiveWrite], original_value: Any
    ) -> Any:
        updated_value = original_value
        for k, slot in anonymized_slots.items():
            original_slot_value = _original_plaintext_from_lookup_key(k)
            if not _should_substring_replace_plaintext(original_slot_value):
                continue
            updated_value = self._replace_slot_value_and_variants(
                updated_value, original_slot_value, slot.value
            )
        return updated_value

    def _update_payload(
        self,
        payload: Any,
        key: Any,
        value: Any,
        anonymized_slots: Dict[str, SensitiveWrite],
    ) -> None:
        """Recursively update the payload with anonymized values."""
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            payload[key] = self._anonymize_structured_number(
                value, anonymized_slots, key if isinstance(key, str) else None
            )
        elif isinstance(value, str):
            payload[key] = anonymize_payload_string(
                value,
                lambda text: self._anonymize_free_text(text, anonymized_slots),
                lambda text: self._loop_through_anonymized_slots(
                    anonymized_slots, text
                ),
                lambda number, containing_key: self._anonymize_structured_number(
                    number, anonymized_slots, containing_key
                ),
            )
        else:
            self._anonymize_payload_in_place(value, anonymized_slots)

    def _anonymize_value(self, slot: SensitiveWrite) -> str:
        """Anonymize the given slot value using the specified anonymization method."""
        slot_name = slot.key
        slot_value = slot.value
        anonymization_method = self.anonymization_rules[slot_name]

        if anonymization_method.method_type == AnonymizationType.REDACT:
            return self._redact(slot_value, anonymization_method)

        if anonymization_method.method_type == AnonymizationType.MASK:
            return self._mask(slot_name)

        # we won't reach this case, because the json schema specifies
        # the allowed methods, this is to satisfy the type checker
        return ""

    @staticmethod
    def _redact(slot_value: Any, anonymization_method: AnonymizationMethod) -> str:
        """Redact the given slot value using the specified anonymization method."""
        if not isinstance(slot_value, str):
            slot_value = json.dumps(slot_value)
        if anonymization_method.keep_left is not None:
            left_part = slot_value[: anonymization_method.keep_left]
        else:
            left_part = ""

        if anonymization_method.keep_right is not None:
            right_part = slot_value[-anonymization_method.keep_right :]
        else:
            right_part = ""

        return (
            left_part
            + anonymization_method.redaction_char
            * (len(slot_value) - len(left_part) - len(right_part))
            + right_part
        )

    @staticmethod
    def _mask(slot_name: str) -> str:
        """Mask the given slot value using the slot name."""
        return f"[{slot_name.upper()}]"

    @staticmethod
    def _strip_square_brackets(string: str) -> str:
        """Strip square brackets from the start and end of the string if present."""
        if len(string) >= 2 and string[0] == "[" and string[-1] == "]":
            return string[1:-1]
        return string

    def _anonymize_edge_cases(
        self, text: str, anonymized_slots: Dict[str, SensitiveWrite]
    ) -> str:
        """Anonymize edge cases in the text using GLiNER model.

        This method is used to detect PII entities in the text that are not
        covered by the slot-based anonymization rules. For example, when
        the user message contains PII entities that are not defined as slots,
        or when the slot is filled from a text input that could contain multiple
        PII entities, such as a from_text slot.

        This method uses the GLiNER model to predict entities in the text
        and replaces them with masked values. Every span it replaces is
        remembered for the rest of the `anonymize` call, and spans remembered
        earlier are replaced here as well: GLiNER finds "2715500356" in
        "my bank account number is 2715500356" but not in "2715500356" alone.
        If the GLiNER model is not loaded, it will skip this step and return
        the original text.
        """
        if self.model is None:
            structlogger.debug(
                "rasa.privacy.privacy_filter.gliner_model_not_loaded",
                event_info="GLiNER model is not loaded, skipping PII detection.",
            )
            return text

        entities = self.model.predict_entities(text, self.labels, threshold=0.85)

        all_anonymized_slot_values = [
            self._strip_square_brackets(str(slot.value))
            for slot in anonymized_slots.values()
        ]

        for entity in entities:
            structlogger.debug(
                "rasa.privacy.privacy_filter.pii_entity_found",
                entity=entity[ENTITY_LABEL_KEY],
            )

            entity_value = entity[TEXT_KEY]

            if (
                self._strip_square_brackets(entity_value.strip())
                in all_anonymized_slot_values
            ):
                # the entity that was found is already anonymized,
                # we shouldn't override the already anonymized value
                # with a masked value. GLiNER may return a rule's mask with
                # its brackets, e.g. "[PROJECT.CONTACT_EMAIL]" tagged as an
                # email; reusing that span would rewrite the rule's mask
                # everywhere else in the call.
                structlogger.debug(
                    "rasa.privacy.privacy_filter.pii_entity_already_anonymized",
                    entity=entity[ENTITY_LABEL_KEY],
                )
                continue

            mask = self._mask(entity[ENTITY_LABEL_KEY])
            text = text.replace(entity_value, mask)
            remember_detected_span(entity_value, mask)

        return mask_detected_spans(text)

    @staticmethod
    def _smart_replace(text: str, original_value: str, replacement: str) -> str:
        """Replace original_value with replacement in text.

        This method performs a string replacement in the text,
        with special handling for floats.
        If original_value is a float string like "24.0",
        also tries replacing the integer version "24".

        Args:
            text (str): The text to perform replacements on
            original_value (str): The value to replace
            replacement (str): The replacement value

        Returns:
            str: The text with replacements applied
        """
        # First try the original replacement
        result = text.replace(original_value, replacement)
        if text != result:
            return result

        # If replacement didn't happen and it's a float,
        # try replacing the integer version
        if "." in original_value:
            try:
                float_val = float(original_value)
                if float_val.is_integer():
                    int_version = str(int(float_val))
                    result = result.replace(int_version, replacement)
            except ValueError:
                structlogger.warning(
                    "rasa.privacy.privacy_filter.smart_replace_float_error",
                    event_info="Unable to anonymize float value.",
                )

        return result

    # Minimum length for variant (regex) matching to reduce false positives
    _VARIANT_MIN_LENGTH = 2

    def _replace_slot_value_and_variants(
        self, text: str, original_value: str, anonymized_slot_value: Any
    ) -> str:
        """Replace slot value and common display variants (whitespace, TTS-style).

        Runs exact replacement first (via _smart_replace), then if the slot value
        is suitable, applies a regex that matches the same character sequence
        with optional whitespace or '...' between characters (e.g. "12 34 56 78 9"
        or "1 2... 3 4... 5 6... 7 8... 9" for slot value "123456789").
        """
        replacement = (
            anonymized_slot_value
            if isinstance(anonymized_slot_value, str)
            else json.dumps(anonymized_slot_value)
        )
        result = self._smart_replace(text, original_value, replacement)
        if (
            not isinstance(original_value, str)
            or len(original_value) < self._VARIANT_MIN_LENGTH
        ):
            return result
        # Skip variant matching if value already contains separators we'd inject
        if "\n" in original_value or re.search(r"\.{2,}", original_value) is not None:
            return result

        try:
            sep = r"(?:\s|\.{2,}\s*)*"
            pattern = sep.join(re.escape(c) for c in original_value)
            regex = re.compile(pattern)
            result = regex.sub(replacement, result)
        except re.error as error:
            structlogger.warning(
                "rasa.privacy.privacy_filter._replace_slot_value_and_variants_error",
                event_info="Unable to anonymize slot value.",
                error=str(error),
            )
        return result


def _plaintext_write_value(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value)


def _sensitive_write_lookup_key(event: SensitiveWrite) -> str:
    """Return a lookup key that keeps a SlotSet and MemorySet of one write distinct."""
    return f"{event.type_name}:{event.key}:{_plaintext_write_value(event.value)}"


def _original_plaintext_from_lookup_key(lookup_key: str) -> str:
    """Return the original write value stored in a lookup key.

    Production keys are ``{event_type}:{slot_key}:{value}``. Unit tests that
    call ``_anonymize_event`` directly may still use ``{slot_key}:{value}``.
    """
    for prefix in (f"{MemorySet.type_name}:", f"{SlotSet.type_name}:"):
        if lookup_key.startswith(prefix):
            lookup_key = lookup_key[len(prefix) :]
            break
    return lookup_key.split(":", 1)[1]


def _slot_key_from_lookup_key(lookup_key: str) -> str:
    """Return the slot name stored in a sensitive-write lookup key."""
    for prefix in (f"{MemorySet.type_name}:", f"{SlotSet.type_name}:"):
        if lookup_key.startswith(prefix):
            lookup_key = lookup_key[len(prefix) :]
            break
    return lookup_key.split(":", 1)[0]


def _metadata_key_matches_slot(metadata_key: str, slot_key: str) -> bool:
    """Return whether ``metadata_key`` names the same field as ``slot_key``.

    Mantle writes ``project.cancer_detected`` while channel metadata repeats
    the leaf name ``cancer_detected``.
    """
    return metadata_key == slot_key or slot_key.endswith(f".{metadata_key}")


# Fewer than this many digits is an index or flag, not an identifier.
_LOW_CARDINALITY_NUMBER_DIGITS = 4


def _is_low_cardinality_number(value: float) -> bool:
    """Return whether ``value`` is short enough to collide with ordinary metadata."""
    return (
        sum(character.isdigit() for character in str(value))
        < _LOW_CARDINALITY_NUMBER_DIGITS
    )


# Exact typed matching (metadata bools, numbers) uses every sensitive write.
# Free-text paths substring-replace these tokens and must not rewrite them in
# ordinary utterances and payloads (e.g. "false alarm").
_PLAINTEXTS_SKIPPED_IN_FREE_TEXT = frozenset(
    {
        "",
        "[]",
        "{}",
        json.dumps(True),
        json.dumps(False),
    }
)

# A write's plaintext is its JSON encoding; only these can encode a dict or list.
_STRUCTURED_PLAINTEXT_PREFIXES = ("[", "{")


def _should_substring_replace_plaintext(plaintext: str) -> bool:
    """Return whether ``plaintext`` may be substring-replaced in free text.

    A numeric zero is skipped too: its digits occur inside other numbers, so
    a ``0.0`` write would rewrite ``10.05`` to ``1[MASK]5``.
    """
    if plaintext in _PLAINTEXTS_SKIPPED_IN_FREE_TEXT:
        return False
    return _parse_number(plaintext) != 0


def _parse_number(plaintext: str) -> Optional[float]:
    """Return ``plaintext`` as a number, or ``None`` if it is not a JSON number.

    Parsing (rather than comparing JSON text) lets ``25`` match ``25.0``.
    """
    try:
        parsed = json.loads(plaintext)
    except ValueError:
        return None
    if isinstance(parsed, bool) or not isinstance(parsed, (int, float)):
        return None
    return parsed


def _canonical_json(value: Any) -> Optional[str]:
    """Return ``value`` as key-sorted JSON, or ``None`` if JSON cannot encode it.

    Integral floats are written as ints, so ``[25.0]`` equals ``[25]`` like a
    scalar ``25.0`` equals ``25``.
    """
    try:
        return json.dumps(_integral_floats_as_ints(value), sort_keys=True)
    except (TypeError, ValueError):
        return None


def _integral_floats_as_ints(value: Any) -> Any:
    """Return a copy of ``value`` with every integral float, at any depth, an int."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {key: _integral_floats_as_ints(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_integral_floats_as_ints(item) for item in value]
    return value


def _canonical_structured_plaintext(plaintext: str) -> Optional[str]:
    """Return a write's JSON-encoded dict or list as key-sorted JSON.

    Returns ``None`` for a number or an ordinary string. The lookup key keeps a
    string write as the string itself, so a string that is itself JSON, such
    as ``'["j.doe@test.com"]'``, is read as that list. Such a write can then
    mask a structure holding exactly its content, which only masks more.
    """
    if not plaintext.startswith(_STRUCTURED_PLAINTEXT_PREFIXES):
        return None
    try:
        parsed = json.loads(plaintext)
    except ValueError:
        return None
    if not isinstance(parsed, (dict, list)):
        return None
    return _canonical_json(parsed)


def _has_high_cardinality_leaf(value: Any) -> bool:
    """Return whether ``value`` holds a non-empty string or a long number.

    Dict keys are field names, not data, so they do not count.
    """
    if isinstance(value, str):
        return bool(value)
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return not _is_low_cardinality_number(value)
    if isinstance(value, dict):
        return any(_has_high_cardinality_leaf(item) for item in value.values())
    if isinstance(value, list):
        return any(_has_high_cardinality_leaf(item) for item in value)
    return False
