import asyncio
import contextvars
import json
import uuid
import random
import httpx
from functools import wraps
from typing import Dict, Any, Optional, Type, List, Union, TypeVar, Callable, Awaitable
from guardianhub.config.settings import settings
from guardianhub import get_logger
from guardianhub.privacy import PrivacyUnavailable, mask_messages
from opentelemetry.propagate import inject
from pydantic import BaseModel, ValidationError
from guardianhub.clients.sovereign_base_client import SovereignBaseClient
from guardianhub.clients.sovereign_base_client import LiteLLMAuthenticator


logger = get_logger(__name__)

F = TypeVar('F', bound=Callable[..., Awaitable[Any]])

LLM_REQUEST_TIMEOUT_SECONDS = 360.0
# Kept back from the activity's deadline so the call fails cleanly (and can be retried) before Temporal cancels it
_ACTIVITY_DEADLINE_MARGIN_SECONDS = 10.0
# Below this much remaining activity time a retry cannot finish: raise and let Temporal retry the activity
_MIN_RETRY_BUDGET_SECONDS = 30.0


def _activity_time_left() -> Optional[float]:
    """Seconds until the current Temporal activity's start-to-close deadline; None outside an activity."""
    try:
        from temporalio import activity
        info = activity.info()
    except Exception:
        return None
    timeout = info.start_to_close_timeout
    started = info.started_time  # start-to-close runs from the start of this attempt
    if not timeout or not started:
        return None
    from datetime import datetime, timezone
    elapsed = (datetime.now(timezone.utc) - started).total_seconds()
    return timeout.total_seconds() - elapsed


def _falls_back(e: BaseException) -> bool:
    """A server error or a rate limit (429: the model group's quota, e.g. a provider's tokens per day, 10 Dec) is
    worth one try on the fallback model; any other client error is the request's own fault."""
    return isinstance(e, httpx.HTTPStatusError) and (e.response.status_code >= 500 or e.response.status_code == 429)


def _without_null_defaults(model: Any, data: Any) -> Any:
    """The answer without the nulls the model wrote for fields that have a default (models write null for an
    empty list; 19 Dec, research-service: 'gaps Input should be a valid list, input None' failed every attempt).
    Nested models are cleaned the same way; anything else is returned as it is."""
    fields = getattr(model, "model_fields", None)
    if not isinstance(data, dict) or not fields:
        return data
    out = {}
    for key, value in data.items():
        field = fields.get(key)
        if value is None and field is not None and not field.is_required():
            continue
        nested = getattr(field, "annotation", None) if field is not None else None
        if isinstance(value, dict) and isinstance(nested, type) and hasattr(nested, "model_fields"):
            value = _without_null_defaults(nested, value)
        elif isinstance(value, list) and field is not None:
            item = next(iter(getattr(nested, "__args__", ()) or ()), None)
            if isinstance(item, type) and hasattr(item, "model_fields"):
                value = [_without_null_defaults(item, v) for v in value]
        out[key] = value
    return out


class NoAnswer(RuntimeError):
    """The model gave no answer the caller's response model can hold; the message says why. `unavailable`: it could
    not be reached at all (model_unavailable), so the same question may be answered later."""

    def __init__(self, message: str, unavailable: bool = False):
        super().__init__(message)
        self.unavailable = unavailable


def model_unavailable(e: Optional[BaseException]) -> bool:
    """The model could not be reached (no connection, a timeout, a server error or a rate limit), as opposed to an
    answer that did not fit or a request it refused: only the first is worth asking again later. Reads the whole
    cause chain, since clients wrap the error."""
    seen = set()
    while e is not None and id(e) not in seen:
        seen.add(id(e))
        if isinstance(e, NoAnswer):
            return e.unavailable
        if isinstance(e, PrivacyUnavailable):
            return True
        if isinstance(e, httpx.HTTPStatusError):
            return _falls_back(e) or e.response.status_code == 408
        if isinstance(e, (httpx.TransportError, ConnectionError, asyncio.TimeoutError)):
            return True
        e = e.__cause__ or e.__context__
    return False


def _default_answer(model: Any, cause: str, unavailable: bool = False) -> Any:
    """The empty answer a caller gets when the model gave none, or, for a model with required fields (Sutram's
    DispatchManifest, the tactical RiskAnalysisReport), an error naming the real cause. Building that model empty
    raised 'N validation errors … input_value={}', which hid a 429 behind what read as a bad answer (10 Dec)."""
    try:
        if hasattr(model, "model_fields") and "plan" in model.model_fields:
            return model(plan=[])
        return model()
    except ValidationError:
        raise NoAnswer(f"no {model.__name__} from the model: {cause}", unavailable) from None


def _describe_error(e: BaseException) -> str:
    """httpx timeouts stringify to '', which made retry logs read 'after error: .'"""
    text = str(e)
    return f"{type(e).__name__}: {text}" if text else type(e).__name__


