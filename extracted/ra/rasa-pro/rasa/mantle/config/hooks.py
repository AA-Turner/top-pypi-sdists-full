"""Shipped-hook switches authored under ``hooks`` in agent.yml."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, StrictBool


class HookSetting(BaseModel):
    """Whether one shipped hook runs.

    ``enabled`` defaults to true. Only a real boolean is accepted. Other keys
    are rejected so a typo is not stored.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    enabled: StrictBool = True


class HooksConfig(BaseModel):
    """Per-hook settings from the ``hooks`` block in agent.yml.

    Each field is one public hook name. Omitting the block, a name, or
    ``enabled`` leaves that shipped hook enabled.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    on_turn_started: HookSetting = Field(default_factory=HookSetting)
    on_turn_finished: HookSetting = Field(default_factory=HookSetting)
    on_incoming_message: HookSetting = Field(default_factory=HookSetting)
    modify_incoming_message: HookSetting = Field(default_factory=HookSetting)
    on_model_request: HookSetting = Field(default_factory=HookSetting)
    modify_model_request: HookSetting = Field(default_factory=HookSetting)
    on_model_response: HookSetting = Field(default_factory=HookSetting)
    modify_model_response: HookSetting = Field(default_factory=HookSetting)
    on_tool_call: HookSetting = Field(default_factory=HookSetting)
    modify_tool_call: HookSetting = Field(default_factory=HookSetting)
    on_tool_result: HookSetting = Field(default_factory=HookSetting)
    modify_tool_result: HookSetting = Field(default_factory=HookSetting)
    on_knowledge_query: HookSetting = Field(default_factory=HookSetting)
    modify_knowledge_query: HookSetting = Field(default_factory=HookSetting)
    on_knowledge_results: HookSetting = Field(default_factory=HookSetting)
    modify_knowledge_results: HookSetting = Field(default_factory=HookSetting)
    on_outgoing_message: HookSetting = Field(default_factory=HookSetting)
    modify_outgoing_message: HookSetting = Field(default_factory=HookSetting)
