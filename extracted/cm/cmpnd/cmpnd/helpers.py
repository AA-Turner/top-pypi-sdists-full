"""Input/output processing and truncation helpers for callback instrumentation."""

from __future__ import annotations

from typing import Any, cast

from . import identity, models


def truncate_field(value: Any, max_size: int, depth: int = 0) -> Any:
    """Structurally truncate a single field value if it exceeds ``max_size``.

    Thin delegate to ``models.truncate_field`` — the one truncator, homed in
    ``models`` so ``trace_lifecycle`` can reach it without the
    ``helpers``→``models`` circular import. The callback capture path
    (``clean_inputs``/``clean_outputs``/``truncate_outputs``) keeps calling this.
    ``depth`` forwards so a caller entering per-field-value truncation can mark
    the value as nested (``depth=1``) and get the dict key-cap, matching
    ``to_dict``."""
    return models.truncate_field(value, max_size, depth)


def signature_label(signature: Any) -> str:
    """Name a DSPy signature in a few words: its class name, else its fields.

    A signature built from a string is a ``StringSignature`` whatever it holds,
    so it is named by its ``in1, in2 -> out1`` summary instead.
    """
    name = getattr(signature, "__name__", None)
    if name and name != "StringSignature":
        return name
    return identity.build_signature_summary(signature) or str(name or "")


def _is_signature(value: Any, dspy: Any) -> bool:
    signature_type = getattr(dspy, "Signature", None)
    return isinstance(value, type) and isinstance(signature_type, type) and issubclass(value, signature_type)


def _input_value(value: Any, dspy: Any) -> Any:
    """Replace a signature class, alone or among positional args, by its label.

    DSPy hands every adapter ``format``/``parse`` hook the predictor's
    signature, and a ``Predict`` called with ``signature=`` gets one too. A
    signature class's repr embeds its whole instructions and every field's
    metadata, which the span already records once as its own attributes.
    """
    if _is_signature(value, dspy):
        return signature_label(value)
    if isinstance(value, (list, tuple)) and any(_is_signature(item, dspy) for item in value):
        return [signature_label(item) if _is_signature(item, dspy) else item for item in value]
    return value


def clean_inputs(inputs: dict[str, Any], dspy: Any, max_field_size: int) -> dict[str, Any]:
    """Clean and prepare inputs for storage, with per-field truncation.

    A signature class among the inputs is recorded by its label, not its repr
    (``_input_value``).
    """
    result = {}

    # Merge kwargs into top level
    # depth=1: each field's value is nested user data, not the signature's field
    # set, so it gets the dict key-cap. (clean_inputs enters per-field-value; the
    # inputs dict itself is never passed as a depth-0 root here, unlike to_dict.)
    kwargs = inputs.get("kwargs", {})
    for k, v in inputs.items():
        if k != "kwargs":
            serialized = models._safe_serialize(_input_value(v, dspy))
            result[k] = truncate_field(serialized, max_field_size, depth=1)
    for k, v in kwargs.items():
        serialized = models._safe_serialize(_input_value(v, dspy))
        result[k] = truncate_field(serialized, max_field_size, depth=1)

    # Remove empty args
    if "args" in result and not result["args"]:
        del result["args"]

    return result


def is_gepa_bootstrap_wrapper(instance: Any) -> bool:
    """Return whether DSPy's bootstrap tracer temporarily patched this module.

    Reads ``forward`` with ``object.__getattribute__``, as DSPy's bootstrap
    tracer does. ``dspy.Module.__getattribute__`` logs a "calling forward
    directly is discouraged" warning for any read of ``forward`` outside
    ``__call__``, and this check runs on every module call.
    """
    try:
        forward = object.__getattribute__(instance, "forward")
    except AttributeError:
        return False
    function = getattr(forward, "__func__", forward)
    return (
        getattr(function, "__module__", None) == "dspy.teleprompt.bootstrap_trace"
        and getattr(function, "__name__", None) == "patched_forward"
    )