def llm_caller(model_key: str) -> Dict[str, Any]:
    """The calling service and tenant for one LLM request (unit-tested): `user` is the service name (LiteLLM's
    end_user label in Prometheus); `tags` go to Langfuse. Every service shares one LiteLLM key, so without this an
    admin cannot tell which service, tenant or task used the tokens."""
    service = str(getattr(settings.service, "name", "") or "unknown-service")
    tenant = ""
    try:
        from opentelemetry import baggage
        tenant = str(baggage.get_baggage("tenant_id") or "")
    except Exception:
        pass
    if not tenant:
        try:
            from guardianhub.agents.workflows.temporal_interceptors import X_TENANT_ID
            tenant = X_TENANT_ID.get() or ""
        except Exception:
            pass
    tags = [f"service:{service}", f"model_group:{model_key}"] + ([f"tenant:{tenant}"] if tenant else [])
    return {"user": service, "tenant": tenant or None, "tags": tags}


def retry_with_backoff(
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 30.0,
        backoff_factor: float = 2.0,
        jitter: bool = True,
        exceptions: tuple = (httpx.HTTPStatusError, httpx.RequestError, json.JSONDecodeError, ValidationError)
) -> Callable[[F], F]:
    """Decorator retrying async functions with exponential backoff."""

    def decorator(func: F) -> F:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            retries = 0
            base_delay = initial_delay

            while True:
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    retries += 1

                    if retries > max_retries:
                        logger.error(f"Max retries ({max_retries}) exceeded for {func.__name__}: {_describe_error(e)}")
                        raise

                    time_left = _activity_time_left()
                    if time_left is not None and time_left < _MIN_RETRY_BUDGET_SECONDS:
                        logger.warning(
                            f"Not retrying {func.__name__} after {_describe_error(e)}: only {time_left:.0f}s left "
                            f"in the activity; leaving the retry to Temporal")
                        raise

                    # Grow the base delay separately: jittering it in place shrank every later wait toward zero
                    base_delay = min(base_delay * backoff_factor, max_delay)
                    delay = random.uniform(base_delay / 2, base_delay) if jitter else base_delay

                    logger.warning(
                        f"Retry {retries}/{max_retries} for {func.__name__} after error: {_describe_error(e)}. "
                        f"Retrying in {delay:.2f}s..."
                    )

                    await asyncio.sleep(delay)

        return wrapper

    return decorator


T = TypeVar('T', bound=BaseModel)


def inline_json_schema(model: Any) -> Dict[str, Any]:
    """The model's JSON schema with every $ref replaced by its definition (aura-llm's schema loader does not
    follow $refs: a list of nested models became a list of anything)."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {}) or {}

    def resolve(node: Any, depth: int = 0) -> Any:
        if depth > 20:
            return {}
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/$defs/"):
                target = defs.get(ref.split("/")[-1], {})
                return resolve({**target, **{k: v for k, v in node.items() if k != "$ref"}}, depth + 1)
            return {k: resolve(v, depth + 1) for k, v in node.items()}
        if isinstance(node, list):
            return [resolve(v, depth + 1) for v in node]
        return node

    return resolve(schema)


# What _make_llm_request learns about a call beyond its body ({"cost": float}); a dict the caller sets per call, so
# the method's signature (mocked by tests here and in other repos) stays as it was
LLM_CALL_META: contextvars.ContextVar = contextvars.ContextVar("guardianhub_llm_call_meta", default=None)


def response_cost(headers: Dict[str, str]) -> Optional[float]:
    """LiteLLM's cost of one call (USD) from its x-litellm-response-cost header; None when absent or unreadable."""
    raw = (headers or {}).get("x-litellm-response-cost")
    try:
        return float(raw) if raw not in (None, "", "None") else None
    except (TypeError, ValueError):
        return None


