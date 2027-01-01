"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class OpenAILambdaMessage(ApiModel):
    id: Optional[str] = None
    role: Optional[str] = None
    created: Optional[str] = None
    text: Optional[str] = None
    run_id: Optional[str] = None
    status: Optional[str] = None

@dataclass
class OpenAILambdaInitResult(ApiModel):
    status: Optional[str] = None
    id: Optional[str] = None
    run_id: Optional[str] = None
    thread_id: Optional[str] = None

@dataclass
class OpenAILambdaResult(ApiModel):
    status: Optional[str] = None
    messages: Optional[list[OpenAILambdaMessage]] = None
    run: Optional[OpenAILambdaInitResult] = None

@dataclass
class OpenAIOperationMessage(ApiModel):
    role: Optional[str] = None
    run_id: Optional[str] = None
    thread_id: Optional[str] = None
    text: Optional[str] = None

@dataclass
class OpenAIOperationResponse(ApiModel):
    id: Optional[str] = None
    assistant_id: Optional[str] = None
    thread_id: Optional[str] = None
    run_id: Optional[str] = None
    status: Optional[str] = None
    has_more: Optional[bool] = None
    data: Optional[list[OpenAIOperationMessage]] = None

@dataclass
class OpenAIChatChoice(ApiModel):
    index: Optional[int] = None
    role: Optional[str] = None
    content: Optional[str] = None
    finish_reason: Optional[str] = None

@dataclass
class OpenAIChatUsage(ApiModel):
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None

@dataclass
class OpenAIChatResponse(ApiModel):
    id: Optional[str] = None
    choices: Optional[list[OpenAIChatChoice]] = None
    usage: Optional[OpenAIChatUsage] = None

@dataclass
class OpenAIResponsesContent(ApiModel):
    type: Optional[str] = None
    text: Optional[str] = None

@dataclass
class OpenAIResponsesOutputItem(ApiModel):
    id: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    role: Optional[str] = None
    content: Optional[list[OpenAIResponsesContent]] = None

@dataclass
class OpenAIResponsesResult(ApiModel):
    output: Optional[list[OpenAIResponsesOutputItem]] = None

@dataclass
class OpenAILLMResponse(ApiModel):
    text: Optional[str] = None
    is_ok: Optional[bool] = None

@dataclass
class OpenAIAgentProfile(ApiModel):
    id: Optional[str] = None
    object: Optional[str] = None
    provider: Optional[str] = None
    name: Optional[str] = None
    model: Optional[str] = None
    instructions: Optional[str] = None
    description: Optional[str] = None
    tools: Optional[list[JsonValue]] = None
    mcp_servers: Optional[list[str]] = None
    created_at: Optional[int] = None
    updated_at: Optional[int] = None