def normalize_gepa_bootstrap_output(outputs: Any, dspy: Any, *, in_optimization: bool) -> Any:
    """Return the prediction from a GEPA ``(prediction, trace)`` result pair."""
    if not in_optimization or not isinstance(outputs, tuple) or len(outputs) != 2:
        return outputs

    prediction, trace = outputs
    if not isinstance(trace, list):
        return outputs

    for entry in trace:
        if (
            not isinstance(entry, tuple)
            or len(entry) != 3
            or not isinstance(entry[0], dspy.Module)
            or not isinstance(entry[1], dict)
        ):
            return outputs

    return prediction


def clean_outputs(outputs: Any, _instance: Any, dspy: Any, max_field_size: int) -> dict[str, Any]:
    """Clean and prepare outputs for storage, with per-field truncation."""
    if isinstance(outputs, dspy.Prediction):
        # toDict() may return objects that need further serialization
        serialized = models._safe_serialize(outputs.toDict())
    elif isinstance(outputs, dict):
        serialized = models._safe_serialize(outputs)
    else:
        serialized = {"result": models._safe_serialize(outputs)}

    # Apply per-field truncation
    return truncate_field(serialized, max_field_size)


# The request fields a Responses API reply copies back. The LM call's inputs
# already hold the request, so the stored reply drops them. The reply's other
# settings stay: they report what the provider applied, such as a reasoning
# summary it changed from the one requested.
RESPONSES_REQUEST_ECHO = ("instructions", "tools")


def without_request_echo(outputs: Any) -> Any:
    """``outputs`` serialized, without the request a Responses reply copies back.

    Returns new containers, so the reply DSPy hands the program keeps its echo.
    """
    safe = models._safe_serialize(outputs)
    if not isinstance(safe, dict):
        return safe
    provider_data = safe.get("provider_data")
    if not isinstance(provider_data, dict) or provider_data.get("object") != "response":
        return safe
    kept = {key: value for key, value in provider_data.items() if key not in RESPONSES_REQUEST_ECHO}
    return {**safe, "provider_data": kept}


def truncate_outputs(outputs: Any, max_field_size: int) -> Any:
    """Truncate outputs if too large (uses per-field truncation)."""
    try:
        # First ensure the outputs are serializable
        safe_outputs = models._safe_serialize(outputs)
        return truncate_field(safe_outputs, max_field_size)
    except Exception:
        return {"_error": "Failed to serialize outputs"}


def get_metric_name(metric: Any) -> str:
    """Extract the original metric function name, unwrapping DSPy wrappers.

    DSPy often wraps user metrics in internal functions like 'wrapped_metric'.
    This method attempts to find the original metric name by:
    1. Checking for __wrapped__ attribute (standard functools convention)
    2. Inspecting closure variables for the original metric
    3. Falling back to the wrapper's __name__
    """
    # Check for __wrapped__ (functools.wraps convention)
    if hasattr(metric, "__wrapped__"):
        return get_metric_name(metric.__wrapped__)

    name = getattr(metric, "__name__", None) or metric.__class__.__name__

    # If it's a DSPy wrapper, try to find the original metric in closure
    if name in ("wrapped_metric", "wrapper", "_wrapper", "inner"):
        try:
            # Check closure for the original metric
            closure = getattr(metric, "__closure__", None)
            if closure:
                for cell in closure:
                    cell_contents = cell.cell_contents
                    if callable(cell_contents) and cell_contents is not metric:
                        inner_name = getattr(cell_contents, "__name__", None)
                        # Skip other wrapper names
                        _skip = ("wrapped_metric", "wrapper", "_wrapper", "inner")
                        if inner_name and inner_name not in _skip:
                            return inner_name
        except (ValueError, AttributeError):
            pass

    return name


def infer_provider(instance: Any) -> str:
    """Infer LM provider from model name."""
    model = getattr(instance, "model", "")
    if "gpt" in model or "openai" in model:
        return "openai"
    elif "claude" in model or "anthropic" in model:
        return "anthropic"
    elif "gemini" in model:
        return "google"
    elif "llama" in model or "mistral" in model:
        return "together"
    else:
        return "unknown"


