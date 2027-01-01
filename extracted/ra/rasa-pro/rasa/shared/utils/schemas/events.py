from rasa.shared.engine_version import ENGINE_VERSION_KEY

ENTITIES_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "start": {"type": "integer"},
            "end": {"type": "integer"},
            "entity": {"type": "string"},
            "confidence": {"type": "number"},
            "extractor": {"type": ["string", "null"]},
            "value": {},
            "role": {"type": ["string", "null"]},
            "group": {"type": ["string", "null"]},
        },
        "required": ["entity", "value"],
    },
}

INTENT = {
    "type": "object",
    "properties": {"name": {"type": "string"}, "confidence": {"type": "number"}},
}

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "responses": {
            "type": "array",
            "items": {"type": "object", "properties": {"text": {"type": "string"}}},
        },
        "response_templates": {
            "type": "array",
            "items": {"type": "object", "properties": {"text": {"type": "string"}}},
        },
        "confidence": {"type": "number"},
        "intent_response_key": {"type": "string"},
        "utter_action": {"type": "string"},
        "template_name": {"type": "string"},
    },
}

RANKING_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "number"},
            "confidence": {"type": "number"},
            "intent_response_key": {"type": "string"},
        },
    },
}

USER_UTTERED = {
    "properties": {
        "event": {"const": "user"},
        "text": {"type": ["string", "null"]},
        "input_channel": {"type": ["string", "null"]},
        "message_id": {"type": ["string", "null"]},
        "parse_data": {
            "type": "object",
            "properties": {
                "text": {"type": ["string", "null"]},
                "intent_ranking": {"type": "array", "items": INTENT},
                "intent": INTENT,
                "entities": ENTITIES_SCHEMA,
                "response_selector": {
                    "type": "object",
                    "oneOf": [
                        {"properties": {"all_retrieval_intents": {"type": "array"}}},
                        {
                            "patternProperties": {
                                "[\\w/]": {
                                    "type": "object",
                                    "properties": {
                                        "response": RESPONSE_SCHEMA,
                                        "ranking": RANKING_SCHEMA,
                                    },
                                }
                            }
                        },
                    ],
                },
            },
        },
    }
}

ACTION_EXECUTED = {
    "properties": {
        "event": {"const": "action"},
        "policy": {"type": ["string", "null"]},
        "confidence": {"type": ["number", "null"]},
        "name": {"type": ["string", "null"]},
        "hide_rule_turn": {"type": "boolean"},
        "action_text": {"type": ["string", "null"]},
    }
}

SLOT_SET = {
    "properties": {"event": {"const": "slot"}, "name": {"type": "string"}, "value": {}},
    "required": ["name", "value"],
}
MEMORY_SET = {
    "properties": {
        "event": {"const": "memory_set"},
        "key": {"type": "string"},
        "value": {},
    },
    "required": ["event", "key", "value"],
}
MEMORY_CLEARED = {
    "properties": {
        "event": {"const": "memory_cleared"},
        "key": {"type": "string"},
    },
    "required": ["event", "key"],
}

ENTITIES_ADDED = {
    "properties": {"event": {"const": "entities"}, "entities": ENTITIES_SCHEMA},
    "required": ["entities"],
}