class LLMWorker(SovereignBaseClient):
    """Unified client for LLM interactions via LiteLLM Proxy with structured output support."""

    DEFAULT_MODEL = "default"
    DEFAULT_TEMPERATURE = 0.7
    DEFAULT_MAX_TOKENS = 2048

    def __init__(self, shared_client: httpx.AsyncClient):
        super().__init__(
            shared_client=shared_client,
            base_url=settings.endpoints.get("LLM_URL"),
            authenticator=LiteLLMAuthenticator(settings.credentials.get("LITELLM_GATEWAY_TOKEN"))
        )


    def _resolve_response_model(
            self,
            response_model: Optional[Type[T]],
            response_model_name: Optional[str]
    ) -> Optional[Type[T]]:
        if response_model is not None:
            return response_model

        if response_model_name is not None:
            try:
                from guardianhub.models.registry.registry import get_model
                resolved_model = get_model(response_model_name)
                if resolved_model is None:
                    logger.warning(f"Could not find model: {response_model_name}")
                return resolved_model
            except ImportError as e:
                logger.warning(f"Failed to import model {response_model_name}: {e}")
        return None

    @retry_with_backoff(max_retries=2, initial_delay=1.0, max_delay=30.0)
    async def _make_llm_request(
            self,
            payload: Dict[str, Any],
            use_fallback_model: bool = False
    ) -> Dict[str, Any]:
        """Make an HTTP request to the LiteLLM Proxy API with OpenAI standard payload.
        LiteLLM's cost of the call (x-litellm-response-cost) goes to the caller's LLM_CALL_META dict, if it set one."""
        request_payload = payload.copy()
        if use_fallback_model:
            request_payload['model'] = 'judge'
            logger.info("🌐 Using fallback 'judge' model due to LLM failure.")

        # From Vault (llm/provider_keys) or GH_CREDENTIALS__LITELLM_MASTER_KEY; never a default in code (the old
        # default was the live key, published with every SDK release)
        key = settings.credentials.get("LITELLM_MASTER_KEY")
        if not key:
            logger.error("❌ LITELLM_MASTER_KEY is not configured; LiteLLM will reject this request")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"

        # Never wait past the activity's own deadline: Temporal would cancel the call mid-read and the time is lost
        request_timeout = LLM_REQUEST_TIMEOUT_SECONDS
        time_left = _activity_time_left()
        if time_left is not None:
            request_timeout = max(5.0, min(request_timeout, time_left - _ACTIVITY_DEADLINE_MARGIN_SECONDS))

        try:
            # 🎯 FIX 1: Send to /v1/chat/completions (LiteLLM OpenAI endpoint) with auth headers
            response_headers: Dict[str, str] = {}
            response_data = await self._request(
                "POST",
                "/v1/chat/completions",
                json=request_payload,
                timeout=request_timeout,
                response_headers=response_headers,
            )
            meta = LLM_CALL_META.get()
            if meta is not None:
                cost = response_cost(response_headers)
                if cost is not None:
                    meta["cost"] = cost
            return response_data

        except RuntimeError as e:
            if "Event loop is closed" in str(e):
                logger.error("🛑 LLM Request aborted: Event loop closed. Ensure BackgroundTasks are awaited.")
                return {"choices": [{"message": {"content": "{}"}}]}
            raise
        except httpx.HTTPStatusError as e:
            if not use_fallback_model and _falls_back(e):
                logger.warning(
                    f"LLM request failed with status {e.response.status_code}. Retrying with fallback model..."
                )
                return await self._make_llm_request(payload, use_fallback_model=True)
            raise

    async def chat_completion(
            self,
            messages: List[Dict[str, str]],
            model_key: str = DEFAULT_MODEL,
            temperature: Optional[float] = None,
            max_tokens: Optional[int] = None,
            response_model_name: Optional[str] = None,
            response_model: Optional[Type[T]] = None,
            **kwargs
    ) -> Union[Dict[str, Any], T, str]:
        """Send a chat completion request to LiteLLM with automatic fallback."""
        resolved_model = self._resolve_response_model(response_model, response_model_name)

        sanitized_messages = [
            {k: v for k, v in msg.items() if v is not None}
            if isinstance(msg, dict) else msg
            for msg in messages
        ]

        # Before anything is sent or traced: identifiers are masked by Presidio. When it cannot, the caller sees what it
        # sees when the model is down, so the work waits or is retried
        try:
            sanitized_messages = await mask_messages(sanitized_messages)
        except PrivacyUnavailable as e:
            logger.error(f"🔒 [LLM_HELD] {model_key}: not called, its text could not be masked")
            if resolved_model is not None:
                return _default_answer(resolved_model, f"the text could not be masked ({e})", True)
            raise

        # Trace linkage goes in LiteLLM's `metadata` (its Langfuse logger reads trace_id / existing_trace_id,
        # session_id, generation_name there); raw *_trace_id keys must not reach the model server.
        langfuse_trace_id = kwargs.pop("langfuse_trace_id", None)
        otel_trace_id = kwargs.pop("otel_trace_id", None)
        trace_metadata: Dict[str, Any] = {}
        if langfuse_trace_id:
            trace_metadata.update({"trace_id": langfuse_trace_id, "existing_trace_id": langfuse_trace_id})
            try:
                from guardianhub.agents.observability import MISSION
                mission = MISSION.get() or {}
                if mission.get("session_id"):
                    trace_metadata["session_id"] = mission["session_id"]
                if mission.get("phase"):
                    trace_metadata["generation_name"] = f"llm.{mission['phase']}"
            except Exception:
                pass
        if otel_trace_id:
            trace_metadata["otel_trace_id"] = otel_trace_id
        # Who is calling: LiteLLM labels its Prometheus usage with `user` (end_user) and Langfuse files the
        # generation under the tags, so an admin can see which service and tenant spends which tokens
        caller = llm_caller(model_key or self.DEFAULT_MODEL)
        trace_metadata["tags"] = caller["tags"]

        # 🎯 FIX 2: Send 'model' as LiteLLM model_name (e.g., "judge", "default", "reasoning-heavy")
        payload = {
            "model": model_key or self.DEFAULT_MODEL,
            "messages": sanitized_messages,
            "user": caller["user"],
            **{k: v for k, v in kwargs.items() if v is not None}
        }
        if trace_metadata:
            payload["metadata"] = {**(payload.get("metadata") or {}), **trace_metadata}

        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if response_model_name:
            payload["response_model_name"] = response_model_name
        elif response_model is not None:
            # aura-llm constrains the answer only to a model it has registered or to a schema it is sent: a class
            # passed without a registered name went out unconstrained and came back unparseable (Sutram's
            # RunCritique, 1 Dec). Its name and inlined schema: aura uses the schema when it does not know the name.
            payload["response_model_name"] = response_model.__name__
            payload["response_schema"] = inline_json_schema(response_model)

        # Inside a mission the call is a generation in the mission's trace, in the tenant's Langfuse project (LiteLLM's
        # own Langfuse logging is the platform's, not the tenant's): model group asked, model that answered, tokens.
        from guardianhub.agents import observability as obs
        generation = obs.start_generation(
            trace_metadata.get("generation_name") or "llm", payload["model"], sanitized_messages,
            model_parameters={"temperature": temperature, "max_tokens": max_tokens},
            metadata={"model_group": payload["model"], "response_model": response_model_name,
                      "caller": caller.get("user")})
        if generation is not None:
            # The mission's trace has this call now. LiteLLM's own record goes to a trace of its own, naming the
            # mission: with these ids it would be a second generation, and a second cost, in the mission's trace.
            linked = payload["metadata"]
            for key, plain in (("trace_id", "mission_trace_id"), ("session_id", "mission_session_id")):
                value = linked.pop(key, None)
                if value:
                    linked[plain] = value
            linked.pop("existing_trace_id", None)
            # Named, not left out: without a trace_id LiteLLM takes the mission's from the traceparent header
            linked["trace_id"] = uuid.uuid4().hex
        llm_meta: Dict[str, Any] = {}
        try:
            meta_token = LLM_CALL_META.set(llm_meta)
            try:
                try:
                    response_data = await self._make_llm_request(payload, use_fallback_model=False)
                except Exception as e:
                    if not _falls_back(e):
                        raise
                    response_data = await self._make_llm_request(payload, use_fallback_model=True)
            finally:
                LLM_CALL_META.reset(meta_token)
            obs.end_generation(generation, response_data, cost=llm_meta.get("cost"))
            generation = None
            # The mission's running usage (cost, tokens, calls) for its budget check; best effort, ~1 s at most
            from guardianhub.agents import mission_usage
            await mission_usage.count_call(obs.MISSION.get() or mission_usage.COUNT_FOR.get(), payload["model"],
                                           response_data, llm_meta.get("cost"))

            logger.debug(f"Received response data: {response_data}")

            if "choices" in response_data:
                content = response_data["choices"][0]["message"].get("content")

                if content and isinstance(content, str):
                    try:
                        content = json.loads(content)
                    except json.JSONDecodeError as e:
                        # plain text is what a caller without a response model asked for, so nothing failed
                        if resolved_model:
                            logger.warning(f"Failed to parse JSON response: {e}")
                        return content

                if resolved_model and content:
                    try:
                        return resolved_model.model_validate(content)
                    except ValidationError as e:
                        cleaned = _without_null_defaults(resolved_model, content)
                        if cleaned != content:
                            try:
                                answer = resolved_model.model_validate(cleaned)
                                logger.info(f"{resolved_model.__name__}: nulls for fields with defaults dropped")
                                return answer
                            except ValidationError:
                                pass
                        logger.error(f"Response validation failed: {e}")
                        return _default_answer(resolved_model, f"the answer did not fit it ({e})")

                return content or response_data

            return response_data

        except NoAnswer:
            raise
        except Exception as e:
            obs.end_generation(generation, error=f"{type(e).__name__}: {e}")   # None once the request succeeded
            logger.error(f"LLM request failed for LLM URL - {settings.endpoints.LLM_URL} , error : {str(e)}",
                         exc_info=True)

            if resolved_model is not None:
                logger.warning(f"Returning default {resolved_model.__name__} due to LLM error")
                return _default_answer(resolved_model, f"the request failed ({_describe_error(e)})",
                                       model_unavailable(e))

            raise RuntimeError(
                f"LLM request failed for LLM URL - {settings.endpoints.LLM_URL} , error : {str(e)}") from e

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()