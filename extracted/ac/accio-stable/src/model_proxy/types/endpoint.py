"""Supported request endpoints; MODELS is discovery, not a generation codec."""

from enum import Enum

from model_proxy.types.protocol import LLMCallProtocol


class ModelEndpoint(str, Enum):
    CHAT_COMPLETIONS = "chat_completions"
    MESSAGES = "messages"
    RESPONSES = "responses"
    MODELS = "models"

    @property
    def llmcall_protocol(self) -> LLMCallProtocol:
        """Return the generation protocol represented by this endpoint."""

        mapping = {
            self.CHAT_COMPLETIONS: LLMCallProtocol.OPENAI_CHAT_COMPLETIONS,
            self.MESSAGES: LLMCallProtocol.ANTHROPIC_MESSAGES,
            self.RESPONSES: LLMCallProtocol.OPENAI_RESPONSES,
        }
        try:
            return mapping[self]
        except KeyError as exc:
            raise ValueError("models is not an LLM-call protocol") from exc
