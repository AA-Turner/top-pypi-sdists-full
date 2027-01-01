"""CALM compatibility wrapper for the v1 channel contract."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    List,
    Optional,
    Text,
)
from urllib.parse import urljoin

from sanic import Blueprint, Sanic

from rasa.api.channels._auth import (
    BASIC_AUTH_SCHEME as BASIC_AUTH_SCHEME,
)
from rasa.api.channels._auth import (
    ResponseWithAuthRequested as ResponseWithAuthRequested,
)
from rasa.api.channels._auth import (
    create_auth_requested_response_provider as create_auth_requested_response_provider,
)
from rasa.api.channels._auth import (
    decode_bearer_token as decode_bearer_token,
)
from rasa.api.channels._auth import (
    decode_jwt as decode_jwt,
)
from rasa.api.channels._auth import (
    requires_basic_auth as requires_basic_auth,
)
from rasa.api.channels._response import ResponseWriter as ResponseWriter
from rasa.api.channels._runtime import (
    RuntimeAgent as RuntimeAgent,
)
from rasa.api.channels._runtime import (
    caller_requested_streaming as caller_requested_streaming,
)
from rasa.api.channels._runtime import (
    complete_channel_turn as complete_channel_turn,
)
from rasa.api.channels.v1.base import (
    InputChannel as V1InputChannel,
)
from rasa.api.channels.v1.base import (
    OutputChannel as V1OutputChannel,
)
from rasa.api.channels.v1.collector import (
    CollectingOutputChannel as V1CollectingOutputChannel,
)
from rasa.api.channels.v1.types import (
    ChannelSettings,
)
from rasa.api.channels.v1.types import (
    OnNewMessageType as OnNewMessageType,
)
from rasa.api.channels.v1.types import (
    OutputDeliveryResult as OutputDeliveryResult,
)
from rasa.api.channels.v1.types import (
    UserMessage as UserMessage,
)

if TYPE_CHECKING:
    from rasa.core.processor import MessageProcessor


class OutputChannel(V1OutputChannel):
    """Compatibility base for existing ``rasa.core`` output channels."""


class CollectingOutputChannel(V1CollectingOutputChannel, OutputChannel):
    """Compatibility import for the v1 collecting output channel."""


class InputChannel(V1InputChannel):
    """Compatibility base for existing ``rasa.core`` input channels."""

    @classmethod
    def from_credentials(cls, credentials: Optional[Dict[str, Any]]) -> InputChannel:
        """Build a CALM channel from the legacy credentials mapping."""
        channel = cls()
        channel.connect(ChannelSettings(params=dict(credentials or {})))
        return channel

    def conversation_blueprint(self, agent: RuntimeAgent) -> Optional[Blueprint]:
        """Define a legacy blueprint that receives the runtime agent directly."""
        return None

    async def on_async_task_update(
        self,
        conversation_id: Text,
        task_id: Text,
        processor: "MessageProcessor",
    ) -> bool:
        """Handle an async task update for a conversation owned by this channel.

        Returns:
            ``True`` if the channel delivered a pending async update.
        """
        output_channel = self.get_output_channel_for_conversation(conversation_id)
        if output_channel is None:
            return False

        return await processor.deliver_pending_async_update(
            conversation_id=conversation_id,
            output_channel=output_channel,
            input_channel=self.name(),
        )


def register(
    input_channels: List[InputChannel], app: Sanic, route: Optional[Text]
) -> None:
    """Registers input channel blueprints with Sanic."""

    async def handler(message: UserMessage) -> None:
        await app.ctx.agent.handle_message(message)

    for channel in input_channels:
        if route:
            p = urljoin(route, channel.url_prefix())
        else:
            # Sanic 25 skips url_prefix=None when registering, so Blueprint's
            # own prefix applies. Channel code often passes Blueprint(name,
            # __name__), which sets that prefix to the module path. "" forces
            # an empty override (Sanic 22 behaviour when route is unset).
            p = ""

        legacy_blueprint = getattr(channel, "conversation_blueprint", None)
        blueprint = (
            legacy_blueprint(RuntimeAgent(app))
            if legacy_blueprint is not None
            else None
        ) or channel.blueprint(handler)
        if blueprint is None:
            raise NotImplementedError(
                f"{channel.__class__.__name__} needs to provide blueprint()."
            )

        app.blueprint(blueprint, url_prefix=p)

    app.ctx.input_channels = input_channels
