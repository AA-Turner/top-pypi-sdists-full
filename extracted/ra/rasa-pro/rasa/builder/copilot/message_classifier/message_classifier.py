"""MessageClassifier - Classifies user requests for routing.

The message classifier uses a lightweight LLM (``config.ORCHESTRATOR_MODEL``)
to classify user requests and decide whether to handle them directly or
delegate to the full copilot.

The interface is runtime-neutral: both Copilot runtimes (v1 orchestrated, v2
pydantic-ai) adapt their own request shapes into :class:`ClassificationRequest`
rather than this class importing either runtime's context models.

Benefits:
- Dedicated logic for more precise categorization
- Simple requests for faster responses and lower cost
- Clean separation between classification and generation
"""

import importlib.resources
import json
import re
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, ClassVar, Dict, List, Optional, Sequence

import openai
import structlog
from jinja2 import Template
from openai.types.chat import ChatCompletion
from openai.types.shared.reasoning_effort import ReasoningEffort

from rasa.builder import config
from rasa.builder.copilot.constants import (
    MESSAGE_CLASSIFIER_ATTACHMENTS_CONTEXT_PROMPT_FILE,
    MESSAGE_CLASSIFIER_PROMPT_FILE,
    MESSAGE_CLASSIFIER_PROMPTS_DIR,
    ROLE_SYSTEM,
    ROLE_USER,
)
from rasa.builder.copilot.message_classifier.models import (
    ClassificationRequest,
    ClassificationTurn,
    MessageClassifierResult,
)
from rasa.builder.copilot.models import (
    EventContent,
    ResponseCategory,
    UsageStatistics,
)
from rasa.builder.provider_key import openai_client_for_current_key
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import observe
from rasa.builder.telemetry.langfuse_integration.message_classifier_langfuse_telemetry import (  # noqa: E501
    MessageClassifierLangfuseTelemetry,
)
from rasa.shared.constants import PACKAGE_NAME
from rasa.utils.secret_masking import secrets_to_references_in_data

structlogger = structlog.get_logger()

# Token pattern for extraction from LLM response
TOKEN_PATTERN = re.compile(r"\[([A-Z_]+)\]")


