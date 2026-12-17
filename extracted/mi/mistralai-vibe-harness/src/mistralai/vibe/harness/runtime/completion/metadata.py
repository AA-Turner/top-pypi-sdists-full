"""Host-supplied metadata on the completion requests a Session sends to its provider.

Every host merges the same layers in the same order, so a model call carries the same
metadata whether it runs locally or as a Workflow activity.
"""

import inspect
from collections.abc import Callable, Mapping

from pydantic import JsonValue, TypeAdapter

from ..observability import ObservationContext, _guarded_host_call, completion_call_type
from .models import CompletionRequest

type CompletionMetadataSource = Callable[[], Mapping[str, str]]
"""Read once per model call Action, before its retries, so values that change stay current.

It runs synchronously on the event loop, so it must be fast and read from memory: a slow
source stalls every Session the loop runs. Metadata only attributes a call, so a source that
raises, or that returns something other than a mapping of string values, is logged and the
call goes on without the Host's metadata.
"""

type CompletionMetadata = Mapping[str, str] | CompletionMetadataSource
"""A host's completion metadata: fixed for the Session, or read for each model call.

Values are strings because the provider takes nothing else: the Mistral API refuses any other
value, and the whole call with it. It also takes at most 16 keys after the merge, where the
Runtime may add `session_id`, `message_id`, `first_message_id` and `call_type`, and 512
characters per value; the Host keeps within those limits.
"""

# The provider takes string values only, so the Host's values are checked before they join it.
_STRING_OBJECT: TypeAdapter[dict[str, str]] = TypeAdapter(dict[str, str])

# The observation context attributes that also attribute a completion.
_OBSERVATION_CONTEXT_METADATA_KEYS = ("session_id", "message_id", "first_message_id")

_EVENT = "Completion metadata source failed"


def completion_metadata_reader(
    metadata: CompletionMetadata | None,
) -> Callable[[], dict[str, str]]:
    """Resolve a Host's metadata to the reader its executor calls once per model call Action.

    A fixed mapping is copied and checked once, here; a source is read and checked on each
    call. Both go through the Runtime's Host callable guard: a mapping whose values are not
    strings, or that raises while it is read, is skipped like a source that raises, so bad
    metadata never fails Session open or a model call. The reader keeps the failures it has
    warned about, so each source and error type is logged as a warning once for the executor
    that holds the reader (one Session on the local host), then at debug level, and a source
    that always fails cannot flood the logs.
    """
    if metadata is None:
        return lambda: {}
    warned: set[tuple[str, str]] = set()
    if not callable(metadata):
        fixed_mapping = metadata

        def fixed_metadata() -> Mapping[str, str]:
            return fixed_mapping

        fixed = _read_guarded(fixed_metadata, warned)
        return lambda: dict(fixed)
    source = metadata
    return lambda: _read_guarded(source, warned)


def _read_guarded(
    source: Callable[[], Mapping[str, str]], warned: set[tuple[str, str]]
) -> dict[str, str]:
    resolved = _guarded_host_call(
        source,
        lambda: _string_object(source()),
        expected=(dict,),
        event=_EVENT,
        warned=warned,
    )
    return {} if resolved is None else resolved


def _string_object(value: object) -> object:
    """A checked copy of a mapping of strings; anything else as it is, for the guard to name.

    The copy comes first, so an error the mapping raises while it is read is logged as its own
    type. A coroutine, from an `async def` source, is closed so it is never left unawaited.
    """
    if inspect.iscoroutine(value):
        value.close()
        return value
    if not isinstance(value, Mapping):
        return value
    return _STRING_OBJECT.validate_python(dict(value))


def with_host_completion_metadata[RequestT: CompletionRequest](
    request: RequestT,
    host_metadata: Mapping[str, JsonValue],
    observation_context: ObservationContext | None,
) -> RequestT:
    """Return a copy of the request that carries the host's metadata.

    Later layers win: the request's own metadata, then the host's metadata, then the
    attributing fields of the observation context. When the host omits `call_type` (or supplies
    a blank or non-string value), the Runtime fills in its default `call_type`. With no host
    metadata and no attributing context field, the request is returned unchanged.
    """
    metadata = dict(host_metadata)
    if observation_context is not None:
        attributes = observation_context.attributes
        for key in _OBSERVATION_CONTEXT_METADATA_KEYS:
            value = attributes.get(key)
            if value is not None:
                metadata[key] = value
    if not metadata:
        return request
    host_call_type = metadata.get("call_type")
    call_type = (
        host_call_type
        if isinstance(host_call_type, str) and host_call_type.strip()
        else completion_call_type(request.purpose, request.iteration)
    )
    return request.model_copy(
        update={
            "metadata": {
                **(request.metadata or {}),
                **metadata,
                "call_type": call_type,
            }
        }
    )


__all__ = [
    "CompletionMetadata",
    "CompletionMetadataSource",
]
