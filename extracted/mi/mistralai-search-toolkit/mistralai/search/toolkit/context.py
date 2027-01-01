from collections.abc import Awaitable, Callable, Mapping
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

MistralHttpHeadersProvider = Callable[[], Awaitable[Mapping[str, str]]]


class MistralClientOptions(BaseModel):
    """Per-request overrides forwarded to Mistral API calls.

    Attributes:
        http_headers: Extra HTTP headers merged into every Mistral API
            request.  These take precedence over the instance-level headers
            configured on the component (embedder / extractor).
        http_headers_provider: Called right before every Mistral API request,
            retries and polls included; its headers take precedence over
            ``http_headers``. For values that can change during one call, such
            as a short-lived token. It may be awaited from another task than
            the call that built the context (an embedder sends a batch from a
            task of its own), so it carries what it needs rather than reading
            context variables.
    """

    model_config = ConfigDict(frozen=True)

    http_headers: dict[str, str] = Field(default_factory=dict)
    http_headers_provider: MistralHttpHeadersProvider | None = None


@runtime_checkable
class MistralClientContext(Protocol):
    """Protocol for contexts carrying Mistral client options.

    Users subclass ``IngestContext`` or ``RetrievalContext`` and add a
    ``mistral_client_options: MistralClientOptions`` field.
    """

    mistral_client_options: MistralClientOptions


class IngestContext(BaseModel):
    """Base context propagated through the ingestion stack.

    Subclass to add custom fields (e.g. tenant_id, tracing spans).
    """

    model_config = ConfigDict(frozen=True)


class RetrievalContext(BaseModel):
    """Base context propagated through the retrieval stack.

    Subclass to add custom fields (e.g. tenant_id, tracing spans).
    """

    model_config = ConfigDict(frozen=True)


async def resolve_mistral_http_headers(
    instance_headers: Mapping[str, str],
    context: IngestContext | RetrievalContext,
) -> dict[str, str]:
    """The HTTP headers for one Mistral API request: instance headers, then the context's.

    The context's ``http_headers`` override the instance headers, and its ``http_headers_provider``
    overrides both. Call it right before each request rather than once for several, so the
    provider's headers are current.

    Returns a **new** dict; no input is mutated.
    """
    merged = dict(instance_headers)
    if not isinstance(context, MistralClientContext):
        return merged
    options = context.mistral_client_options
    merged.update(options.http_headers)
    if options.http_headers_provider is not None:
        merged.update(await options.http_headers_provider())
    return merged


def merge_mistral_http_headers(
    instance_headers: dict[str, str],
    context: IngestContext | RetrievalContext,
) -> dict[str, str]:
    """Merge instance-level HTTP headers with per-request context headers.

    Context headers take precedence over instance headers.

    Returns a **new** dict; neither input is mutated.

    Raises:
        TypeError: If the context has an ``http_headers_provider``, which only
            ``resolve_mistral_http_headers`` can call.
    """
    merged = instance_headers.copy()
    if isinstance(context, MistralClientContext):
        if context.mistral_client_options.http_headers_provider is not None:
            raise TypeError("The context has an http_headers_provider: use resolve_mistral_http_headers")
        if context.mistral_client_options.http_headers:
            merged.update(context.mistral_client_options.http_headers)
    return merged
