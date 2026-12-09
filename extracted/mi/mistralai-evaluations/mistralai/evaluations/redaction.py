"""Keep chosen record fields on this machine when a run is recorded in AI Studio."""

import asyncio
import inspect
import json
from collections.abc import Awaitable, Iterable, Iterator, Mapping, Sequence
from typing import Any, TypeGuard

import structlog
from pydantic import BaseModel, ConfigDict, PrivateAttr, field_validator
from pydantic.types import JsonValue

from mistralai.evaluations.utils import serialize_for_json

logger = structlog.get_logger(__name__)

REDACTED = "[redacted]"
# Shorter values ("FR", "yes", "42") are not masked in rationales: their copies are mostly not quotes.
_MIN_MASKED_LENGTH = 4
# Concurrent ``redact_text`` calls, for a subclass that calls a model.
_REDACT_TEXT_CONCURRENCY = 10

_INPUT = "input"
_OUTPUT = "output"
_RATIONALES = "rationales"
_CUSTOM = "custom"


class Redaction(BaseModel):
    """The parts of a run kept on this machine when the run is recorded in AI Studio.

    The task and the scorers still receive every field: only what is sent to AI Studio changes.

    - ``input``: fields of each input record that are not sent. A name no record has raises a
      ``ValueError`` before anything runs.
    - ``output``: fields of the task output that are not sent, or ``True`` to send no output. When
      fields are named, an output that is not a mapping (a plain string), or that lacks one of them,
      is not sent: a misspelled name would otherwise send the field it meant.
    - ``rationales``: whether score rationales and score metadata are sent. They stay local by
      default, since a scorer such as an LLM judge may quote a field it read. When sent, every exact
      copy of a redacted value in them is replaced by ``"[redacted]"``.

    Task and scorer error messages are always sent, with the same replacement.

    To clean the text that is still sent (a regex, a PII detector, a model), subclass ``Redaction``
    and override ``redact_text``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    input: tuple[str, ...] = ()
    output: tuple[str, ...] | bool = ()
    rationales: bool = False

    # Each text's cleaned version, so a text seen twice (the same field in many records) is cleaned once.
    _cleaned: dict[str, str] = PrivateAttr(default_factory=dict)
    # The calls in flight, so concurrent uploads of one text share a single call and a single result.
    # They and the concurrency limit belong to the running event loop: an instance may be reused by
    # several ``asyncio.run()`` calls.
    _in_flight: dict[str, "asyncio.Future[str]"] = PrivateAttr(default_factory=dict)
    _limit: asyncio.Semaphore | None = PrivateAttr(default=None)
    _loop: asyncio.AbstractEventLoop | None = PrivateAttr(default=None)

    @field_validator("input", mode="before")
    @classmethod
    def _one_input_name(cls, value: Any) -> Any:
        return (value,) if isinstance(value, str) else value

    @field_validator("output", mode="before")
    @classmethod
    def _one_output_name(cls, value: Any) -> Any:
        return (value,) if isinstance(value, str) else value

    def redact_text(self, text: str) -> str | Awaitable[str]:
        """Override to clean every text sent to AI Studio: the values of the fields still sent (input
        and output), and the rationales, score metadata, error messages and optimizer hypotheses.

        Return the text to send instead (sync or async). Called once per distinct text, at most 10 at a
        time. Return the same text for the same input: ``retry_failed_records()`` finds a record by its
        input as it was sent. When it raises, the text is replaced by ``"[redacted]"``.
        """
        return text

    @property
    def _cleans_text(self) -> bool:
        return type(self).redact_text is not Redaction.redact_text

    def run_info(self) -> dict[str, JsonValue]:
        """What the run records about its redaction in ``run_info``: field names, never values."""
        output: JsonValue = self.output if isinstance(self.output, bool) else list[JsonValue](self.output)
        info: dict[str, JsonValue] = {_INPUT: list(self.input), _OUTPUT: output, _RATIONALES: self.rationales}
        if self._cleans_text:
            info[_CUSTOM] = type(self).__qualname__
        return info

    @classmethod
    def from_run_info(cls, value: JsonValue | None) -> "Redaction | None":
        """The fields a run recorded with ``run_info()``, or None when it recorded none. A subclass's
        ``redact_text`` is not recorded: see ``custom_name()``."""
        if not isinstance(value, dict):
            return None
        return cls.model_validate({key: item for key, item in value.items() if key != _CUSTOM})

    @staticmethod
    def custom_name(value: JsonValue | None) -> str | None:
        """The ``Redaction`` subclass a run recorded with ``run_info()``, if it used one."""
        if not isinstance(value, dict):
            return None
        name = value.get(_CUSTOM)
        return name if isinstance(name, str) else None

    def check_input_fields(self, records: Sequence[Mapping[str, Any]]) -> None:
        """Raise when an ``input`` field is in no record: a typo would send the field it meant."""
        if not records:
            return
        known = {key for record in records for key in record}
        unknown = [name for name in self.input if name not in known]
        if unknown:
            msg = (
                f"redaction: no record has the input field(s) {', '.join(repr(name) for name in unknown)}. "
                f"Record fields: {', '.join(repr(name) for name in sorted(known))}."
            )
            raise ValueError(msg)

    async def input_payload(self, record: Mapping[str, Any]) -> dict[str, JsonValue]:
        """The input record as sent to AI Studio."""
        kept = {key: serialize_for_json(value) for key, value in record.items() if key not in self.input}
        (cleaned,) = await self.clean([kept])
        return cleaned if isinstance(cleaned, dict) else {}

    def output_payload(self, output: Any) -> JsonValue:
        """The task output without the redacted fields (``clean`` still applies to what is left)."""
        if output is None or self.output is True:
            return None
        serialized = serialize_for_json(output)
        if not self.output:
            return serialized
        if not isinstance(serialized, dict):
            return None
        missing = [name for name in self.output if name not in serialized]
        if missing:
            logger.warning(
                "redaction: an output lacks the output field(s) to keep local, so it is not sent",
                missing=missing,
                fields=sorted(serialized),
            )
            return None
        return {key: value for key, value in serialized.items() if key not in self.output}

    def secrets(self, record: Mapping[str, Any], outputs: Iterable[Any] = ()) -> list[str]:
        """The redacted values of a record and its outputs, to mask in the text that is still sent."""
        values: list[Any] = [record[name] for name in self.input if name in record]
        for output in outputs:
            values.extend(self._redacted_output_values(output))
        found = {text for value in values for text in _texts(serialize_for_json(value))}
        # Longest first, so a value is masked whole before a shorter one inside it.
        return sorted(found, key=len, reverse=True)

    def _redacted_output_values(self, output: Any) -> list[Any]:
        if output is None:
            return []
        if isinstance(self.output, bool):
            return [output] if self.output else []
        if not self.output:
            return []
        if not isinstance(output, Mapping):
            return [output]
        return [output[name] for name in self.output if name in output]

    def score_payload(
        self, rationale: str | None, metadata: dict[str, JsonValue], secrets: Sequence[str]
    ) -> tuple[str | None, dict[str, JsonValue]]:
        """A score's rationale and metadata without the redacted values (``clean`` still applies)."""
        if not self.rationales:
            return None, {}
        masked_metadata = mask_json(metadata, secrets)
        return mask(rationale, secrets), masked_metadata if isinstance(masked_metadata, dict) else {}

    async def matching_inputs(self, records: Sequence[Mapping[str, Any]]) -> list[dict[str, JsonValue]]:
        """The inputs a retry matches against the run's records, as the run stored them.

        Raises when two records differ only by redacted fields: the run cannot tell them apart.
        """
        payloads = [await self.input_payload(record) for record in records]
        seen: set[str] = set()
        for payload in payloads:
            key = json.dumps(payload, sort_keys=True)
            if key in seen:
                msg = (
                    "Cannot retry this run: some records differ only by the input fields it kept local "
                    f"({', '.join(repr(name) for name in self.input)}), so AI Studio cannot tell them apart. "
                    "Give each record a field that identifies it (such as an id) and keep it out of "
                    "`redaction`, then run again."
                )
                raise ValueError(msg)
            seen.add(key)
        return payloads

    async def clean(self, values: Sequence[JsonValue]) -> list[JsonValue]:
        """``values`` with ``redact_text`` applied to each of their strings, in one round of calls."""
        if not self._cleans_text:
            return list(values)
        texts = {text for value in values for text in _strings(value)}
        # Shielded: a cancelled caller must not cancel a call other callers share.
        await asyncio.gather(*(asyncio.shield(self._cleaning(text)) for text in texts if text not in self._cleaned))
        return [_replace_strings(value, self._cleaned) for value in values]

    def _cleaning(self, text: str) -> "asyncio.Future[str]":
        """The call cleaning ``text``: the one in flight, or a new one that stores its result."""
        loop = asyncio.get_running_loop()
        if self._loop is not loop:
            # Earlier loops are closed or idle: their calls and limit cannot be awaited here.
            self._loop, self._limit, self._in_flight = loop, asyncio.Semaphore(_REDACT_TEXT_CONCURRENCY), {}
        future = self._in_flight.get(text)
        if future is None or future.cancelled():
            future = asyncio.ensure_future(self._clean_one(text))
            self._in_flight[text] = future
        return future

    async def _clean_one(self, text: str) -> str:
        try:
            result = await self._call_redact_text(text)
        finally:
            # Also when cancelled (the loop shuts down): a later call cleans the text again.
            self._in_flight.pop(text, None)
        self._cleaned[text] = result
        return result

    async def _call_redact_text(self, text: str) -> str:
        assert self._limit is not None
        async with self._limit:
            try:
                result = self.redact_text(text)
                if inspect.isawaitable(result):
                    result = await result
            except Exception as e:
                # The error may quote the text: only its type is logged.
                logger.warning("redact_text() failed: the text is sent as [redacted]", error_type=type(e).__name__)
                return REDACTED
        if not isinstance(result, str):
            logger.warning("redact_text() did not return a str: the text is sent as [redacted]")
            return REDACTED
        return result


