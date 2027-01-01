"""GenAI span names, re-exported from the shared registry.

All names live in :mod:`rasa.tracing.shared.semconv`; this module keeps the
``rasa.tracing.genai.semconv`` import path for the engine span helpers.
"""

from rasa.tracing.shared.semconv import CONTENT_ATTRIBUTES as CONTENT_ATTRIBUTES
from rasa.tracing.shared.semconv import ERROR_TYPE as ERROR_TYPE
from rasa.tracing.shared.semconv import ERROR_TYPE_ENGINE as ERROR_TYPE_ENGINE
from rasa.tracing.shared.semconv import ERROR_TYPE_TOOL as ERROR_TYPE_TOOL
from rasa.tracing.shared.semconv import GEN_AI_INPUT_MESSAGES as GEN_AI_INPUT_MESSAGES
from rasa.tracing.shared.semconv import GEN_AI_OPERATION_NAME as GEN_AI_OPERATION_NAME
from rasa.tracing.shared.semconv import GEN_AI_OUTPUT_MESSAGES as GEN_AI_OUTPUT_MESSAGES
from rasa.tracing.shared.semconv import GEN_AI_REQUEST_MODEL as GEN_AI_REQUEST_MODEL
from rasa.tracing.shared.semconv import GEN_AI_RESPONSE_MODEL as GEN_AI_RESPONSE_MODEL
from rasa.tracing.shared.semconv import (
    GEN_AI_TOOL_CALL_ARGUMENTS as GEN_AI_TOOL_CALL_ARGUMENTS,
)
from rasa.tracing.shared.semconv import GEN_AI_TOOL_CALL_ID as GEN_AI_TOOL_CALL_ID
from rasa.tracing.shared.semconv import (
    GEN_AI_TOOL_CALL_RESULT as GEN_AI_TOOL_CALL_RESULT,
)
from rasa.tracing.shared.semconv import (
    GEN_AI_TOOL_DEFINITIONS as GEN_AI_TOOL_DEFINITIONS,
)
from rasa.tracing.shared.semconv import GEN_AI_TOOL_NAME as GEN_AI_TOOL_NAME
from rasa.tracing.shared.semconv import (
    GEN_AI_USAGE_INPUT_TOKENS as GEN_AI_USAGE_INPUT_TOKENS,
)
from rasa.tracing.shared.semconv import (
    GEN_AI_USAGE_OUTPUT_TOKENS as GEN_AI_USAGE_OUTPUT_TOKENS,
)
from rasa.tracing.shared.semconv import GENAI_TRACER_NAME
from rasa.tracing.shared.semconv import LANGFUSE_SESSION_URL as LANGFUSE_SESSION_URL
from rasa.tracing.shared.semconv import LANGFUSE_TRACE_URL as LANGFUSE_TRACE_URL
from rasa.tracing.shared.semconv import (
    LLM_PURPOSE_CONFIRM_REPHRASE as LLM_PURPOSE_CONFIRM_REPHRASE,
)
from rasa.tracing.shared.semconv import (
    LLM_PURPOSE_FACT_DISCOVERY as LLM_PURPOSE_FACT_DISCOVERY,
)
from rasa.tracing.shared.semconv import LLM_PURPOSE_MAIN as LLM_PURPOSE_MAIN
from rasa.tracing.shared.semconv import LLM_PURPOSE_REPHRASE as LLM_PURPOSE_REPHRASE
from rasa.tracing.shared.semconv import OPERATION_CHAT as OPERATION_CHAT
from rasa.tracing.shared.semconv import OPERATION_EXECUTE_TOOL as OPERATION_EXECUTE_TOOL
from rasa.tracing.shared.semconv import RASA_CANCELLED as RASA_CANCELLED
from rasa.tracing.shared.semconv import RASA_CONVERSATION_ID as RASA_CONVERSATION_ID
from rasa.tracing.shared.semconv import RASA_EVENT_IDS as RASA_EVENT_IDS
from rasa.tracing.shared.semconv import (
    RASA_LLM_GATED_TOOL_NAMES as RASA_LLM_GATED_TOOL_NAMES,
)
from rasa.tracing.shared.semconv import RASA_LLM_ITERATION as RASA_LLM_ITERATION
from rasa.tracing.shared.semconv import RASA_LLM_PURPOSE as RASA_LLM_PURPOSE
from rasa.tracing.shared.semconv import (
    RASA_LLM_RESPONSE_DROPPED as RASA_LLM_RESPONSE_DROPPED,
)
from rasa.tracing.shared.semconv import (
    RASA_LLM_RESPONSE_TOOL_CALL_IDS as RASA_LLM_RESPONSE_TOOL_CALL_IDS,
)
from rasa.tracing.shared.semconv import (
    RASA_LLM_RESPONSE_TOOL_NAMES as RASA_LLM_RESPONSE_TOOL_NAMES,
)
from rasa.tracing.shared.semconv import (
    RASA_LLM_TIME_TO_FIRST_TOKEN_MS as RASA_LLM_TIME_TO_FIRST_TOKEN_MS,
)
from rasa.tracing.shared.semconv import RASA_LLM_TOOL_NAMES as RASA_LLM_TOOL_NAMES
from rasa.tracing.shared.semconv import (
    RASA_SKILL_ACTIVE_BLOCK_ID as RASA_SKILL_ACTIVE_BLOCK_ID,
)
from rasa.tracing.shared.semconv import RASA_SKILL_ACTIVE_ID as RASA_SKILL_ACTIVE_ID
from rasa.tracing.shared.semconv import (
    RASA_SKILL_ACTIVE_STEP_ID as RASA_SKILL_ACTIVE_STEP_ID,
)
from rasa.tracing.shared.semconv import (
    RASA_SKILL_BLOCK_STATUSES as RASA_SKILL_BLOCK_STATUSES,
)
from rasa.tracing.shared.semconv import RASA_SKILL_CONDITIONS as RASA_SKILL_CONDITIONS
from rasa.tracing.shared.semconv import RASA_SKILL_ID as RASA_SKILL_ID
from rasa.tracing.shared.semconv import RASA_SKILL_PENDING as RASA_SKILL_PENDING
from rasa.tracing.shared.semconv import RASA_SKILL_UNAVAILABLE as RASA_SKILL_UNAVAILABLE
from rasa.tracing.shared.semconv import RASA_TOOL_GATES as RASA_TOOL_GATES
from rasa.tracing.shared.semconv import (
    RASA_TOOL_LLM_INVOKABLE as RASA_TOOL_LLM_INVOKABLE,
)
from rasa.tracing.shared.semconv import RASA_TOOL_SOURCE as RASA_TOOL_SOURCE
from rasa.tracing.shared.semconv import RASA_TURN_ERROR as RASA_TURN_ERROR
from rasa.tracing.shared.semconv import RASA_TURN_ID as RASA_TURN_ID
from rasa.tracing.shared.semconv import RASA_TURN_INPUT as RASA_TURN_INPUT
from rasa.tracing.shared.semconv import (
    RASA_TURN_INTERRUPTED_BY_EVENT_IDS as RASA_TURN_INTERRUPTED_BY_EVENT_IDS,
)
from rasa.tracing.shared.semconv import (
    RASA_TURN_LATENCY_PREFIX as RASA_TURN_LATENCY_PREFIX,
)
from rasa.tracing.shared.semconv import RASA_TURN_OUTCOME as RASA_TURN_OUTCOME
from rasa.tracing.shared.semconv import RASA_TURN_OUTPUT as RASA_TURN_OUTPUT
from rasa.tracing.shared.semconv import (
    SPAN_NAME_ADVANCE_STEPS as SPAN_NAME_ADVANCE_STEPS,
)
from rasa.tracing.shared.semconv import SPAN_NAME_TURN as SPAN_NAME_TURN
from rasa.tracing.shared.semconv import TOOL_SOURCE_MODEL as TOOL_SOURCE_MODEL
from rasa.tracing.shared.semconv import TOOL_SOURCE_STEP as TOOL_SOURCE_STEP

TRACER_NAME = GENAI_TRACER_NAME
