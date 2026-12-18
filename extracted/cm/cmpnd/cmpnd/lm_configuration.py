"""Hosted LM declarations, resolved by binding name and object identity."""

from __future__ import annotations

import sys
from typing import Any, TypedDict

from .credentials import Provider, chosen, name_of


class LMConfigurationError(ValueError):
    """A hosted binding declaration cannot be resolved consistently."""


class LMCapabilities(TypedDict, total=False):
    """What a program states about a hosted binding's model, over what DSPy reports for it.

    A hosted chat binding reports what DSPy reports for its model. Each key here is one of
    ``dspy.BaseLM``'s capability properties, and a stated key replaces DSPy's answer for
    the binding while an absent key keeps it.

    ``protocol`` is present only for a System One binding, which :class:`SystemOne` and an
    LM DSPy reads as a System One model write. Absent, the binding is a chat model. A
    System One binding states no capability.
    """

    supports_function_calling: bool
    supports_reasoning: bool
    supports_response_schema: bool
    supported_params: list[str]
    protocol: str


# The wire protocol a binding's model speaks, named for the protocol and never for a
# provider or a client library: a chat model answers chat completions, and a System One
# model (TypeSafe's System One protocol, which other providers serve too) answers a set
# of questions about a state.
CHAT_COMPLETIONS = "chat_completions"
SYSTEM_ONE = "system_one"
_PROTOCOLS = frozenset({CHAT_COMPLETIONS, SYSTEM_ONE})

# The sampling a deploy's ``lm`` may carry, each named as DSPy and the provider take it.
# A run's bindings carry ``optimization.SAMPLING_KEYS``.
DEPLOYMENT_SAMPLING_KEYS = ("temperature", "max_tokens", "reasoning_effort")

# The capabilities a declaration may state, named as ``dspy.BaseLM``'s properties.
_FLAGS = ("supports_function_calling", "supports_reasoning", "supports_response_schema")
_CAPABILITIES = (*_FLAGS, "supported_params")

# What a System One declaration says: its protocol, and no capability.
_SYSTEM_ONE_HINTS: dict[str, Any] = {"protocol": SYSTEM_ONE}


def _validate_lm_capabilities(value: object) -> dict[str, LMCapabilities]:
    if not isinstance(value, dict):
        raise LMConfigurationError("lm_capabilities must map exact binding names to capability declarations")
    result: dict[str, LMCapabilities] = {}
    for binding, declaration in value.items():
        if not isinstance(binding, str) or not binding or binding != binding.strip():
            raise LMConfigurationError(
                "lm_capabilities binding names must be nonempty strings without surrounding whitespace"
            )
        if not isinstance(declaration, dict):
            raise LMConfigurationError(f"lm_capabilities[{binding!r}] must be a capability declaration")
        unknown = declaration.keys() - {*_CAPABILITIES, "protocol"}
        if unknown:
            raise LMConfigurationError(f"lm_capabilities[{binding!r}] has unknown fields: {sorted(unknown, key=str)}")
        hints: LMCapabilities = {}
        if "supported_params" in declaration:
            params = declaration["supported_params"]
            if not isinstance(params, list) or any(not isinstance(param, str) or not param for param in params):
                raise LMConfigurationError(
                    f"lm_capabilities[{binding!r}].supported_params must be a list of nonempty strings"
                )
            hints["supported_params"] = list(dict.fromkeys(params))
        for flag in _FLAGS:
            if flag in declaration:
                if not isinstance(declaration[flag], bool):
                    raise LMConfigurationError(f"lm_capabilities[{binding!r}].{flag} must be a boolean")
                hints[flag] = declaration[flag]
        protocol = declaration.get("protocol", CHAT_COMPLETIONS)
        if protocol not in _PROTOCOLS:
            raise LMConfigurationError(
                f"lm_capabilities[{binding!r}].protocol must be one of {sorted(_PROTOCOLS)} (got {protocol!r})"
            )
        if protocol == SYSTEM_ONE and hints:
            raise LMConfigurationError(
                f"lm_capabilities[{binding!r}] is a System One binding, which takes no sampling "
                "parameters, response schema, function calling or reasoning"
            )
        if hints.get("supports_response_schema") and "response_format" not in hints.get(
            "supported_params", ["response_format"]
        ):
            raise LMConfigurationError(
                f"lm_capabilities[{binding!r}] requires response_format in supported_params for schema output"
            )
        if protocol == SYSTEM_ONE:
            hints["protocol"] = SYSTEM_ONE
        result[binding] = hints
    return result


