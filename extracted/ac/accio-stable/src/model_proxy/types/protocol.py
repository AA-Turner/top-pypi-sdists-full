"""LLM-call protocols shared by Model Proxy and Agent Harnesses."""

from enum import Enum
from urllib.parse import urlparse


class LLMCallProtocol(str, Enum):
    """Supported generation protocol families."""

    OPENAI_CHAT_COMPLETIONS = "openai_chat_completions"
    ANTHROPIC_MESSAGES = "anthropic_messages"
    OPENAI_RESPONSES = "openai_responses"

    @property
    def path_suffix(self) -> str:
        """Return the native HTTP endpoint suffix for this protocol."""

        return {
            self.OPENAI_CHAT_COMPLETIONS: "/v1/chat/completions",
            self.ANTHROPIC_MESSAGES: "/v1/messages",
            self.OPENAI_RESPONSES: "/v1/responses",
        }[self]

    @classmethod
    def from_url(cls, url: str) -> "LLMCallProtocol":
        """Infer a protocol from an absolute URL's path suffix."""

        path = urlparse(url).path.rstrip("/")
        for protocol in cls:
            if path.endswith(protocol.path_suffix.removeprefix("/v1")):
                return protocol
        raise ValueError("unsupported upstream LLM-call URL path")
