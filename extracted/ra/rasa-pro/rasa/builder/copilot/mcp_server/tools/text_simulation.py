"""Text simulation for evaluations: an LLM plays the user against the agent."""

import asyncio
import json
from contextlib import nullcontext
from typing import Any, Dict, List, Optional

import structlog
from pydantic import BaseModel, StrictBool, StrictStr, ValidationError

from rasa.builder.copilot.mcp_server.constants import (
    LLM_MESSAGE_CONTENT,
    LLM_ROLE,
    LLM_ROLE_ASSISTANT,
    LLM_ROLE_SYSTEM,
    LLM_ROLE_USER,
    SIM_EVAL_LLM_MAX_ATTEMPTS,
    SIM_EVAL_RETRY_BACKOFF_FACTOR,
    SIMULATOR_MAX_TURNS,
)
from rasa.builder.copilot.mcp_server.prompts.prompt_loader import (
    copilot_jinja_env,
    get_simulated_user_system_prompt_template,
)
from rasa.builder.copilot.mcp_server.tools.scenario import Scenario
from rasa.builder.runtime.agent_messages import BotReplyMetrics, send_user_message
from rasa.builder.runtime.client import DeploymentClient
from rasa.shared.providers.llm.llm_client import LLMClient
from rasa.shared.utils.llm import (
    get_model_and_provider,
    supports_json_response_format,
    supports_response_schema,
)
from rasa.tracing.engine_token_usage import (
    EVAL_ROLE_SIMULATOR,
    bind_evaluation_role,
)
from rasa.utils.secret_masking import secrets_to_references_in_data


class SimulatedUserReply(BaseModel):
    """Validated JSON payload returned by the LLM user simulator."""

    message: StrictStr
    done: StrictBool


# Keys for turns and transcript
_TURN = "turn"
_BOT = "bot"
_USER = "user"
_TTFT_MS = "ttft_ms"
_TURN_LATENCY_MS = "turn_latency_ms"

# Turn prompts
_SIMULATOR_OPENING_TURN_PROMPT = (
    "(The conversation is starting. Send your opening message as the user.)"
)
_SIMULATOR_TURN_PROMPT = "Bot: {bot_text}\n\nYour reply (as the user):"

structlogger = structlog.get_logger()