class MessageClassifier:
    """Classifies user requests and routes them to the appropriate handler.

    Uses a lightweight LLM (``config.ORCHESTRATOR_MODEL``) to categorize
    incoming requests. Technical questions are routed to the full copilot
    agent, while simple requests (greetings, goodbyes) and out-of-scope
    queries are handled directly.

    The focused classification model provides more accurate routing decisions
    than embedding classification logic in the main copilot prompt.
    """

    # LLM parameters for classification. Reasoning models reject max_tokens and
    # count their reasoning in max_completion_tokens, so the budget leaves room
    # for it above the one category token the classifier answers with.
    CLASSIFICATION_MAX_COMPLETION_TOKENS: ClassVar[int] = 1024
    CLASSIFICATION_REASONING_EFFORT: ClassVar[ReasoningEffort] = "low"

    # Categories that the MessageClassifier can classify into
    CLASSIFIER_CATEGORIES: ClassVar[List[ResponseCategory]] = [
        ResponseCategory.GREETING_DETECTION,
        ResponseCategory.GOODBYE_DETECTION,
        ResponseCategory.ROLEPLAY_DETECTION,
        ResponseCategory.OUT_OF_SCOPE_DETECTION,
        ResponseCategory.KNOWLEDGE_BASE_ACCESS_REQUESTED,
        ResponseCategory.UNCLEAR_INPUT_DETECTION,
        ResponseCategory.COPILOT,
        ResponseCategory.RASA_INTRODUCTION_DETECTION,
        ResponseCategory.COPILOT_INTRODUCTION_DETECTION,
    ]

    # Map classifier tokens to ResponseCategory
    TOKEN_TO_CATEGORY: ClassVar[Dict[str, ResponseCategory]] = {
        f"[{category.value.upper()}]": category for category in CLASSIFIER_CATEGORIES
    }

    def __init__(
        self,
        chat_history_size: Optional[int] = None,
        client: Optional[openai.AsyncOpenAI] = None,
        model: Optional[str] = None,
    ) -> None:
        """Initialize the MessageClassifier.

        Args:
            chat_history_size: Maximum number of chat history messages to include.
                If None, uses all of the chat history.
            client: OpenAI client to classify with. If None, each call uses a
                client that holds the provider key as it is at that moment.
            model: Model id for the classification call. If None,
                ``config.ORCHESTRATOR_MODEL`` is read at call time, as before.
        """
        self._injected_client: Optional[openai.AsyncOpenAI] = client
        self._client: Optional[openai.AsyncOpenAI] = None
        self._model: Optional[str] = model
        self._system_prompt_template = self._load_system_prompt_template()
        self._attachments_context_prompt_template = (
            self._load_attachments_context_prompt_template()
        )
        self._chat_history_size = chat_history_size

    @staticmethod
    def _load_system_prompt_template() -> Template:
        """Load the orchestrator prompt template from resources.

        Returns:
            Template object containing the prompt template.
        """
        template_content = importlib.resources.read_text(
            f"{PACKAGE_NAME}.{MESSAGE_CLASSIFIER_PROMPTS_DIR}",
            MESSAGE_CLASSIFIER_PROMPT_FILE,
        )
        return Template(template_content)

    @staticmethod
    def _load_attachments_context_prompt_template() -> Template:
        """Load the last user message context prompt template from resources.

        Returns:
            Template object containing the prompt template.
        """
        template_content = importlib.resources.read_text(
            f"{PACKAGE_NAME}.{MESSAGE_CLASSIFIER_PROMPTS_DIR}",
            MESSAGE_CLASSIFIER_ATTACHMENTS_CONTEXT_PROMPT_FILE,
        )
        return Template(template_content)

    @asynccontextmanager
    async def _get_client(self) -> AsyncGenerator[openai.AsyncOpenAI, None]:
        """Yield the injected client, or one that holds the current provider key."""
        client = self._injected_client
        if client is None:
            client = self._client = openai_client_for_current_key(self._client)

        try:
            yield client
        except Exception as e:
            # Exception text can embed user content; log type only (repo
            # standard: no user/LLM content at WARNING+).
            structlogger.error(
                "classifier.llm_client_error", error_type=type(e).__name__
            )
            raise

    def _resolve_model(self) -> str:
        """Return the injected model or fall back to the configured default."""
        return self._model if self._model is not None else config.ORCHESTRATOR_MODEL

    @MessageClassifierLangfuseTelemetry.trace_classification
    async def classify(self, request: ClassificationRequest) -> MessageClassifierResult:
        """Classify a user message and decide how to handle it.

        Args:
            request: Neutral classification input; the final turn is the user
                message to classify.

        Returns:
            MessageClassifierResult with the decision category and usage stats.
            Fails open to COPILOT on any internal error.
        """
        messages = secrets_to_references_in_data(self._build_messages(request))

        try:
            # If messages list is empty, raise ValueError to trigger fallback to copilot
            if not messages:
                raise ValueError(
                    "MessageClassifier._build_messages returned empty list"
                )

            response = await self._call_llm(messages)

            raw_response = (response.choices[0].message.content or "").strip()
            category = self._parse_category(raw_response)

            classification_usage = UsageStatistics(
                model=self._resolve_model(),
                prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                completion_tokens=(
                    response.usage.completion_tokens if response.usage else 0
                ),
                total_tokens=response.usage.total_tokens if response.usage else 0,
                cached_prompt_tokens=0,
                input_token_price=config.COPILOT_INPUT_TOKEN_PRICE,
                output_token_price=config.COPILOT_OUTPUT_TOKEN_PRICE,
                cached_token_price=config.COPILOT_CACHED_TOKEN_PRICE,
            )

            structlogger.info(
                "classifier.classify.success",
                event_info="Orchestrator classification completed",
                category=category.value,
                raw_response=raw_response,
            )

            return MessageClassifierResult(
                category=category,
                classification_usage=classification_usage,
                raw_response=raw_response,
            )

        except Exception as e:
            # Exception text can embed user content; log type only (repo
            # standard: no user/LLM content at WARNING+).
            structlogger.error(
                "classifier.classify.error",
                event_info="Orchestrator classification failed",
                error_type=type(e).__name__,
            )
            # Default to triggering copilot on error (fail-safe)
            return MessageClassifierResult(
                category=ResponseCategory.COPILOT,
                classification_usage=self._zeroed_usage(),
                raw_response=f"ERROR: {e!s}",
            )

    def _zeroed_usage(self) -> UsageStatistics:
        """Usage stats for a classification that never reached the LLM."""
        return UsageStatistics(
            model=self._resolve_model(),
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            cached_prompt_tokens=0,
            input_token_price=config.COPILOT_INPUT_TOKEN_PRICE,
            output_token_price=config.COPILOT_OUTPUT_TOKEN_PRICE,
            cached_token_price=config.COPILOT_CACHED_TOKEN_PRICE,
        )

    @observe(as_type="span")
    async def _call_llm(self, messages: List[Dict[str, Any]]) -> ChatCompletion:
        """Call the LLM with the given messages.

        Args:
            messages: The messages to call the LLM with.

        Returns:
            The ChatCompletion response from the LLM.
        """
        async with self._get_client() as client:
            return await client.chat.completions.create(
                model=self._resolve_model(),
                messages=messages,
                max_completion_tokens=self.CLASSIFICATION_MAX_COMPLETION_TOKENS,
                reasoning_effort=self.CLASSIFICATION_REASONING_EFFORT,
            )

    def _build_messages(self, request: ClassificationRequest) -> List[Dict[str, Any]]:
        """Build the complete message list for the OpenAI API.

        Args:
            request: The neutral classification input.

        Returns:
            A list of messages in OpenAI format; empty when there is nothing to
            classify (no turns, or a final turn that is not a user turn), which
            the caller converts into the COPILOT fail-open.
        """
        if not request.turns or request.turns[-1].role != ROLE_USER:
            return []

        *history, latest_turn = request.turns
        return [
            self._create_system_message(),
            *self._create_chat_history_messages(history),
            self._create_latest_user_message(latest_turn, request.attachments),
        ]

    def _create_system_message(self) -> Dict[str, Any]:
        """Render the system prompt for the classification LLM."""
        return {"role": ROLE_SYSTEM, "content": self._system_prompt_template.render()}

    def _create_chat_history_messages(
        self, history: Sequence[ClassificationTurn]
    ) -> List[Dict[str, Any]]:
        """Convert history turns to OpenAI format, windowed to the configured size.

        Args:
            history: Ordered turns preceding the message being classified.

        Returns:
            List of messages in OpenAI format.
        """
        if self._chat_history_size is not None and self._chat_history_size > 0:
            history = history[-self._chat_history_size :]
        return [{"role": turn.role, "content": turn.content} for turn in history]

    def _create_latest_user_message(
        self,
        turn: ClassificationTurn,
        attachments: Sequence[EventContent],
    ) -> Dict[str, Any]:
        """Convert the turn being classified to OpenAI format.

        When the turn carries tracker-event attachments, the rendered
        attachments-context prompt is spliced in as a leading text block —
        the same two-block shape v1's ``build_openai_message`` produced.

        Args:
            turn: The user turn to classify.
            attachments: Tracker-event attachments belonging to the turn.

        Returns:
            Message in OpenAI format.
        """
        rendered_prompt = self._render_attachments_context_prompt(list(attachments))
        if rendered_prompt:
            return {
                "role": ROLE_USER,
                "content": [
                    {"type": "text", "text": rendered_prompt},
                    {"type": "text", "text": turn.content},
                ],
            }
        return {"role": ROLE_USER, "content": turn.content}

    def _render_attachments_context_prompt(
        self,
        attachments: List[EventContent],
    ) -> Optional[str]:
        """Render the attachments context prompt.

        Args:
            attachments: The attachments.

        Returns:
            The rendered prompt if there are attachments, otherwise None.
        """
        if not attachments:
            return None
        attachments_json = json.dumps(
            [attachment.model_dump() for attachment in attachments],
            ensure_ascii=False,
            indent=2,
        )
        return self._attachments_context_prompt_template.render(
            attachments=attachments_json,
        )

    def _parse_category(self, raw_response: str) -> ResponseCategory:
        """Parse the LLM response into a ResponseCategory.

        Args:
            raw_response: Raw text response from the classification LLM.

        Returns:
            ResponseCategory enum value.
        """
        # Extract token from response using regex
        if match := TOKEN_PATTERN.search(raw_response):
            token = f"[{match.group(1)}]"
            if token in self.TOKEN_TO_CATEGORY:
                return self.TOKEN_TO_CATEGORY[token]

        # If we can't parse, default to copilot (fail-safe)
        structlogger.warning(
            "classifier.parse.fallback",
            event_info="Could not parse orchestrator response, defaulting to COPILOT",
            raw_response=raw_response,
        )
        return ResponseCategory.COPILOT