_objects: list[Any] = []
_authored = False
_names: dict[str, dict[str, Any]] = {}
_restored: dict[str, dict[str, Any]] = {}


def reset() -> None:
    global _authored
    _authored = False
    _objects.clear()
    _names.clear()
    _restored.clear()


def begin_authored() -> None:
    """Start the isolated importer or kernel scope before loading authored code."""
    global _authored
    reset()
    _authored = True


def _object_declaration(lm: Any) -> Any:
    declaration = getattr(lm, "_cmpnd_lm_capabilities", None)
    if declaration is not None and declaration[0] == id(lm):
        return declaration[1:]
    return None


def _name(value: object) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise LMConfigurationError("an LM binding name must be a nonempty string without surrounding whitespace")
    return value


def _model(lm: Any) -> str:
    model = lm if isinstance(lm, str) else getattr(lm, "model", None)
    if not isinstance(model, str) or not model:
        raise LMConfigurationError("configure_lm needs an LM object with a nonempty model name")
    return model


def _merge(target: dict[str, Any], name: str, declaration: dict[str, Any]) -> None:
    if name in target and target[name] != declaration:
        raise LMConfigurationError(f"conflicting LM capability declarations for binding {name!r}")
    target[name] = declaration


def configure_lm(
    lm: Any,
    *,
    supports_function_calling: bool | None = None,
    supports_reasoning: bool | None = None,
    supports_response_schema: bool | None = None,
    supported_params: list[str] | None = None,
) -> None:
    """State what a hosted LM supports where DSPy reports it wrong or does not know.

    A hosted LM reports what DSPy reports for its model on your machine: whether it calls
    functions natively, reasons natively, takes a response schema, and which parameters
    it takes. DSPy's adapters choose the prompt from those answers. Each argument stated
    here replaces DSPy's answer for this LM's hosted bindings, and each left as ``None``
    keeps DSPy's. The arguments are named as ``dspy.BaseLM``'s properties.

    ``lm`` is an LM object or a hosted binding name, such as ``"judge"``. Every binding
    created from the same object shares its declaration. Separate objects remain
    independent, even when their settings match. Packaged declarations retain their
    resolved model and cannot follow a model change. A stated response schema needs
    ``response_format`` among stated parameters. A System One model states no
    capability, so stating one for an LM DSPy reads as one is refused.
    """
    declaration: dict[str, Any] = {
        name: value
        for name, value in (
            ("supports_function_calling", supports_function_calling),
            ("supports_reasoning", supports_reasoning),
            ("supports_response_schema", supports_response_schema),
            ("supported_params", supported_params),
        )
        if value is not None
    }
    if not isinstance(lm, str) and speaks_system_one(lm):
        declaration["protocol"] = SYSTEM_ONE
    hints = dict(_validate_lm_capabilities({"binding": declaration})["binding"])
    if isinstance(lm, str):
        if not _authored:
            raise LMConfigurationError(
                "named LM declarations are supported only inside authored programs; pass an LM object"
            )
        _merge(_names, _name(lm), hints)
        return
    _declare(lm, hints)


def _declare(lm: Any, hints: dict[str, Any]) -> None:
    """Attach a declaration to one LM object, shared by every binding made from it."""
    model = _model(lm)
    declared = _object_declaration(lm)
    if declared is not None and declared != (model, hints):
        raise LMConfigurationError("conflicting LM capability declarations for the same LM object")
    lm._cmpnd_lm_capabilities = (id(lm), model, hints)
    if _authored and not any(obj is lm for obj in _objects):
        _objects.append(lm)