async def run_text_simulation(
    scenario: Scenario,
    llm_client: LLMClient,
    agent: DeploymentClient,
    conversation_id: str,
    prompt_template: str = get_simulated_user_system_prompt_template(),
    max_turns: int = SIMULATOR_MAX_TURNS,
    initial_bot_messages: Optional[List[str]] = None,
    llm_semaphore: Optional[asyncio.Semaphore] = None,
) -> List[Dict[str, Any]]:
    """Drive the text user/bot turn loop and return simulated turns.

    Owns the LLM conversation history: builds the system prompt from
    ``scenario``, appends user and assistant messages each turn, and
    selects the correct turn prompt (opening vs. follow-up). Stops
    when the simulated user sets ``done=True``, sends an empty
    message, the bot returns no response, or ``max_turns`` is reached.

    The caller owns the wider HTTP lifecycle: creating the
    conversation id, opening the runtime client, bootstrapping
    session start, injecting initial slots, and fetching the tracker afterward.

    Args:
        scenario: ``Scenario`` model instance used to build the
            simulator system prompt from its
            ``simulation_context`` attribute.
        llm_client: LLM client driving the simulated user.
        agent: The running agent the messages are sent to.
        conversation_id: Rasa conversation (sender) id.
        prompt_template: LLM system prompt template for the user simulator. It will be
            rendered with the scenario's ``simulation_context``.
        max_turns: Maximum number of user/bot turns before stopping.
        llm_semaphore: Optional ceiling on concurrent simulation-role provider
            calls, shared across every run in the batch. ``None`` leaves the
            calls unbounded.
        initial_bot_messages: Optional welcome (or other) bot texts from a
            prior ``/session_start`` bootstrap. When non-empty, the first
            simulator turn uses the follow-up prompt with those texts so the
            opening user message replies to the welcome. The welcome is
            prepended as a bot-only turn (empty ``user``) so judges and run
            reports include it in the transcript without inventing a user line.

    Returns:
        A list of turn dicts, each with ``turn``, ``user``, ``bot``,
        ``ttft_ms``, and ``turn_latency_ms`` keys.
    """
    llm_history: List[Dict[str, str]] = [
        {
            LLM_ROLE: LLM_ROLE_SYSTEM,
            LLM_MESSAGE_CONTENT: _build_simulated_user_system_prompt(
                scenario, prompt_template
            ),
        }
    ]
    bot_messages = initial_bot_messages or []
    turns: List[Dict[str, Any]] = []
    if initial_bot_messages:
        turns.append(
            {
                _TURN: 0,
                _USER: "",
                _BOT: initial_bot_messages,
            }
        )
    completion_kwargs = _user_simulator_completion_kwargs(
        llm_client, conversation_id=conversation_id
    )

    for turn_num in range(max_turns):
        if bot_messages:
            bot_text = " ".join(bot_messages)
            prompt = _SIMULATOR_TURN_PROMPT.format(
                bot_text=bot_text,
            )
        else:
            prompt = _SIMULATOR_OPENING_TURN_PROMPT
        llm_history.append({LLM_ROLE: LLM_ROLE_USER, LLM_MESSAGE_CONTENT: prompt})

        reply = await _generate_user_message(
            llm_client,
            llm_history,
            completion_kwargs=completion_kwargs,
            conversation_id=conversation_id,
            llm_semaphore=llm_semaphore,
        )

        llm_history.append(
            {LLM_ROLE: LLM_ROLE_ASSISTANT, LLM_MESSAGE_CONTENT: reply.message}
        )

        user_message = reply.message
        if not user_message.strip():
            break

        reply_metrics = await _send_message(agent, conversation_id, user_message)
        bot_messages = reply_metrics.texts
        turns.append(
            {
                _TURN: turn_num + 1,
                _USER: user_message,
                _BOT: bot_messages,
                _TTFT_MS: reply_metrics.ttft_ms,
                _TURN_LATENCY_MS: reply_metrics.turn_latency_ms,
            }
        )

        if reply.done or not bot_messages:
            break

    return turns


async def _send_message(
    agent: DeploymentClient,
    conversation_id: str,
    text: str,
    *,
    metadata: Optional[Dict[str, Any]] = None,
    max_attempts: int = SIM_EVAL_LLM_MAX_ATTEMPTS,
) -> BotReplyMetrics:
    """Send a simulated user message, retrying with the simulation's backoff.

    See :func:`send_user_message` for how the reply is read and what is
    retried. The message is marked ``is_simulation`` unless ``metadata`` is
    given.
    """
    return await send_user_message(
        agent,
        conversation_id,
        text,
        metadata=metadata if metadata is not None else {"is_simulation": True},
        max_attempts=max_attempts,
        retry_backoff_s=SIM_EVAL_RETRY_BACKOFF_FACTOR,
    )


def _build_simulated_user_system_prompt(
    scenario: Scenario, prompt_template: str
) -> str:
    """Build the system prompt for the LLM user simulator."""
    return (
        copilot_jinja_env()
        .from_string(prompt_template)
        .render(
            simulation_context=scenario.simulation_context,
        )
    )


def _user_simulator_completion_kwargs(
    llm_client: LLMClient,
    *,
    conversation_id: str,
) -> Dict[str, Any]:
    """Return per-call LLM kwargs for the user simulator.

    Prefer provider-side schema enforcement when available. Fall back
    to plain JSON-object mode for models that support syntactic JSON
    but not schemas. Capabilities are model-level, not turn-level, so
    callers should compute these kwargs once per simulation and reuse
    them for every turn.
    """
    model, _ = get_model_and_provider(llm_client)
    schema_supported = supports_response_schema(llm_client)
    if schema_supported:
        structlogger.debug(
            "rasa.simulation.user_simulator.structured_output",
            conversation_id=conversation_id,
            mode="pydantic_schema",
            model=model,
        )
        return {"response_format": SimulatedUserReply}

    json_mode_supported = supports_json_response_format(llm_client)
    structlogger.debug(
        "rasa.simulation.user_simulator.structured_output",
        conversation_id=conversation_id,
        mode="json_object" if json_mode_supported else "prompt_only",
        model=model,
    )
    if json_mode_supported:
        return {"response_format": {"type": "json_object"}}
    return {}


