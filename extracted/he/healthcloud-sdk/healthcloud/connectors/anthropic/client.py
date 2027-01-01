"""SDK client for the Anthropic connector.

Routes
------
POST /connectors/anthropic/message
"""

from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    AnthropicMessageRequest,
)
from .models import AnthropicMessageResponse

#: Slug used in every gateway path for this connector.
_SLUG = "anthropic"


class AnthropicClient(ConnectorClient):
    """SDK client for the Anthropic (Claude) connector.

    Parameters
    ----------
    gateway_url:
        Resolved connectors base URL, e.g.
        ``https://dev-api-connectors.health.cloud``.  Do NOT hardcode a
        hostname here; use :func:`healthcloud.config.resolve_base_url` or
        the ``connectors_gateway_url`` override on ``HCSDK``.
    api_key:
        Anthropic API key supplied explicitly by the application.
    mode:
        ``"sandbox"`` (default) or ``"live"``. Live mode must be selected
        explicitly when creating the connector client.
    """

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("anthropic", api_key=api_key)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {"api_key": api_key, "mode": mode}

    def message(self, request: AnthropicMessageRequest) -> AnthropicMessageResponse:
        messages = request.messages
        model = request.model
        max_tokens = request.max_tokens
        system = request.system
        temperature = request.temperature
        """Send a message to Claude.

        Routes to ``POST /connectors/anthropic/message``.

        Parameters
        ----------
        messages:
            List of message dicts in the Anthropic format, e.g.
            ``[{"role": "user", "content": "Hello"}]``.
        model:
            Claude model identifier (e.g. ``"claude-3-5-sonnet-20241022"``).
            Omit to use the connector default.
        max_tokens:
            Maximum tokens to generate.
        system:
            Optional system prompt string.
        temperature:
            Sampling temperature in ``[0.0, 1.0]``.
        """
        body = self._merge(
            self._creds,
            {
                "messages": messages,
                "model": model,
                "max_tokens": max_tokens,
                "system": system,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "message"), body)
        return AnthropicMessageResponse.from_dict(raw)