class SystemOne:
    """A System One decision model, for a run's ``lms``.

    A System One model answers a set of questions about a state instead of continuing a
    conversation: TypeSafe's Jev, or another endpoint serving the same schema. On DSPy 3.5
    and later, write the model as DSPy does, and the binding is a System One binding
    because DSPy reads it as one::

        typesafe = client.get_provider("typesafe")
        client.optimize_deployment(deployment, ..., lms={"judge": dspy.LM("typesafe:jev-latest")}, provider=typesafe)

    ``cmpnd.SystemOne`` says the same where the LM object cannot: on an older DSPy, or for
    an endpoint DSPy does not know serves System One. A hosted judge built on DSPy 3.4's
    ``dspy.experimental.TypeSafe`` runs against the run's System One binding without
    naming a key or a URL::

        luna = client.get_provider("luna-exec")
        client.optimize_deployment(deployment, ..., lms={"judge": cmpnd.SystemOne("lunaroute/djev", provider=luna)})

    ``model`` is the model the binding asks for. The platform drops its provider segment
    on the wire, as it does for every binding, so ``lunaroute/djev`` reaches the endpoint
    as ``djev``. ``provider`` is the provider this binding spends, which must serve
    ``system_one``. Without one, the binding spends the run's ``provider=`` or the
    organization's default, like any other binding. ``credential`` is the deprecated name
    of ``provider``, which still works and warns. A binding is a System One binding only
    when it is written this way or is an LM DSPy reads as a System One model; a model name
    on its own never is.
    """

    def __init__(self, model: str, *, provider: Provider | None = None, credential: Provider | None = None):
        if not isinstance(model, str) or not model.strip():  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
            raise ValueError(f"cmpnd.SystemOne needs a model, such as 'typesafe/jev-latest' (got {model!r})")
        provider = chosen(provider, credential, "cmpnd.SystemOne")
        # The wire names the provider ``credential``, so the field keeps that word.
        self.credential_name = name_of(provider, "cmpnd.SystemOne(provider=)")
        self.provider = provider
        self.model = model.strip()
        _declare(self, dict(_SYSTEM_ONE_HINTS))

    def __repr__(self) -> str:
        if self.credential_name is None:
            return f"cmpnd.SystemOne({self.model!r})"
        return f"cmpnd.SystemOne({self.model!r}, provider={self.credential_name!r})"


class HostedLM:
    """An LM as a hosted run spends it: on a sealed provider key, never on its own key.

    It wraps the LM in a hosted binding. It exists only in the call that starts the run,
    so the program's own code stays the code that runs on a laptop. ``reflection_lm=``
    and ``lms=`` take it::

        openai = client.get_provider("openai")
        client.optimize_deployment(
            deployment, ..., reflection_lm=cmpnd.HostedLM(dspy.LM("openai/gpt-5"), provider=openai)
        )

    ``lm`` is the ``dspy.LM`` you would pass on its own, or a bare model name. Its model
    and sampling travel as they would without the wrapper, and so does its protocol: an
    LM DSPy reads as a System One model, such as ``dspy.LM("typesafe:jev-latest")`` on
    DSPy 3.5, stays a System One binding. A key on it stays on your machine, so the LM a
    laptop run spends its own key with serves the hosted run too. The hosted call refuses
    a key on an unwrapped LM, because there it would look spent. ``provider`` is the
    provider the binding spends instead of the run's ``provider=`` or the organization's
    default. Without one, the binding spends those. ``credential`` is the deprecated name
    of ``provider``, which still works and warns.
    """

    def __init__(self, lm: Any, *, provider: Provider | None = None, credential: Provider | None = None):
        if isinstance(lm, (HostedLM, SystemOne)):
            raise TypeError(
                f"cmpnd.HostedLM wraps an LM, and {lm!r} is already a hosted binding. Name its "
                "provider on it: cmpnd.SystemOne(model, provider=...) or cmpnd.HostedLM(lm, provider=...)"
            )
        provider = chosen(provider, credential, "cmpnd.HostedLM")
        name = name_of(provider, "cmpnd.HostedLM(provider=)")
        _model(lm)
        self.lm = lm
        self.provider = provider
        # The wire names the provider ``credential``, so the field keeps that word.
        self.credential_name: str | None = name

    @property
    def model(self) -> str:
        """The wrapped LM's model."""
        return _model(self.lm)

    def __repr__(self) -> str:
        if self.credential_name is None:
            return f"cmpnd.HostedLM({self.lm!r})"
        return f"cmpnd.HostedLM({self.lm!r}, provider={self.credential_name!r})"


