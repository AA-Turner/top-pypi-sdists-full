"""Wire types for the Union LLM gateway guardrail protocol.

The gateway POSTs a `GuardrailRequest` to `{base_url}/guardrail/pre` before calling the model and
to `{base_url}/guardrail/post` after the model answers, and expects a `Verdict` back. These models
mirror the data-plane envelope field for field, so a guardrail written against them speaks the
same JSON a guardrail written in any other language does.
"""

from __future__ import annotations

import re
import time
from typing import Any, Literal

from pydantic import BaseModel, Field

# The gateway drops a `reason` that does not match this pattern, so it is checked here instead,
# where a typo fails loudly rather than vanishing from the event stream.
REASON_PATTERN = re.compile(r"^[a-z0-9_-]{1,64}$")


class Message(BaseModel):
    """One chat message, flattened to text. Non-text parts are not sent to guardrails."""

    role: str
    content: str = ""


class Input(BaseModel):
    messages: list[Message] = Field(default_factory=list)


class Output(BaseModel):
    """The model's answer. Present on the `post` stage only."""

    content: str = ""
    finish_reason: str | None = None
    # The full OpenAI `chat.completion` object, for non-streamed chat completions only.
    response: dict[str, Any] | None = None
    # True when a streamed answer outgrew the gateway's buffer and `content` holds a prefix.
    truncated: bool = False


class VirtualKey(BaseModel):
    id: str = ""
    name: str = ""


class GuardrailRequest(BaseModel):
    """The envelope the gateway sends for every guarded call."""

    request_id: str = ""
    stage: Literal["pre", "post"]
    virtual_key: VirtualKey = Field(default_factory=VirtualKey)
    provider: str = ""
    model: str = ""
    # chat_completion | text_completion | responses | decisions
    request_type: str = ""
    stream: bool = False
    input: Input = Field(default_factory=Input)
    output: Output | None = None
    # Values of the caller's `x-un-dim-<name>` headers, keyed by `<name>`.
    metadata: dict[str, str] = Field(default_factory=dict)

    def last_user_message(self) -> str:
        """The content of the most recent `user` message, or an empty string."""
        for m in reversed(self.input.messages):
            if m.role == "user":
                return m.content
        return ""

    def text(self) -> str:
        """The text this stage is about: the model's answer on `post`, the prompt on `pre`."""
        if self.stage == "post":
            return self.output.content if self.output else ""
        return "\n".join(m.content for m in self.input.messages)


class Verdict(BaseModel):
    """What the gateway should do with the call. Build one with `allow`, `block` or `cached`."""

    decision: Literal["pass", "fail", "cache_hit"]
    # Shown to the caller on `fail`. Never recorded.
    message: str | None = None
    # Recorded in the gateway's usage events on `fail`: a label, never user content.
    reason: str | None = None
    # An OpenAI `chat.completion` object returned in place of the model on `cache_hit`.
    response: dict[str, Any] | None = None

    @classmethod
    def allow(cls) -> Verdict:
        """Let the call proceed (`pre`) or return the model's answer (`post`)."""
        return cls(decision="pass")

    @classmethod
    def block(cls, message: str | None = None, reason: str | None = None) -> Verdict:
        """Refuse the call. The caller gets a 403 `guardrail_blocked` carrying `message`."""
        if reason is not None and not REASON_PATTERN.match(reason):
            raise ValueError(f"reason must match {REASON_PATTERN.pattern}, got {reason!r}")
        return cls(decision="fail", message=message, reason=reason)

    @classmethod
    def cached(cls, content: str | None = None, *, response: dict[str, Any] | None = None) -> Verdict:
        """Answer the call without calling the model. Valid on the `pre` stage only.

        Pass either the answer text as `content`, or a full OpenAI `chat.completion` object as
        `response`. The gateway fills in `id`, `model`, `created` and `usage` if they are missing.
        """
        if (content is None) == (response is None):
            raise ValueError("pass exactly one of content or response")
        if response is None:
            response = {
                "object": "chat.completion",
                "created": int(time.time()),
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": content},
                        "finish_reason": "stop",
                    }
                ],
            }
        return cls(decision="cache_hit", response=response)
