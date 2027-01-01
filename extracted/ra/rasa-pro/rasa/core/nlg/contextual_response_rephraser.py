from typing import Any, Dict, Optional, Text

import structlog
from jinja2 import Template

from rasa import telemetry
from rasa.core.actions.constants import STREAMED_RESPONSE_TEXT_DELIVERED_KEY
from rasa.core.channels import OutputChannel
from rasa.core.channels.channel import caller_requested_streaming
from rasa.core.constants import (
    LLM_TIME_TO_FIRST_TOKEN_MS_KEY,
    LLM_TOTAL_TIME_MS_KEY,
)
from rasa.core.nlg.response import TemplatedNaturalLanguageGenerator
from rasa.core.nlg.summarize import (
    _count_multiple_utterances_as_single_turn,
    summarize_conversation,
)
from rasa.shared.constants import (
    DEPLOYMENT_CONFIG_KEY,
    LLM_CONFIG_KEY,
    MAX_COMPLETION_TOKENS_CONFIG_KEY,
    MODEL_CONFIG_KEY,
    MODEL_GROUP_ID_CONFIG_KEY,
    MODEL_NAME_CONFIG_KEY,
    MODELS_CONFIG_KEY,
    OPENAI_PROVIDER,
    PROMPT_CONFIG_KEY,
    PROMPT_TEMPLATE_CONFIG_KEY,
    PROVIDER_CONFIG_KEY,
    ROUTER_CONFIG_KEY,
    TEMPERATURE_CONFIG_KEY,
    TIMEOUT_CONFIG_KEY,
)
from rasa.shared.core.domain import KEY_RESPONSES_TEXT, Domain
from rasa.shared.core.events import BotUttered, UserUttered
from rasa.shared.core.flows.constants import KEY_TRANSLATION
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.exceptions import ProviderClientAPIException
from rasa.shared.nlu.constants import PROMPTS, REPHRASE_PROMPT_NAME
from rasa.shared.providers.llm.llm_response import LLMResponse
from rasa.shared.utils.constants import (
    LANGFUSE_METADATA_AGENT_ID,
    LANGFUSE_METADATA_COMPONENT_NAME,
    LANGFUSE_METADATA_CUSTOM_METADATA,
    LANGFUSE_METADATA_MODEL_ID,
    LANGFUSE_METADATA_SESSION_ID,
    LANGFUSE_METADATA_TAGS,
    LOG_COMPONENT_SOURCE_METHOD_INIT,
)
from rasa.shared.utils.health_check.health_check import HealthCheckPhase
from rasa.shared.utils.health_check.llm_health_check_mixin import LLMHealthCheckMixin
from rasa.shared.utils.langfuse import get_langfuse_session_id
from rasa.shared.utils.llm import (
    DEFAULT_OPENAI_GENERATE_MODEL_NAME,
    DEFAULT_OPENAI_MAX_GENERATED_TOKENS,
    DEFAULT_OPENAI_TEMPERATURE,
    REASONING_EFFORT_CONFIG_KEY,
    REASONING_EFFORT_NONE,
    USER,
    LLMInput,
    StreamingConfig,
    acompletion_with_streaming,
    check_prompt_config_keys_and_warn_if_deprecated,
    combine_custom_and_default_config,
    get_prompt_template,
    llm_factory,
    resolve_model_client_config,
    tracker_as_readable_transcript,
)
from rasa.shared.utils.text import contains_ssml_tags
from rasa.utils.endpoints import EndpointConfig
from rasa.utils.log_utils import log_llm

structlogger = structlog.get_logger()

RESPONSE_REPHRASING_KEY = "rephrase"

RESPONSE_REPHRASING_TEMPLATE_KEY = "rephrase_prompt"

RESPONSE_SUMMARISE_CONVERSATION_KEY = "summarize_conversation"

DEFAULT_REPHRASE_ALL = False
DEFAULT_SUMMARIZE_HISTORY = True
DEFAULT_MAX_HISTORICAL_TURNS = 5
DEFAULT_COUNT_MULTIPLE_UTTERANCES_AS_SINGLE_TURN = True