def unwrap(lm: Any) -> Any:
    """The LM a binding declares: the one inside a :class:`HostedLM`, else ``lm`` itself.

    A capability declaration made with :func:`configure_lm` attaches to the LM object, so
    the wrapper resolves through what it wraps.
    """
    return lm.lm if isinstance(lm, HostedLM) else lm


def _is_dspy_lm(lm: Any) -> bool:
    """Whether ``lm`` is a DSPy LM. Read through ``sys.modules`` so this module never imports dspy."""
    dspy = sys.modules.get("dspy")
    base = getattr(dspy, "BaseLM", None)
    return isinstance(base, type) and isinstance(lm, base)


def speaks_system_one(lm: Any) -> bool:
    """Whether a binding's model speaks the System One protocol, read from the value's type.

    A :class:`SystemOne` does, and so does an LM DSPy itself reports as a System One model
    (``supports_decision_requests``), such as ``dspy.LM("typesafe:jev-latest")`` on DSPy
    3.5. The model string is never parsed for it.
    """
    lm = unwrap(lm)
    return isinstance(lm, SystemOne) or getattr(lm, "supports_decision_requests", False) is True


def lm_model(lm: Any, subject: str) -> str:
    """The model an LM names, or a ValueError saying what ``subject`` was given instead.

    Duck-typed on ``.model``, because this module never imports dspy. ``subject`` is the
    caller's own spelling of where the LM came from (``reflection_lm``, ``lms["critic"]``),
    so the message points at the argument the caller wrote.
    """
    model = getattr(lm, "model", None)
    if not isinstance(model, str) or not model:
        raise ValueError(
            f"{subject} must be a model name or an LM with a `.model` string "
            f"(got {type(lm).__name__} with model={model!r})"
        )
    return model


def reflection_model_type(lm: Any) -> str | None:
    """The ``model_type`` ``reflection_lm`` states, which a hosted run builds it with.

    A ``dspy.LM`` runs on the wire its DSPy selects for its ``model_type``. A value other
    than this DSPy's default is a statement, so the run carries it, ``chat`` or
    ``responses``, and the kernel builds the reflection model's ``dspy.LM`` with it. The
    default states nothing, and neither do a model name or an LM whose class takes no
    ``model_type``: the reflection model then runs on the kernel line's DSPy default, as
    the run's own LM does. ``text`` is refused: no hosted protocol serves text completions.
    """
    stated, _ = _stated_model_type(lm) or (None, None)
    if stated is not None and stated not in ("chat", "responses"):
        raise ValueError(
            f"reflection_lm states model_type={stated!r}, and a hosted reflection model runs with "
            "model_type='chat' or model_type='responses'. Build it with one of them, or drop "
            "model_type to run it on DSPy's default"
        )
    return stated


def _stated_model_type(lm: Any) -> tuple[str, Any] | None:
    """``(model_type, default)`` when ``lm``'s ``model_type`` differs from its class's
    default, else None."""
    import inspect

    if isinstance(lm, HostedLM):
        lm = lm.lm
    stated = getattr(lm, "model_type", None)
    if not isinstance(stated, str) or isinstance(lm, (str, SystemOne)):
        return None
    try:
        parameter = inspect.signature(type(lm).__init__).parameters.get("model_type")
    except (TypeError, ValueError):
        return None
    if parameter is None or parameter.default is inspect.Parameter.empty or stated == parameter.default:
        return None
    return stated, parameter.default


