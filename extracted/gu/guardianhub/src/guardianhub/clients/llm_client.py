# In sutram_services/llm/llm_client.py
import json
from typing import Dict, Any, Optional, Type, TypeVar

from guardianhub import get_logger
from guardianhub.utils.json_utils import parse_structured_response, extract_json_from_text
from guardianhub.clients.llm_worker import LLMWorker
from pydantic import BaseModel
from guardianhub.config.settings import settings

logger = get_logger(__name__)
T = TypeVar('T', bound=BaseModel)
import httpx


class LLMClient:
    """Service for managing LLM interactions."""

    def __init__(self, shared_client: httpx.AsyncClient):
        # 🎯 THE WELL: Worker now drinks from the shared pool
        self.worker = LLMWorker(shared_client=shared_client)
        self.llm = self.worker  # Backward compatibility
        self.eval_llm = self.worker
        self.logger = logger

    async def invoke_unstructured_model(
            self,
            user_input: str,
            system_prompt: str,
            model_key: str,
            model : Optional[str] ="" ,
            temperature: float = 0.7,
            **kwargs
    ) -> str:
        """
        Invokes the LLM to generate a natural language, unstructured text response.

        Args:
            model: The model identifier to use
            user_input: User's input text
            system_prompt: System prompt for the LLM
            model_key: Key to identify the model configuration
            temperature: Sampling temperature (0-2)
            **kwargs: Additional arguments to pass to the LLM worker

        Returns:
            str: The raw text content of the LLM's response.
        """
        try:
            self.logger.info(f"🌐 Calling LLM for unstructured text generation (Model: {model_key})")

            # 1. Build message list with potential additional context from kwargs
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ]

            # 2. Prepare base parameters
            llm_params = {
                "messages": messages,
                "model_key": model_key,
                "temperature": temperature,
                "max_tokens": 4048,
                **{k: v for k, v in kwargs.items() if v is not None}
            }

            # 3. Call the LLM (inside a mission, generations land in the mission's Langfuse trace)
            if not llm_params.get("langfuse_trace_id"):
                from guardianhub.agents.observability import current_trace_id
                mission_trace = current_trace_id()
                if mission_trace:
                    llm_params["langfuse_trace_id"] = mission_trace
            response = await self.worker.chat_completion(**llm_params)

            logger.info('LLM Unstructured Text Generation Successful')

            # 4. Extract and return the raw text content
            return response

        except Exception as e:
            self.logger.error(f"Error in invoke_unstructured_model: {str(e)}", exc_info=True)
            raise RuntimeError(f"Unstructured LLM invocation failed: {str(e)}") from e

    async def invoke_structured_model(
            self,
            user_input: str,
            system_prompt_template: str,
            context: Optional[Dict[str, Any]] = None, # 🎯 NEW: Accept context
            response_model: Optional[Type[T]] = None,
            response_model_name: Optional[str] = None,
            model_key: str = "default",
            langfuse_trace_id: Optional[str] = None,
            parent_span_id: Optional[str] = None,
    ) -> T:
        try:
            # 1. HYDRATION: Inject the Plan and Facts into the Template
            # We use .format(**context) if context exists, otherwise use raw template
            self.logger.info(f"LLM Reqest for Model Key : {model_key}")
            final_system_prompt = system_prompt_template
            if context:
                try:
                    final_system_prompt = system_prompt_template.format(**context)
                    self.logger.debug(f"Successfully hydrated system prompt with {list(context.keys())}")
                except KeyError as e:
                    self.logger.warning(f"Template hydration missed a key: {str(e)}. Sending raw.")
                except Exception as e:
                    self.logger.error(f"Hydration failed: {str(e)}")

            # 2. Build the messages with the rendered prompt
            messages = [
                {"role": "system", "content": final_system_prompt},
                {"role": "user", "content": user_input}
            ]
            if not langfuse_trace_id:  # inside a mission: attach the generation to the mission trace
                from guardianhub.agents.observability import current_trace_id
                langfuse_trace_id = current_trace_id()

            # Call the LLM with the response model for schema validation
            self.logger.debug(f"Sending request to LLM with model: {model_key}")
            response = await self.worker.chat_completion(
                messages=messages,
                model_key=model_key,
                temperature=0.1,  # Lower temperature for more deterministic output
                response_model=response_model,
                response_model_name=response_model_name,
                langfuse_trace_id=langfuse_trace_id,
                otel_trace_id=parent_span_id,
                max_tokens=8192
            )

            # If we get here, the response is already validated by the client
            self.logger.info("Successfully got response from LLM")
            return response

        except Exception as e:
            self.logger.error(f"LLM request failed: {str(e)}", exc_info=True)
            raise RuntimeError(f"LLM request failed: {str(e)}") from e