DEFAULT_LLM_CONFIG = {
    PROVIDER_CONFIG_KEY: OPENAI_PROVIDER,
    MODEL_CONFIG_KEY: DEFAULT_OPENAI_GENERATE_MODEL_NAME,
    REASONING_EFFORT_CONFIG_KEY: REASONING_EFFORT_NONE,
    TEMPERATURE_CONFIG_KEY: DEFAULT_OPENAI_TEMPERATURE,
    MAX_COMPLETION_TOKENS_CONFIG_KEY: DEFAULT_OPENAI_MAX_GENERATED_TOKENS,
    TIMEOUT_CONFIG_KEY: 5,
}

DEFAULT_RESPONSE_VARIATION_PROMPT_TEMPLATE = """The following is a conversation with
an AI assistant. The assistant is helpful, creative, clever, and very friendly.
Rephrase the suggested AI response staying close to the original message and retaining
its meaning. Use simple {{language}}.

Context / previous conversation with the user:
{{history}}

Last user message:
{{current_input}}

Suggested AI Response: {{suggested_response}}

Rephrased AI Response:"""


class ContextualResponseRephraser(
    LLMHealthCheckMixin, TemplatedNaturalLanguageGenerator
):
    """Generates responses based on modified templates.

    The templates are filled with the entities and slots that are available in the
    tracker. The resulting response is then passed through the LLM to generate a
    variation of the response.

    The variation is only generated if the response is a text response and the
    response explicitly set `rephrase` to `True`. This is to avoid
    generating responses for templates that are to volatile to be
    modified by the LLM.

    Args:
        endpoint_config: The endpoint configuration for the LLM.
        domain: The domain of the assistant.

    Attributes:
        nlg_endpoint: The endpoint configuration for the LLM.
    """

    def __init__(self, endpoint_config: EndpointConfig, domain: Domain) -> None:
        super().__init__(domain.responses)

        self.nlg_endpoint = endpoint_config

        # Warn if the prompt config key is used to set the prompt template
        check_prompt_config_keys_and_warn_if_deprecated(
            self.nlg_endpoint.kwargs, "contextual_response_rephraser"
        )

        self.prompt_template = get_prompt_template(
            self.nlg_endpoint.kwargs.get(PROMPT_TEMPLATE_CONFIG_KEY)
            or self.nlg_endpoint.kwargs.get(PROMPT_CONFIG_KEY),
            DEFAULT_RESPONSE_VARIATION_PROMPT_TEMPLATE,
            log_source_component=ContextualResponseRephraser.__name__,
            log_source_method=LOG_COMPONENT_SOURCE_METHOD_INIT,
        )
        self.rephrase_all = self.nlg_endpoint.kwargs.get(
            "rephrase_all", DEFAULT_REPHRASE_ALL
        )
        self.trace_prompt_tokens = self.nlg_endpoint.kwargs.get(
            "trace_prompt_tokens", False
        )
        self.summarize_history = self.nlg_endpoint.kwargs.get(
            "summarize_history", DEFAULT_SUMMARIZE_HISTORY
        )
        self.max_historical_turns = self.nlg_endpoint.kwargs.get(
            "max_historical_turns", DEFAULT_MAX_HISTORICAL_TURNS
        )

        self.count_multiple_utterances_as_single_turn = self.nlg_endpoint.kwargs.get(
            "count_multiple_utterances_as_single_turn",
            DEFAULT_COUNT_MULTIPLE_UTTERANCES_AS_SINGLE_TURN,
        )

        self.llm_config = resolve_model_client_config(
            self.nlg_endpoint.kwargs.get(LLM_CONFIG_KEY),
            ContextualResponseRephraser.__name__,
        )

        self.perform_llm_health_check(
            self.llm_config,
            DEFAULT_LLM_CONFIG,
            "contextual_response_rephraser.init",
            ContextualResponseRephraser.__name__,
            phase=HealthCheckPhase.INFERENCE,
        )

    @classmethod
    def _add_prompt_and_llm_metadata_to_response(
        cls,
        response: Dict[str, Any],
        prompt_name: str,
        user_prompt: str,
        llm_response: Optional["LLMResponse"] = None,
    ) -> Dict[str, Any]:
        """Stores the prompt and LLMResponse metadata to response.

        Args:
            response: The response to add the prompt and LLMResponse metadata to.
            prompt_name: A name identifying prompt usage.
            user_prompt: The user prompt that was sent to the LLM.
            llm_response: The response object from the LLM (None if no response).
        """
        from rasa.dialogue_understanding.utils import (
            build_prompt_record,
            record_commands_and_prompts,
        )

        if not record_commands_and_prompts:
            return response

        prompt_data = build_prompt_record(
            cls.__name__,
            prompt_name,
            user_prompt,
            llm_response.to_dict() if llm_response else None,
        )

        prompts = response.get(PROMPTS, [])
        prompts.append(prompt_data)
        response[PROMPTS] = prompts
        return response

    @staticmethod
    def get_language_label(tracker: DialogueStateTracker) -> str:
        """Fetches the label of the language to be used for the rephraser.

        Args:
            tracker: The tracker to get the language from.

        Returns:
            The label of the current language, or "English" if no language is set.
        """
        return (
            tracker.current_language.label
            if tracker.current_language
            else tracker.default_language.label
        )

    def _last_message_if_human(self, tracker: DialogueStateTracker) -> Optional[str]:
        """Returns the latest message from the tracker.

        If the latest message is from the AI, it returns None.

        Args:
            tracker: The tracker to get the latest message from.

        Returns:
            The latest message from the tracker if it is from the user, else None.
        """
        for event in reversed(tracker.events):
            if isinstance(event, UserUttered):
                return event.text
            if isinstance(event, BotUttered):
                return None
        return None

    def get_llm_tracing_metadata(self, tracker: DialogueStateTracker) -> Dict[str, Any]:
        return {
            LANGFUSE_METADATA_SESSION_ID: get_langfuse_session_id(tracker),
            LANGFUSE_METADATA_TAGS: [self.__class__.__name__],
            LANGFUSE_METADATA_CUSTOM_METADATA: {
                LANGFUSE_METADATA_AGENT_ID: tracker.assistant_id,
                LANGFUSE_METADATA_MODEL_ID: tracker.model_id,
                LANGFUSE_METADATA_COMPONENT_NAME: self.__class__.__name__,
            },
        }

    async def _generate_llm_response(
        self,
        llm_input: LLMInput,
        output_channel: OutputChannel,
        recipient_id: str,
        streaming_config: Optional[StreamingConfig] = None,
    ) -> Optional[LLMResponse]:
        """Generate LLM response with streaming support.

        Args:
            llm_input: LLMInput object with prompt and metadata.
            output_channel: Output channel to send streaming chunks to.
            recipient_id: Recipient ID for the output channel.
            streaming_config: Optional StreamingConfig.

        Returns:
            The LLM response.
        """
        llm = llm_factory(self.llm_config, DEFAULT_LLM_CONFIG)
        llm_response = await acompletion_with_streaming(
            llm_client=llm,
            messages=llm_input.prompt,
            metadata=llm_input.metadata,
            output_channel=output_channel,
            recipient_id=recipient_id,
            streaming_config=streaming_config,
        )
        return llm_response

    def llm_property(self, prop: str) -> Optional[str]:
        """Returns a property of the LLM provider."""
        return combine_custom_and_default_config(
            self.llm_config, DEFAULT_LLM_CONFIG
        ).get(prop)

    def _llm_identity_for_logging(
        self, llm_response: Optional[LLMResponse] = None
    ) -> Dict[str, Optional[str]]:
        """Returns provider and model identifiers for operator-facing logs.

        Names the same client `llm_factory` instantiates: the top-level config,
        or a model group's first entry. A group with a router may serve the call
        from any entry, so there only the group id and the model reported by
        the response are known.

        Args:
            llm_response: The response to take the served model name from.

        Returns:
            The `llm_type`, `llm_model` and `llm_model_group_id` log fields.
        """
        config = combine_custom_and_default_config(self.llm_config, DEFAULT_LLM_CONFIG)
        models = config.get(MODELS_CONFIG_KEY) or []
        if ROUTER_CONFIG_KEY in config:
            model_config: Dict[str, Any] = {}
        else:
            model_config = models[0] if models else config

        return {
            "llm_type": model_config.get(PROVIDER_CONFIG_KEY),
            "llm_model": (llm_response.model if llm_response else None)
            or model_config.get(MODEL_CONFIG_KEY)
            or model_config.get(MODEL_NAME_CONFIG_KEY)
            # Azure names its model via `deployment` rather than `model`.
            or model_config.get(DEPLOYMENT_CONFIG_KEY),
            "llm_model_group_id": config.get(MODEL_GROUP_ID_CONFIG_KEY),
        }

    def custom_prompt_template(self, prompt_template: str) -> Optional[str]:
        """Returns the custom prompt template if it is not the default one."""
        if prompt_template != DEFAULT_RESPONSE_VARIATION_PROMPT_TEMPLATE:
            return prompt_template
        else:
            return None

    def _template_for_response_rephrasing(self, response: Dict[str, Any]) -> str:
        """Returns the template for the response rephrasing.

        Args:
            response: The response to rephrase.

        Returns:
            The template for the response rephrasing.
        """
        return response.get("metadata", {}).get(
            RESPONSE_REPHRASING_TEMPLATE_KEY, self.prompt_template
        )

    async def _create_history(self, tracker: DialogueStateTracker) -> str:
        """Creates the history for the prompt.

        Args:
            tracker: The tracker to use for the history.


        Returns:
        The history for the prompt.
        """
        # Count multiple utterances by bot/user as single turn in conversation history
        turns_wrapper = (
            _count_multiple_utterances_as_single_turn
            if self.count_multiple_utterances_as_single_turn
            else None
        )
        llm = llm_factory(self.llm_config, DEFAULT_LLM_CONFIG)
        return await summarize_conversation(
            tracker, llm, max_turns=5, turns_wrapper=turns_wrapper
        )

    async def rephrase(
        self,
        response: Dict[str, Any],
        tracker: DialogueStateTracker,
        output_channel: OutputChannel,
    ) -> Dict[str, Any]:
        """Predicts a variation of the response.

        Args:
            response: The response to rephrase.
            tracker: The tracker to use for the prediction.
            output_channel: The output channel used for the interaction.

        Returns:
            The response with the rephrased text, or the original response if
            the LLM call fails or returns no text.
        """
        translation_response = response.get(KEY_TRANSLATION) or {}
        lang_code = getattr(tracker.current_language, "code", None)
        response_text = translation_response.get(
            lang_code, response.get(KEY_RESPONSES_TEXT)
        )
        if not response_text:
            return response

        prompt_template_text = self._template_for_response_rephrasing(response)

        # Last user message (=current input) should always be in prompt if available
        last_message_by_user = getattr(tracker.latest_message, "text", "")
        current_input = (
            f"{USER}: {last_message_by_user}" if last_message_by_user else ""
        )

        # Only summarise conversation history if flagged
        if self.summarize_history:
            history = await self._create_history(tracker)
        else:
            # Count multiple utterances by bot/user as single turn
            turns_wrapper = (
                _count_multiple_utterances_as_single_turn
                if self.count_multiple_utterances_as_single_turn
                else None
            )
            max_turns = max(self.max_historical_turns, 1)
            history = tracker_as_readable_transcript(
                tracker, max_turns=max_turns, turns_wrapper=turns_wrapper
            )

        prompt = Template(prompt_template_text).render(
            history=history,
            suggested_response=response_text,
            current_input=current_input,
            slots=tracker.current_slot_values(),
            language=self.get_language_label(tracker),
        )
        log_llm(
            logger=structlogger,
            log_module="ContextualResponseRephraser",
            log_event="nlg.rephrase.prompt_rendered",
            prompt=prompt,
        )
        telemetry.track_response_rephrase(
            rephrase_all=self.rephrase_all,
            custom_prompt_template=self.custom_prompt_template(prompt_template_text),
            llm_type=self.llm_property(PROVIDER_CONFIG_KEY),
            llm_model=self.llm_property(MODEL_CONFIG_KEY)
            or self.llm_property(MODEL_NAME_CONFIG_KEY),
            llm_model_group_id=self.llm_property(MODEL_GROUP_ID_CONFIG_KEY),
        )
        try:
            llm_response = await self._generate_llm_response(
                LLMInput(
                    prompt=prompt, metadata=self.get_llm_tracing_metadata(tracker)
                ),
                output_channel=output_channel,
                recipient_id=tracker.sender_id,
                streaming_config=StreamingConfig(
                    response_text_contains_ssml=contains_ssml_tags(response_text)
                ),
            )
        except ProviderClientAPIException as exc:
            # Letting this propagate fails the utter action and triggers
            # pattern_internal_error, whose own rephrased response fails the
            # same way — an unbounded loop of LLM calls.
            structlogger.warning(
                "nlg.rephrase.llm_error",
                event_info=(
                    "The LLM call to rephrase the response failed. Falling back "
                    "to the original template."
                ),
                # Not `str(exc)`: the provider's error body can echo the prompt.
                error_type=type(exc.original_exception).__name__,
                **self._llm_identity_for_logging(),
            )
            return response
        llm_response = LLMResponse.ensure_llm_response(llm_response)

        response[LLM_TIME_TO_FIRST_TOKEN_MS_KEY] = (
            llm_response.llm_time_to_first_token_ms
        )
        response[LLM_TOTAL_TIME_MS_KEY] = llm_response.latency_ms

        response = self._add_prompt_and_llm_metadata_to_response(
            response=response,
            prompt_name=REPHRASE_PROMPT_NAME,
            user_prompt=prompt,
            llm_response=llm_response,
        )

        if not llm_response.response_text():
            structlogger.warning(
                "nlg.rephrase.empty_llm_response",
                event_info=(
                    "The streamed LLM response contained no text. Falling back "
                    "to the original template. This can happen if the provider "
                    "legitimately returned an empty response, or if a "
                    "streaming/decoder error dropped the text but not the "
                    "stream's closing chunk."
                ),
                **self._llm_identity_for_logging(llm_response),
            )
            # If the LLM fails to generate a response, return the original response.
            return response

        updated_text = llm_response.choices[0]

        if caller_requested_streaming(output_channel):
            response[STREAMED_RESPONSE_TEXT_DELIVERED_KEY] = True

        if lang_code in translation_response:
            response[KEY_TRANSLATION][lang_code] = updated_text
        else:
            response[KEY_RESPONSES_TEXT] = updated_text

        structlogger.debug(
            "nlg.rewrite.complete",
            response_text=response_text,
            updated_text=updated_text,
        )
        return response

    def does_response_allow_rephrasing(self, template: Dict[Text, Any]) -> bool:
        """Checks if the template allows variation.

        Args:
            template: The template to check.

        Returns:
            `True` if the template allows variation, else `False`.
        """
        return template.get("metadata", {}).get(
            RESPONSE_REPHRASING_KEY, self.rephrase_all
        )

    async def generate(
        self,
        utter_action: Text,
        tracker: DialogueStateTracker,
        output_channel: OutputChannel,
        **kwargs: Any,
    ) -> Optional[Dict[Text, Any]]:
        """Generate a response for the requested utter action.

        Args:
            utter_action: The name of the utter action to generate a response for.
            tracker: The tracker to use for the generation.
            output_channel: The output channel to use for the generation.
            **kwargs: Additional arguments to pass to the generation.

        Returns:
            The generated response.
        """
        templated_response = await super().generate(
            utter_action=utter_action,
            tracker=tracker,
            output_channel=output_channel,
            **kwargs,
        )

        if templated_response and self.does_response_allow_rephrasing(
            templated_response
        ):
            return await self.rephrase(
                templated_response,
                tracker,
                output_channel,
            )
        else:
            return templated_response