def refuse_stated_model_type(lm: Any, subject: str) -> None:
    """Refuse an LM a hosted call builds whose ``model_type`` is not its DSPy's default.

    The platform runs each chat binding on the wire DSPy selects for its LM value. It
    reads ``model_type`` off the LMs the program and an optimize file build, because it
    imports them itself. An LM passed to the hosted call in ``lms=`` is built here, and its
    binding carries only its model and sampling, so a ``model_type`` other than DSPy's
    default would not reach the run. ``reflection_lm=`` carries its own
    (:func:`reflection_model_type`). ``lm`` is anything
    :func:`lm_binding` takes; a model name, a :class:`SystemOne` and an LM whose class
    takes no ``model_type`` state none.
    """
    if (statement := _stated_model_type(lm)) is None:
        return
    stated, default = statement
    raise ValueError(
        f"{subject} states model_type={stated!r}, and a hosted run builds this LM with DSPy's "
        f"default, model_type={default!r}: the run carries only its model and sampling. "
        f"Build the LM with model_type={stated!r} in an optimize file, or in the program for its "
        f"own LM, where the platform reads it itself. Or drop model_type to run it on DSPy's default"
    )


def lm_binding(lm: Any, subject: str, *, sampling_keys: tuple[str, ...]) -> dict[str, Any]:
    """The binding value a hosted call spends for ``lm``: ``{model, protocol, sampling, credential}``.

    Every LM a hosted call spends becomes one: a deployment's own LM, each of a run's
    ``lms``, and its ``reflection_lm``. ``lm`` is a model name, a ``dspy.LM``, a
    :class:`HostedLM` or a :class:`SystemOne`.

    - ``model`` is the model exactly as written.
    - ``protocol`` comes from the value's type (:func:`speaks_system_one`): ``system_one``
      or ``chat_completions``.
    - ``sampling`` is what a chat LM asks a provider for, read from ``dump_state()`` and
      narrowed to ``sampling_keys``. A System One binding carries none, because the
      protocol takes none. Absent when empty.
    - ``credential`` is the provider a :class:`HostedLM` or :class:`SystemOne` names.
      Absent when it names none.

    A decision client that is not a DSPy LM, such as DSPy 3.4's
    ``dspy.experimental.TypeSafe``, is refused: it carries its own key and address rather
    than naming a provider, so the platform has nothing to resolve.
    """
    credential: str | None = None
    if isinstance(lm, HostedLM):
        credential = lm.credential_name
        lm = lm.lm
    if isinstance(lm, SystemOne):
        entry: dict[str, Any] = {"model": lm.model, "protocol": SYSTEM_ONE}
        credential = lm.credential_name
    elif isinstance(lm, str):
        entry = {"model": lm, "protocol": CHAT_COMPLETIONS}
    else:
        if speaks_system_one(lm) and not _is_dspy_lm(lm):
            raise ValueError(
                f"{subject} is a {type(lm).__name__} client, which names a key and a URL rather "
                f"than a provider. Bind the model with cmpnd.SystemOne, for example "
                f"cmpnd.SystemOne('typesafe/jev-latest'), or on DSPy 3.5 and later with "
                f"dspy.LM('typesafe:jev-latest'); a judge that builds its own "
                f"{type(lm).__name__} runs against that binding when hosted"
            )
        entry = {"model": lm_model(lm, subject)}
        if speaks_system_one(lm):
            entry["protocol"] = SYSTEM_ONE
        else:
            entry["protocol"] = CHAT_COMPLETIONS
            state = lm.dump_state() if hasattr(lm, "dump_state") else {}
            sampling = {key: state[key] for key in sampling_keys if key in state and state[key] is not None}
            if sampling_keys == DEPLOYMENT_SAMPLING_KEYS:
                effort = sampling.get("reasoning_effort")
                if not isinstance(effort, str) or not effort.strip():
                    sampling.pop("reasoning_effort", None)
            if sampling:
                entry["sampling"] = sampling
    if credential is not None:
        entry["credential"] = credential
    return entry