# The LM kwargs the SDK may copy off an LM: into an ``lm.*`` span attribute,
# which every member of the org can read, and into the ``dspy.LM(...)`` line of
# deployed source. An allow-list, because an LM's kwargs carry provider
# credentials under names no deny-list keeps up with, such as
# ``aws_secret_access_key``, ``azure_ad_token``, ``vertex_credentials`` and
# ``extra_headers``, and ``dspy.LM.dump_state()`` drops only ``api_key``. A
# worker spends the deployment's sealed credential, so neither copy needs one.
#
# It holds what a provider is asked for (a superset of
# ``optimization.SAMPLING_KEYS``) and the ``dspy.LM`` settings that shape a
# call, and nothing that names a destination: ``api_base`` and ``base_url``
# stay out.
SAFE_LM_KWARGS: frozenset[str] = frozenset(
    {
        # Sampling and response shape.
        "temperature",
        "max_tokens",
        "max_completion_tokens",
        "top_p",
        "top_k",
        "n",
        "stop",
        "presence_penalty",
        "frequency_penalty",
        "seed",
        "logprobs",
        "top_logprobs",
        "reasoning_effort",
        "thinking",
        "verbosity",
        "response_format",
        "tools",
        "tool_choice",
        "parallel_tool_calls",
        "service_tier",
        "cache_control_injection_points",
        # dspy.LM call settings. `model_type` picks the API family DSPy runs the LM on,
        # and the platform runs it on the same one.
        "model_type",
        "cache",
        "num_retries",
        "use_developer_role",
        "rollout_id",
    }
)


# The LM kwargs that carry a provider credential: ``api_key`` and LiteLLM's other
# credential arguments. One list, with the credential headers below, read in three places,
# so a name added here reaches all of them:
#
# - ``cmpnd deploy FILE``'s import check refuses a bundle whose import built an LM with
#   one of them set, because the platform stores the source it deploys;
# - ``cmpnd.Client.optimize_deployment`` refuses an LM that carries one, because a run spends only sealed
#   credentials;
# - the callback strips them from an LM call's span inputs, as it never copies them into
#   ``lm.*`` attributes (SAFE_LM_KWARGS names neither them nor anything like them).
#
# ``api_base`` and ``base_url`` are not on it. An address holds nothing secret: every
# member of an org reads a credential's host, and a program keeps its ``api_base`` for its
# laptop run. They stay out of span attributes and deployed source all the same, because
# SAFE_LM_KWARGS names what may be copied and an address is not on that list.
CREDENTIAL_LM_KWARGS: tuple[str, ...] = (
    "api_key",
    "api_secret",
    "aws_access_key_id",
    "aws_secret_access_key",
    "aws_session_token",
    "azure_ad_token",
    "azure_ad_token_provider",
    "azure_password",
    "client_secret",
    "vertex_credentials",
)


# The LM kwargs that hold HTTP headers LiteLLM sends with each call. A gateway key often
# travels in one, as ``extra_headers={"Authorization": "Bearer ..."}``, so the three
# checks above read every header in them whose name :func:`credential_header` matches.
CREDENTIAL_HEADER_LM_KWARGS: tuple[str, ...] = ("extra_headers", "headers")

# Words that mark a header as carrying a credential, matched against its lowercased name:
# ``Authorization``, ``Proxy-Authorization``, ``x-api-key``, ``api-key``,
# ``x-goog-api-key``, ``Ocp-Apim-Subscription-Key``, ``X-Auth-Token``, ``Cookie``. A
# header with none of them, such as ``HTTP-Referer`` or ``X-Title``, passes.
_CREDENTIAL_HEADER_WORDS: tuple[str, ...] = ("auth", "key", "token", "secret", "cookie", "password")


def credential_header(name: Any) -> bool:
    """Whether an HTTP header of this name carries a credential."""
    return isinstance(name, str) and any(word in name.lower() for word in _CREDENTIAL_HEADER_WORDS)