def _texts(value: JsonValue) -> Iterator[str]:
    """The strings of a JSON value worth masking: each one whole, and each of its lines."""
    for text in _strings(value, numbers=True):
        candidates = [text, *text.splitlines()]
        yield from (item.strip() for item in candidates if len(item.strip()) >= _MIN_MASKED_LENGTH)


def _strings(value: JsonValue, *, numbers: bool = False) -> Iterator[str]:
    """The strings of a JSON value, and with ``numbers`` the text of its numbers too."""
    if isinstance(value, str):
        yield value
    elif numbers and _is_number(value):
        # A judge quotes a number as text: "order 4471".
        yield from _number_texts(value)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item, numbers=numbers)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item, numbers=numbers)


def _replace_strings(value: JsonValue, replacements: Mapping[str, str]) -> JsonValue:
    if isinstance(value, str):
        return replacements.get(value, value)
    if isinstance(value, dict):
        return {key: _replace_strings(item, replacements) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_strings(item, replacements) for item in value]
    return value


def mask(text: str | None, secrets: Sequence[str]) -> str | None:
    """``text`` with every exact copy of a secret replaced by ``"[redacted]"``."""
    if not text:
        return text
    for secret in secrets:
        if secret in text:
            text = text.replace(secret, REDACTED)
    return text


def mask_json(value: JsonValue, secrets: Sequence[str]) -> JsonValue:
    """``mask`` applied to every string of a JSON value."""
    if not secrets:
        return value
    if isinstance(value, str):
        return mask(value, secrets)
    if isinstance(value, dict):
        return {key: mask_json(item, secrets) for key, item in value.items()}
    if isinstance(value, list):
        return [mask_json(item, secrets) for item in value]
    if _is_number(value) and any(text in secrets for text in _number_texts(value)):
        return REDACTED
    return value


def _is_number(value: object) -> TypeGuard[int | float]:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _number_texts(value: float) -> list[str]:
    """How a number reads in text: 4471.0 (pandas turns ints into floats) also as 4471."""
    if isinstance(value, float) and value.is_integer():
        return [str(value), str(int(value))]
    return [str(value)]