def restore(declarations: object) -> None:
    """Load model-pinned declarations from a packaged artifact."""
    if not isinstance(declarations, dict):
        raise LMConfigurationError("lm_capabilities must map binding names to declarations")
    for name, declaration in declarations.items():
        _name(name)
        if not isinstance(declaration, dict):
            raise LMConfigurationError(f"lm_capabilities[{name!r}] must be a capability declaration")
        model = _model(declaration.get("model"))
        stored = _current_shape({k: v for k, v in declaration.items() if k != "model"})
        hints = _validate_lm_capabilities({name: stored})[name]
        _merge(_restored, name, {"model": model, **hints})


def _current_shape(declaration: dict[str, Any]) -> dict[str, Any]:
    """A stored declaration in the shape this SDK writes.

    A saved optimization bundle keeps the declaration the SDK that packaged it wrote, and
    continuing the run loads it again. Earlier SDKs named the protocol ``dialect`` and wrote
    a System One declaration with empty ``supported_params`` and a false
    ``supports_response_schema``, which state nothing.
    """
    if "dialect" not in declaration:
        return declaration
    current = {k: v for k, v in declaration.items() if k != "dialect"}
    current["protocol"] = declaration["dialect"]
    if current["protocol"] == SYSTEM_ONE:
        if current.get("supported_params") == []:
            del current["supported_params"]
        if current.get("supports_response_schema") is False:
            del current["supports_response_schema"]
    return current


def resolve(bindings: dict[str, Any], *, require_all: bool = True) -> dict[str, Any]:
    """Resolve aliases and names, rejecting conflicts before any LM call.

    Packaging a program alone may defer named optimization declarations. The
    optimization package resolves the full set and rejects names it cannot bind.
    """
    bindings = {name: unwrap(lm) for name, lm in bindings.items()}
    result: dict[str, Any] = {}
    for name, lm in bindings.items():
        _name(name)
        if name not in _restored and name not in _names and _object_declaration(lm) is None:
            if _is_dspy_lm(lm) and speaks_system_one(lm):
                # A DSPy LM that DSPy itself reads as a System One model declares itself:
                # the kernel builds a System One client for the binding from this entry.
                result[name] = {"model": _model(lm), **_SYSTEM_ONE_HINTS}
            continue
        model = _model(lm)
        if name in _restored:
            stored = _restored[name]
            if stored["model"] != model:
                raise LMConfigurationError(
                    f"model changed for binding {name!r}; configure the replacement with a new declaration"
                )
            _merge(result, name, dict(stored))
        if name in _names:
            _merge(result, name, {"model": model, **_names[name]})
        declaration = _object_declaration(lm)
        if declaration is not None:
            declared_model, hints = declaration
            if declared_model != model:
                raise LMConfigurationError(
                    f"model changed for binding {name!r}; configure the replacement with a new declaration"
                )
            _merge(result, name, {"model": model, **hints})
    if require_all:
        unresolved = sorted((_names.keys() | _restored.keys()) - bindings.keys())
        if unresolved:
            raise LMConfigurationError(f"unresolved LM capability binding declarations: {', '.join(unresolved)}")
        if any(not any(obj is lm for lm in bindings.values()) for obj in _objects):
            raise LMConfigurationError(
                "unresolved LM object capability declaration; pass that object as a hosted binding"
            )
    return result


def resolve_call(identities: dict[str, Any], models: dict[str, Any]) -> dict[str, Any]:
    """Resolve the objects loaded for one call against its granted model names."""
    identities = {name: unwrap(lm) for name, lm in identities.items()}
    declarations = resolve(identities, require_all=False)
    unresolved = _names.keys() - identities.keys() - _restored.keys()
    if unresolved:
        raise LMConfigurationError(f"unresolved LM capability binding declarations: {', '.join(sorted(unresolved))}")
    for obj in _objects:
        if not any(obj is value for value in identities.values()):
            raise LMConfigurationError(
                "unresolved LM object capability declaration; pass that object as a hosted binding"
            )
    for name, model in models.items():
        if name in declarations and declarations[name]["model"] != model:
            raise LMConfigurationError(
                f"model changed for binding {name!r}; configure the replacement with a new declaration"
            )
    return {name: declaration for name, declaration in declarations.items() if name in models}
