"""Versions and attribute names shared by every agent adaptor.

Adaptors import the version constants into their manifests (``semconv_version`` and
``mc_attributes_version``) so one pycarlo upgrade moves every adaptor together.
"""

# The pinned gen_ai semantic conventions version. A few keys the helpers write first appear
# in later versions, noted where they are defined below. The helpers follow the Agent Trace
# Output Rules, not every 1.37.0 requirement: they don't set or check gen_ai.provider.name,
# finish_reason or error.type. Adaptors may pass gen_ai.provider.name and error.type through.
SEMCONV_VERSION = "1.37.0"

# Version of the Agent Trace Output Rules the helpers enforce.
OUTPUT_RULES_VERSION = "8"

# Instrumentation scope for adaptor output. The MC Agent runtime sets it, not the adaptor.
INSTRUMENTATION_SCOPE_NAME = "montecarlo.agent_adaptor"

# Span kind INTERNAL and status codes, as OTLP-JSON encodes them.
SPAN_KIND_INTERNAL = 1
STATUS_CODE_OK = 1
STATUS_CODE_ERROR = 2

# Attributes the helpers set.
CONVERSATION_ID = "gen_ai.conversation.id"
OPERATION_NAME = "gen_ai.operation.name"
REQUEST_MODEL = "gen_ai.request.model"
INPUT_MESSAGES = "gen_ai.input.messages"
OUTPUT_MESSAGES = "gen_ai.output.messages"
SYSTEM_INSTRUCTIONS = "gen_ai.system_instructions"
INPUT_TOKENS = "gen_ai.usage.input_tokens"
OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
# Prompt-cache reads and writes, from semconv 1.40.0. Both are included in input_tokens. A
# platform whose source reports input without cache reads leaves out only the reads (see
# llm_call()).
CACHE_READ_INPUT_TOKENS = "gen_ai.usage.cache_read.input_tokens"
CACHE_CREATION_INPUT_TOKENS = "gen_ai.usage.cache_creation.input_tokens"
TOOL_NAME = "gen_ai.tool.name"
TOOL_TYPE = "gen_ai.tool.type"
# AO's tool-event reader reads tool payloads from these keys, not from message parts.
# The id is in semconv 1.37.0; arguments and result first appear in 1.38.0.
TOOL_CALL_ID = "gen_ai.tool.call.id"
TOOL_CALL_ARGUMENTS = "gen_ai.tool.call.arguments"
TOOL_CALL_RESULT = "gen_ai.tool.call.result"
DATA_SOURCE_ID = "gen_ai.data_source.id"
USER_ID = "user.id"
COLLECTED_TS = "montecarlo.collected_ts"
SOURCE_AGENT_ID = "montecarlo.source_agent_id"
DURATION_BASIS = "montecarlo.duration_basis"
# Semconv 1.37.0 has no gen_ai.agent.version (it arrives in 1.40.0), so the Agent Trace
# Output Rules say to use montecarlo.agent_version until the pinned version moves.
AGENT_VERSION = "montecarlo.agent_version"
# The named alias the source deployed the version under (for example a Cortex agent's
# "production" alias), and the role the user ran the turn as. Plain strings.
AGENT_VERSION_ALIAS = "montecarlo.agent_version_alias"
USER_ROLE = "montecarlo.user_role"
# The source's own name for the kind of span (for example Cortex's "agent_turn", "planning" or
# "tool_call"). AO reads it as the span's request type. Without it, AO maps a Cortex span's
# request type from the span name, which needs raw snow.* keys an adaptor can't write.
REQUEST_TYPE = "llm.request.type"
# The source's workflow for the turn (Cortex's export writes "agent"). AO's conversation monitors
# filter on it and span search facets on it.
WORKFLOW = "montecarlo.workflow"
# The turn's user input and final reply as the source recorded them. AO's turn rollup takes the
# turn's text from these ahead of LLM-span content, for a platform whose last LLM step is not
# the reply.
TURN_USER_INPUT = "montecarlo.turn.user_input"
TURN_REPLY = "montecarlo.turn.reply"
# Cost inputs. AO's cost reads price a span from these when they are set: input tokens not read
# from or written to the cache, the cache reads and writes, and the warehouse query the span
# ran (joined to the account's query cost).
COST_PREFIX = "montecarlo.cost."
COST_NEW_INPUT_TOKENS = COST_PREFIX + "new_input_tokens"
COST_CACHE_READ_INPUT_TOKENS = COST_PREFIX + "cache_read_input_tokens"
COST_CACHE_WRITE_INPUT_TOKENS = COST_PREFIX + "cache_write_input_tokens"
COST_QUERY_ID = COST_PREFIX + "query_id"

# The evaluation keys first appear in semconv 1.38.0 (evaluator.type is MC's own).
EVALUATION_NAME = "gen_ai.evaluation.name"
EVALUATION_EVALUATOR_TYPE = "gen_ai.evaluation.evaluator.type"
EVALUATION_SCORE_LABEL = "gen_ai.evaluation.score.label"
EVALUATION_EXPLANATION = "gen_ai.evaluation.explanation"
FEEDBACK_TRACE_ID = "montecarlo.feedback.trace_id"
FEEDBACK_CATEGORIES = "montecarlo.feedback.categories"

# gen_ai.operation.name values.
OPERATION_INVOKE_AGENT = "invoke_agent"
OPERATION_EXECUTE_TOOL = "execute_tool"
LLM_OPERATIONS = ("chat", "generate_content", "text_completion")

# gen_ai.tool.type value for retrieval tools (semconv 1.37.0 has no retrieval operation).
TOOL_TYPE_DATASTORE = "datastore"

DURATION_BASES = ("inherited", "apportioned")

# Builder and feedback timestamps before 2000-01-01T00:00:00Z are rejected: an epoch
# millisecond or second value passed as nanoseconds lands in 1970.
MIN_TIMESTAMP_NANOS = 946_684_800 * 1_000_000_000

USER_FEEDBACK = "user_feedback"
FEEDBACK_LABELS = ("positive", "negative", "none")
MAX_FEEDBACK_CATEGORIES = 20
MAX_FEEDBACK_CATEGORY_BYTES = 128