USER_UTTERED_FEATURIZATION = {"properties": {"event": {"const": "user_featurization"}}}
REMINDER_CANCELLED = {"properties": {"event": {"const": "cancel_reminder"}}}
REMINDER_SCHEDULED = {"properties": {"event": {"const": "reminder"}}}
ACTION_EXECUTION_REJECTED = {
    "properties": {"event": {"const": "action_execution_rejected"}}
}
FORM_VALIDATION = {"properties": {"event": {"const": "form_validation"}}}
LOOP_INTERRUPTED = {"properties": {"event": {"const": "loop_interrupted"}}}
FORM = {"properties": {"event": {"const": "form"}}}
ACTIVE_LOOP = {"properties": {"event": {"const": "active_loop"}}}
ALL_SLOTS_RESET = {"properties": {"event": {"const": "reset_slots"}}}
CONVERSATION_RESUMED = {"properties": {"event": {"const": "resume"}}}
CONVERSATION_PAUSED = {"properties": {"event": {"const": "pause"}}}
CONVERSATION_INACTIVE = {"properties": {"event": {"const": "inactive"}}}
FOLLOWUP_ACTION = {"properties": {"event": {"const": "followup"}}}
STORY_EXPORTED = {"properties": {"event": {"const": "export"}}}
RESTARTED = {"properties": {"event": {"const": "restart"}}}
ACTION_REVERTED = {"properties": {"event": {"const": "undo"}}}
USER_UTTERANCE_REVERTED = {"properties": {"event": {"const": "rewind"}}}
BOT_UTTERED = {"properties": {"event": {"const": "bot"}}}
SESSION_STARTED = {
    "properties": {
        "event": {"const": "session_started"},
        ENGINE_VERSION_KEY: {"type": "string"},
    }
}
SESSION_ENDED = {"properties": {"event": {"const": "session_ended"}}}
AGENT_UTTERED = {"properties": {"event": {"const": "agent"}}}
FLOW_STARTED = {
    "properties": {"event": {"const": "flow_started"}, "flow_id": {"type": "string"}}
}
FLOW_INTERRUPTED = {
    "properties": {
        "event": {"const": "flow_interrupted"},
        "flow_id": {"type": "string"},
        "step_id": {"type": "string"},
    }
}
FLOW_RESUMED = {
    "properties": {
        "event": {"const": "flow_resumed"},
        "flow_id": {"type": "string"},
        "step_id": {"type": "string"},
    }
}
FLOW_COMPLETED = {
    "properties": {
        "event": {"const": "flow_completed"},
        "flow_id": {"type": "string"},
        "step_id": {"type": "string"},
    }
}
FLOW_CANCELLED = {
    "properties": {
        "event": {"const": "flow_cancelled"},
        "flow_id": {"type": "string"},
        "step_id": {"type": "string"},
    }
}
SKILL_ACTIVATED = {
    "properties": {
        "event": {"const": "skill_activated"},
        "skill_id": {"type": "string"},
    },
    "required": ["event", "skill_id"],
}
SKILL_COMPLETED = {
    "properties": {
        "event": {"const": "skill_completed"},
        "skill_id": {"type": "string"},
    },
    "required": ["event", "skill_id"],
}
SKILL_CANCELLED = {
    "properties": {
        "event": {"const": "skill_cancelled"},
        "skill_id": {"type": "string"},
        "step_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "step_id"],
}
SKILL_INTERRUPTED = {
    "properties": {
        "event": {"const": "skill_interrupted"},
        "skill_id": {"type": "string"},
        "step_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "step_id"],
}
SKILL_RESUMED = {
    "properties": {
        "event": {"const": "skill_resumed"},
        "skill_id": {"type": "string"},
        "step_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "step_id"],
}
ORDERED_BLOCK_ENTERED = {
    "properties": {
        "event": {"const": "ordered_block_entered"},
        "skill_id": {"type": "string"},
        "block_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "block_id"],
}
ORDERED_BLOCK_COMPLETED = {
    "properties": {
        "event": {"const": "ordered_block_completed"},
        "skill_id": {"type": "string"},
        "block_id": {"type": "string"},
        "step_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "block_id", "step_id"],
}
ORDERED_BLOCK_CANCELLED = {
    "properties": {
        "event": {"const": "ordered_block_cancelled"},
        "skill_id": {"type": "string"},
        "block_id": {"type": "string"},
        "step_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "block_id", "step_id"],
}
ORDERED_BLOCK_INTERRUPTED = {
    "properties": {
        "event": {"const": "ordered_block_interrupted"},
        "skill_id": {"type": "string"},
        "block_id": {"type": "string"},
        "step_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "block_id", "step_id"],
}
ORDERED_BLOCK_RESUMED = {
    "properties": {
        "event": {"const": "ordered_block_resumed"},
        "skill_id": {"type": "string"},
        "block_id": {"type": "string"},
        "step_id": {"type": "string"},
    },
    "required": ["event", "skill_id", "block_id", "step_id"],
}
AGENT_STARTED = {
    "properties": {
        "event": {"const": "agent_started"},
        "agent_id": {"type": "string"},
        "flow_id": {"type": "string"},
    }
}
MCP_TOOL_EXECUTED = {
    "properties": {
        "event": {"const": "mcp_tool_executed"},
        "tool_name": {"type": "string"},
        "arguments": {"type": "object"},
        "result": {},
        "is_error": {"type": "boolean"},
        "error_message": {"type": ["string", "null"]},
    },
    "required": ["event", "tool_name", "arguments"],
}
TOOL_EXECUTED = {
    "properties": {
        "event": {"const": "tool_executed"},
        "tool_name": {"type": "string"},
        "arguments": {"type": "object"},
        "source": {"enum": ["local", "mcp"]},
        "mcp_server": {"type": ["string", "null"]},
        "result": {},
        "is_error": {"type": "boolean"},
        "error_message": {"type": ["string", "null"]},
        "is_hint": {"type": ["boolean", "null"]},
    },
    "required": ["event", "tool_name", "arguments", "source"],
}
UNSUPPORTED_REQUEST_CLASSIFIED = {
    "properties": {
        "event": {"const": "unsupported_request_classified"},
        "label": {"type": "string"},
        "reason": {"type": "string"},
        "user_message": {"type": "string"},
    },
    "required": ["event", "label", "reason", "user_message"],
}
INTERNAL_ERROR_HANDLED = {
    "properties": {
        "event": {"const": "internal_error_handled"},
        "reason": {"type": "string"},
        "handled_by": {"type": "string"},
    },
    "required": ["event", "reason", "handled_by"],
}
AGENT_COMPLETED = {
    "properties": {
        "event": {"const": "agent_completed"},
        "agent_id": {"type": "string"},
        "flow_id": {"type": "string"},
        "status": {"type": "string"},
    }
}
AGENT_INTERRUPTED = {
    "properties": {
        "event": {"const": "agent_interrupted"},
        "agent_id": {"type": "string"},
        "flow_id": {"type": "string"},
    }
}
AGENT_RESUMED = {
    "properties": {
        "event": {"const": "agent_resumed"},
        "agent_id": {"type": "string"},
        "flow_id": {"type": "string"},
    }
}
AGENT_CANCELLED = {
    "properties": {
        "event": {"const": "agent_cancelled"},
        "agent_id": {"type": "string"},
        "flow_id": {"type": "string"},
        "reason": {"type": "string"},
    }
}

AGENT_PROCESSING = {
    "properties": {
        "event": {"const": "agent_processing"},
        "agent_id": {"type": "string"},
        "flow_id": {"type": "string"},
    }
}

DIALOGUE_STACK_UPDATED = {
    "properties": {"event": {"const": "stack"}, "update": {"type": "string"}}
}
ROUTING_SESSION_ENDED = {"properties": {"event": {"const": "routing_session_ended"}}}

USER_BARGE_IN = {"properties": {"event": {"const": "user_barge_in"}}}
USER_SILENCE_TIMEOUT = {
    "properties": {
        "event": {"const": "user_silence_timeout"},
        "timeout": {"type": "number"},
        "timeout_source": {"type": "string"},
    }
}

USER_INPUT_SUPPRESSED = {
    "properties": {
        "event": {"const": "user_input_suppressed"},
        "text": {"type": "string"},
        "modality": {"type": "string"},
        "reason": {"type": "string"},
    },
    "required": ["text", "modality", "reason"],
}

ERROR_HANDLED = {"properties": {"event": {"const": "error"}}}

# `tts_finished` and `bot_turn_ended` are removed event types. They are still
# accepted so that trackers exported before their removal validate; loading
# drops them (see ``REMOVED_EVENT_TYPE_NAMES``).
TTS_FINISHED = {"properties": {"event": {"const": "tts_finished"}}}
BOT_TURN_ENDED = {"properties": {"event": {"const": "bot_turn_ended"}}}

SESSION_PAUSED = {
    "properties": {
        "event": {"const": "session_paused"},
        "reason": {"type": "string"},
        "timestamp": {
            "type": "number",
            "description": "Epoch timestamp when the session was paused. "
            "If not provided, the current time will be used.",
        },
    },
    "required": ["event", "reason"],
}

EVENT_SCHEMA = {
    "type": "object",
    "properties": {
        "event": {"type": "string"},
        "timestamp": {"type": ["number", "null"]},
        "metadata": {"type": ["object", "null"]},
    },
    "required": ["event"],
    "oneOf": [
        USER_UTTERED,
        ACTION_EXECUTED,
        SLOT_SET,
        MEMORY_SET,
        MEMORY_CLEARED,
        ENTITIES_ADDED,
        USER_UTTERED_FEATURIZATION,
        REMINDER_CANCELLED,
        REMINDER_SCHEDULED,
        ACTION_EXECUTION_REJECTED,
        FORM_VALIDATION,
        LOOP_INTERRUPTED,
        FORM,
        ACTIVE_LOOP,
        ALL_SLOTS_RESET,
        CONVERSATION_RESUMED,
        CONVERSATION_PAUSED,
        CONVERSATION_INACTIVE,
        FOLLOWUP_ACTION,
        STORY_EXPORTED,
        RESTARTED,
        ACTION_REVERTED,
        USER_UTTERANCE_REVERTED,
        BOT_UTTERED,
        SESSION_STARTED,
        AGENT_UTTERED,
        FLOW_STARTED,
        FLOW_INTERRUPTED,
        FLOW_RESUMED,
        FLOW_COMPLETED,
        FLOW_CANCELLED,
        SKILL_ACTIVATED,
        SKILL_COMPLETED,
        SKILL_CANCELLED,
        SKILL_INTERRUPTED,
        SKILL_RESUMED,
        ORDERED_BLOCK_ENTERED,
        ORDERED_BLOCK_COMPLETED,
        ORDERED_BLOCK_CANCELLED,
        ORDERED_BLOCK_INTERRUPTED,
        ORDERED_BLOCK_RESUMED,
        AGENT_STARTED,
        MCP_TOOL_EXECUTED,
        TOOL_EXECUTED,
        UNSUPPORTED_REQUEST_CLASSIFIED,
        INTERNAL_ERROR_HANDLED,
        AGENT_COMPLETED,
        AGENT_INTERRUPTED,
        AGENT_RESUMED,
        AGENT_CANCELLED,
        AGENT_PROCESSING,
        DIALOGUE_STACK_UPDATED,
        ROUTING_SESSION_ENDED,
        USER_BARGE_IN,
        USER_SILENCE_TIMEOUT,
        USER_INPUT_SUPPRESSED,
        SESSION_ENDED,
        ERROR_HANDLED,
        TTS_FINISHED,
        BOT_TURN_ENDED,
        SESSION_PAUSED,
    ],
}

EVENTS_SCHEMA = {"type": "array", "items": EVENT_SCHEMA}