def _validate_simulator_reply(
    payload: Any,
) -> Optional[SimulatedUserReply]:
    """Validate a parsed simulator payload without coercing types."""
    if not isinstance(payload, dict):
        return None
    try:
        return SimulatedUserReply.model_validate(payload)
    except ValidationError:
        return None


def _parse_simulator_response(
    raw: str,
) -> Optional[SimulatedUserReply]:
    """Parse the user-simulator's JSON reply, tolerant of trailing junk.

    Tries strict ``json.loads`` first, then falls back to
    ``raw_decode`` which ignores trailing garbage after the first
    valid JSON object. Returns ``None`` when neither strategy
    produces a valid ``SimulatedUserReply``, signaling the caller
    to retry.
    """
    if not raw:
        return None

    try:
        return _validate_simulator_reply(json.loads(raw))
    except json.JSONDecodeError:
        pass

    start = raw.find("{")
    if start >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(raw[start:])
            return _validate_simulator_reply(obj)
        except json.JSONDecodeError:
            pass

    return None


async def _generate_user_message(
    llm_client: LLMClient,
    messages: List[Dict[str, str]],
    completion_kwargs: Optional[Dict[str, Any]] = None,
    *,
    conversation_id: str,
    max_attempts: int = SIM_EVAL_LLM_MAX_ATTEMPTS,
    llm_semaphore: Optional[asyncio.Semaphore] = None,
) -> SimulatedUserReply:
    """Call the LLM to get simulated user message and return a validated reply.

    This function does **not** mutate ``messages``; the caller is
    responsible for appending the reply to the conversation history
    so it retains full control over state.

    Args:
        llm_client: LLM client used to generate the simulated user
            message.
        messages: Full chat-completion message list the caller has
            already assembled (system prompt, prior turns, and the
            latest user-prompt entry).
        completion_kwargs: Extra keyword arguments forwarded to
            ``llm_client.acompletion`` (e.g. ``response_format``).
            Should be computed once via
            ``_user_simulator_completion_kwargs`` and reused for
            every turn.
        conversation_id: Simulation conversation id for structured
            debug logs.
        max_attempts: Number of retries on LLM call failures or
            unparseable responses before giving up.
        llm_semaphore: Optional ceiling on concurrent simulation-role provider
            calls, held only while a request is in flight so retry backoff
            does not occupy a slot. ``None`` leaves the calls unbounded.

    Returns:
        A validated ``SimulatedUserReply`` with ``.message`` and
        ``.done`` fields.

    Raises:
        RuntimeError: after all retry attempts are exhausted.
    """
    messages = secrets_to_references_in_data(messages)
    extra_kwargs = completion_kwargs or {}
    structlogger.debug(
        "rasa.simulation.user_simulator.prompt",
        conversation_id=conversation_id,
        messages=messages,
    )
    last_error: Optional[str] = None
    for attempt in range(1, max_attempts + 1):
        try:
            async with llm_semaphore or nullcontext():
                with bind_evaluation_role(EVAL_ROLE_SIMULATOR):
                    response = await llm_client.acompletion(messages, **extra_kwargs)
            raw = response.choices[0].strip()
            parsed = _parse_simulator_response(raw)
            if parsed is not None:
                return parsed
            last_error = "could not parse simulator reply"
            structlogger.debug(
                "rasa.simulation.user_simulator.parse_failed",
                conversation_id=conversation_id,
                attempt=attempt,
                max_attempts=max_attempts,
                raw=raw,
            )
        except Exception as exc:
            last_error = repr(exc)
            structlogger.warning(
                "rasa.simulation.user_simulator.call_failed",
                conversation_id=conversation_id,
                attempt=attempt,
                max_attempts=max_attempts,
                error=last_error,
            )

        if attempt < max_attempts:
            await asyncio.sleep(SIM_EVAL_RETRY_BACKOFF_FACTOR * attempt)

    structlogger.error(
        "rasa.simulation.user_simulator.exhausted",
        conversation_id=conversation_id,
        max_attempts=max_attempts,
        error=last_error,
    )
    raise RuntimeError(
        f"user simulator failed after {max_attempts} " f"attempts: {last_error}"
    )