def credential_fields(kwargs: Any) -> list[str]:
    """The credentials an LM's kwargs set to a value: each :data:`CREDENTIAL_LM_KWARGS`
    entry, in list order, then each credential header, as ``extra_headers['Authorization']``.

    A field set to ``None`` or an empty value is not set: that is what
    ``api_key=os.environ.get("OPENAI_API_KEY")`` yields where the environment holds no key.
    """
    if not isinstance(kwargs, dict):
        return []
    fields = [name for name in CREDENTIAL_LM_KWARGS if kwargs.get(name)]
    for holder in CREDENTIAL_HEADER_LM_KWARGS:
        headers = kwargs.get(holder)
        if isinstance(headers, dict):
            fields.extend(f"{holder}[{name!r}]" for name, value in headers.items() if value and credential_header(name))
    return fields


def without_credentials(inputs: Any) -> Any:
    """``inputs`` with every credential :func:`credential_fields` names removed, at the top
    level and in the nested keyword arguments an LM call's hook inputs carry: ``kwargs``
    through DSPy 3.4, and ``options`` where the LM takes an lm15 ``Request``."""
    if not isinstance(inputs, dict):
        return inputs
    kept = _without_credential_kwargs(inputs)
    for holder in ("kwargs", "options"):
        nested = kept.get(holder)
        if isinstance(nested, dict):
            kept[holder] = _without_credential_kwargs(nested)
    return kept


def _without_credential_kwargs(kwargs: dict[str, Any]) -> dict[str, Any]:
    kept = {key: value for key, value in kwargs.items() if key not in CREDENTIAL_LM_KWARGS}
    for holder in CREDENTIAL_HEADER_LM_KWARGS:
        headers = kept.get(holder)
        if isinstance(headers, dict):
            kept[holder] = {name: value for name, value in headers.items() if not credential_header(name)}
    return kept


def environment_variable_missing(error: BaseException) -> str | None:
    """The variable a ``KeyError`` says the code read with ``os.environ[...]``, or None.

    True only for the error ``os.environ``'s own lookup raised, so a ``KeyError`` from a
    dict the program built is left alone. The hosted kernel and ``cmpnd deploy``'s import
    check both run a program with no provider key in its environment, and both name the
    variable with :func:`environment_read_advice`.
    """
    if type(error) is not KeyError or len(error.args) != 1 or not isinstance(error.args[0], str):
        return None
    last = error.__traceback__
    while last is not None and last.tb_next is not None:
        last = last.tb_next
    if last is None:
        return None
    code = last.tb_frame.f_code
    filename = code.co_filename.replace("\\", "/")
    if code.co_name != "__getitem__" or not (filename.endswith("/os.py") or filename == "<frozen os>"):
        return None
    return error.args[0]


def environment_read_advice(variable: str) -> str:
    """What to write instead of ``os.environ[variable]`` in a program that runs hosted."""
    return (
        f"The program reads os.environ[{variable!r}] as it loads, and a hosted program's environment "
        "holds no provider keys: a hosted call spends a provider your organization added. Read it "
        f"with os.environ.get({variable!r}), which yields None when hosted and keeps the key in your "
        "own runs, and add the key with `cmpnd providers add`."
    )


def safe_lm_kwargs(kwargs: Any) -> dict[str, Any]:
    """The entries of an LM's kwargs or ``dump_state()`` that :data:`SAFE_LM_KWARGS` names."""
    if not isinstance(kwargs, dict):
        return {}
    return {key: value for key, value in kwargs.items() if key in SAFE_LM_KWARGS}


def split_example(example: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """An example's inputs and labels, as its ``with_inputs`` states them.

    Read through DSPy's public ``inputs()`` and ``labels()``, the split DSPy runs the
    program and the metric by. A row that states no split, such as a plain dict, names
    no label, so all of it is its inputs. The program is never read to guess a split.
    """
    import dspy

    if isinstance(example, dict):
        return dict(example), {}
    if isinstance(example, dspy.Example):
        try:
            return example.inputs().toDict(), example.labels().toDict()
        except ValueError:
            return example.toDict(), {}
    to_dict = getattr(example, "toDict", None)
    return (cast("dict[str, Any]", to_dict()) if callable(to_dict) else {}), {}
