"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class ElevenLabsVoice(ApiModel):
    voice_id: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    preview_url: Optional[str] = None
    labels: Optional[JsonValue] = None
    available_for_tiers: Optional[list[JsonValue]] = None
    high_quality_base_model_ids: Optional[list[JsonValue]] = None
    settings: Optional[JsonValue] = None
    samples: Optional[list[JsonValue]] = None
    fine_tuning: Optional[JsonValue] = None

@dataclass
class ElevenLabsUser(ApiModel):
    user_id: Optional[str] = None
    first_name: Optional[str] = None
    is_new_user: Optional[bool] = None
    is_onboarding_completed: Optional[bool] = None
    can_use_delayed_payment_methods: Optional[bool] = None
    subscription: Optional[JsonValue] = None
    subscription_extras: Optional[JsonValue] = None

@dataclass
class ElevenLabsAsr(ApiModel):
    quality: Optional[str] = None
    provider: Optional[str] = None
    user_input_audio_format: Optional[str] = None
    keywords: Optional[list[JsonValue]] = None

@dataclass
class ElevenLabsTurn(ApiModel):
    turn_timeout: Optional[float] = None
    silence_end_call_timeout: Optional[float] = None
    mode: Optional[str] = None

@dataclass
class ElevenLabsTts(ApiModel):
    model_id: Optional[str] = None
    voice_id: Optional[str] = None
    agent_output_audio_format: Optional[str] = None
    optimize_streaming_latency: Optional[int] = None
    stability: Optional[float] = None
    speed: Optional[float] = None
    similarity_boost: Optional[float] = None
    supported_voices: Optional[list[JsonValue]] = None
    pronunciation_dictionary_locators: Optional[list[JsonValue]] = None

@dataclass
class ElevenLabsConversationSettings(ApiModel):
    text_only: Optional[bool] = None
    max_duration_seconds: Optional[int] = None
    client_events: Optional[list[JsonValue]] = None

@dataclass
class ElevenLabsPrompt(ApiModel):
    prompt: Optional[str] = None
    llm: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    tool_ids: Optional[list[JsonValue]] = None
    mcp_server_ids: Optional[list[JsonValue]] = None
    native_mcp_server_ids: Optional[list[JsonValue]] = None
    knowledge_base: Optional[list[JsonValue]] = None
    built_in_tools: Optional[JsonValue] = None
    custom_llm: Optional[JsonValue] = None
    ignore_default_personality: Optional[bool] = None
    rag: Optional[JsonValue] = None
    timezone: Optional[str] = None
    tools: Optional[list[JsonValue]] = None

@dataclass
class ElevenLabsAgentSettings(ApiModel):
    first_message: Optional[str] = None
    language: Optional[str] = None
    dynamic_variables: Optional[JsonValue] = None
    prompt: Optional[ElevenLabsPrompt] = None

@dataclass
class ElevenLabsConversationConfig(ApiModel):
    asr: Optional[ElevenLabsAsr] = None
    turn: Optional[ElevenLabsTurn] = None
    tts: Optional[ElevenLabsTts] = None
    conversation: Optional[ElevenLabsConversationSettings] = None
    language_presets: Optional[JsonValue] = None
    agent: Optional[ElevenLabsAgentSettings] = None

@dataclass
class ElevenLabsAccessInfo(ApiModel):
    is_creator: Optional[bool] = None
    creator_name: Optional[str] = None
    creator_email: Optional[str] = None
    role: Optional[str] = None

@dataclass
class ElevenLabsMetadata(ApiModel):
    created_at_unix_secs: Optional[int] = None
    updated_at_unix_secs: Optional[int] = None

@dataclass
class ElevenLabsAgent(ApiModel):
    agent_id: Optional[str] = None
    name: Optional[str] = None
    conversation_config: Optional[ElevenLabsConversationConfig] = None
    metadata: Optional[ElevenLabsMetadata] = None
    platform_settings: Optional[JsonValue] = None
    phone_numbers: Optional[list[JsonValue]] = None
    workflow: Optional[JsonValue] = None
    access_info: Optional[ElevenLabsAccessInfo] = None
    tags: Optional[list[JsonValue]] = None
    created_at_unix_secs: Optional[int] = None

@dataclass
class ElevenLabsTool(ApiModel):
    id: Optional[str] = None
    tool_config: Optional[JsonValue] = None
    access_info: Optional[ElevenLabsAccessInfo] = None
    dependent_agents: Optional[list[JsonValue]] = None
    usage_stats: Optional[JsonValue] = None

@dataclass
class ElevenLabsToolDependentAgent(ApiModel):
    agent_id: Optional[str] = None
    name: Optional[str] = None
    type: Optional[str] = None
    created_at_unix_secs: Optional[int] = None
    access_level: Optional[str] = None

@dataclass
class ElevenLabsConversation(ApiModel):
    conversation_id: Optional[str] = None
    agent_id: Optional[str] = None
    agent_name: Optional[str] = None
    status: Optional[str] = None
    start_time_unix_secs: Optional[int] = None
    call_duration_secs: Optional[int] = None
    message_count: Optional[int] = None
    call_successful: Optional[str] = None
    transcript: Optional[list[JsonValue]] = None
    metadata: Optional[JsonValue] = None
    analysis: Optional[JsonValue] = None
