"""Mistral clients a Workflow worker opens for its own calls, outside the Session's model calls.

Private to the worker: never export these. The completion gateway client makes unbilled calls with the Session
caller's credential, and only Mistral-operated workers, which authenticate completions with identity headers, get it.
"""

from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from typing import Final, Self

import httpx
from pydantic import BaseModel, PrivateAttr

from mistralai.client import Mistral
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents._internal.mistral_clients import MistralClientFactory
from mistralai.vibe_agents.sdk.app import config
from mistralai.vibe_agents.sdk.app.worker import customer_metadata
from mistralai.vibe_agents.sdk.assembly import assemble
from mistralai.vibe_agents.sdk.assembly.connectors import RunAs, shared_workflow_mistral_client
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context

# Where the Workflow puts its Session's completion identity in the context of a Hook's Activity.
COMPLETION_IDENTITY_EXTENSION: Final = "vibe_agents.session_completion_identity"


@asynccontextmanager
async def workflow_client(run_as: RunAs) -> AsyncIterator[Mistral]:
    """A Mistral client for one call from a Workflow worker, as the given identity.

    In the worker's event loop, it is the call's own client around the worker's shared HTTP clients
    (``connectors.shared_workflow_mistral_client``):
    calls reuse their connections, and they stay open after the call, also when the call enters and leaves its client.
    Never close them, and never change their headers, cookies or hooks: every Session's calls go out with them, and
    their cookie policy refuses only the cookies that answers set, so a cookie set on them reaches every Session.
    A client whose HTTP clients are not shared is closed after the call.
    """
    client, shared = shared_workflow_mistral_client(run_as)
    try:
        yield client
    finally:
        # Its HTTP clients are its own, and Mistral does not close a client it was given.
        if not shared and client.sdk_configuration.async_client is not None:
            await client.sdk_configuration.async_client.aclose()


class SessionCompletionIdentity(BaseModel):
    """How the Session's completions authenticate at the completion gateway, as its caller.

    ``headers`` are fixed for the Session. Albe's flags for the caller's customer (no-log, training data, band) are
    read again before each call, so a call never goes out without them, nor with flags read for an earlier call
    (``customer_metadata.CompletionHeadersReader``).
    """

    headers: dict[str, str]
    customer_id: str
    vibe_training_user: str | None
    # Private, so never serialized: a prefetched read stays in the Session run that made it, also when a Hook's
    # Activity gets the identity.
    _read_headers: customer_metadata.CompletionHeadersReader = PrivateAttr(
        default_factory=customer_metadata.CompletionHeadersReader
    )

    @classmethod
    def for_caller(
        cls,
        principal: wire.Principal,
        *,
        sends_user_training_choice: bool,
        correlation_id: str | None,
        compliance_headers: Mapping[str, str] | None,
    ) -> Self:
        vibe_training_user = (
            str(principal.user_id) if principal.user_id is not None and sends_user_training_choice else None
        )
        return cls(
            headers={
                **assemble.build_completion_http_headers(principal, correlation_id=correlation_id),
                **(compliance_headers or {}),
            },
            customer_id=str(principal.customer_id),
            vibe_training_user=vibe_training_user,
        )

    async def customer_headers(self) -> dict[str, str]:
        return await self._read_headers.headers(self.customer_id, self.vibe_training_user)

    def prefetch_customer_headers(self) -> None:
        """Start reading the flags for the first model call of the Turn a message just started. Workflow code."""
        self._read_headers.prefetch(self.customer_id, self.vibe_training_user)


def _no_api_key() -> str | None:
    return None


def session_mistral_client() -> MistralClientFactory:
    """A factory of Mistral clients for a Hook's own model call, as the Session's caller.

    Where the Session's completions go to the completion gateway with identity headers, the client goes there too,
    with the same headers. Elsewhere, such as under ``agents serve``, it calls the public API as the Session's user.
    """
    context = retrieve_context()
    carried = context.trusted_extensions.get(COMPLETION_IDENTITY_EXTENSION) if context is not None else None
    if carried is None:
        return lambda: workflow_client(RunAs.AUTO)
    identity = SessionCompletionIdentity.model_validate(carried)

    @asynccontextmanager
    async def gateway_client() -> AsyncIterator[Mistral]:
        headers = {**identity.headers, **await identity.customer_headers()}
        async with httpx.AsyncClient(headers=headers) as http_client:
            # The headers are the only credential: a callable that answers None keeps the SDK from
            # falling back to `MISTRAL_API_KEY`, as a `None` key does.
            yield Mistral(
                api_key=_no_api_key,
                server_url=config.get_app_settings().completion_gateway_server_url,
                async_client=http_client,
            )

    return gateway_client
