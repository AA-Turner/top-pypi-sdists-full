"""Minimal dspy stubs covering the surface cmpnd touches.

These are NOT a complete dspy type model — they cover just the
attributes/methods we read in cmpnd/ so basedpyright can drop its
Unknown*/AttributeAccess flags on the dspy boundary. Keep in sync
with ../../../../dspy (we maintain dspy).

When in doubt: prefer narrower types over Any; lean on Any only
for fields whose runtime value is genuinely dynamic.
"""

from collections.abc import Iterable
from typing import Any, Callable, ClassVar, Literal

__version__: str

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

class _Settings:
    lm: LM | None
    callbacks: list[Any]
    def get(self, key: str, default: Any = ...) -> Any: ...
    def configure(self, **kwargs: Any) -> None: ...
    def context(self, **kwargs: Any) -> Any: ...

settings: _Settings

def configure(**kwargs: Any) -> None: ...
def context(**kwargs: Any) -> Any: ...
def load(path: str, *args: Any, **kwargs: Any) -> Any: ...

# ---------------------------------------------------------------------------
# Signatures
# ---------------------------------------------------------------------------

class Signature:
    # Provided by SignatureMeta — pyright sees them as instance attrs.
    # FieldInfo is pydantic; typed as Any to keep this stub free of
    # the pydantic dependency.
    input_fields: ClassVar[dict[str, Any]]
    output_fields: ClassVar[dict[str, Any]]
    fields: ClassVar[dict[str, Any]]
    # Signature is a class; subclasses set __name__ to the user's class name
    # and packaging.py reads it via the instance.
    __name__: ClassVar[str]

# InputField/OutputField return pydantic FieldInfo at runtime, but are
# assigned to type-annotated class attributes (`x: str = dspy.InputField()`),
# so they must type as Any to satisfy the declared attribute type. cmpnd
# itself doesn't call these — they're here so reportAttributeAccessIssue
# stays clean over test files that define dspy.Signature subclasses.
def InputField(*args: Any, **kwargs: Any) -> Any: ...
def OutputField(*args: Any, **kwargs: Any) -> Any: ...

# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------

class Example:
    _input_keys: set[str]
    def toDict(self) -> dict[str, Any]: ...
    def __getattr__(self, name: str) -> Any: ...
    # Example/Prediction are mapping-like — supports dict(prediction).
    def keys(self) -> Iterable[str]: ...
    def __getitem__(self, key: str) -> Any: ...
    def items(self) -> Iterable[tuple[str, Any]]: ...

class Prediction(Example):
    pass

# ---------------------------------------------------------------------------
# Module hierarchy
# ---------------------------------------------------------------------------

class Module:
    signature: Signature | None
    def __init__(self, callbacks: list[Any] | None = ..., **kwargs: Any) -> None: ...
    def predictors(self) -> Iterable[tuple[str, Predict]]: ...
    def named_predictors(self) -> Iterable[tuple[str, Predict]]: ...
    def named_parameters(self) -> Iterable[tuple[str, Any]]: ...
    def __call__(self, *args: Any, **kwargs: Any) -> Prediction: ...
    def dump_state(self, *, json_mode: bool = ...) -> dict[str, Any]: ...

class Predict(Module):
    signature: Signature

class ChainOfThought(Module): ...
class MultiChainComparison(Module): ...
class ProgramOfThought(Module): ...
class ReAct(Module): ...

class Flex(Module):
    def __init__(self, signature: str | type[Signature], *args: Any, **kwargs: Any) -> None: ...

class RLM(Module):
    def __init__(self, signature: str | type[Signature], *args: Any, **kwargs: Any) -> None: ...

class Retrieve:
    def __init__(self, *args: Any, **kwargs: Any) -> None: ...

class Adapter:
    def __init__(self, *args: Any, **kwargs: Any) -> None: ...

class ChatAdapter(Adapter): ...
class JSONAdapter(ChatAdapter): ...
class XMLAdapter(ChatAdapter): ...

# ---------------------------------------------------------------------------
# LM
# ---------------------------------------------------------------------------

class LM:
    model: str
    kwargs: dict[str, Any]
    history: list[Any]
    num_retries: int
    def __init__(self, model: str, *args: Any, **kwargs: Any) -> None: ...
    def dump_state(self) -> dict[str, Any]: ...

# ---------------------------------------------------------------------------
# Evaluate
# ---------------------------------------------------------------------------

class Evaluate:
    def __init__(self, *args: Any, **kwargs: Any) -> None: ...
    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...

# ---------------------------------------------------------------------------
# GEPA — we monkey-patch __init__ and compile so the stub stays loose.
# ---------------------------------------------------------------------------

class GEPA:
    gepa_kwargs: dict[str, Any]
    reflection_lm: LM | None
    metric_fn: Callable[..., Any] | None
    metric: Callable[..., Any] | None
    max_metric_calls: int | None
    max_full_evals: int | None
    auto: str | None
    seed: int | None
    log_dir: str | None
    def __init__(self, *args: Any, **kwargs: Any) -> None: ...
    def compile(self, student: Module, *args: Any, **kwargs: Any) -> Module: ...

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

class Tool:
    func: Callable[..., Any]
    name: str | None
    desc: str | None
    args: dict[str, Any] | None
    arg_types: dict[str, Any] | None
    arg_desc: dict[str, str] | None
    has_kwargs: bool
    def __init__(
        self,
        func: Callable[..., Any],
        name: str | None = ...,
        desc: str | None = ...,
        args: dict[str, Any] | None = ...,
        arg_types: dict[str, Any] | None = ...,
        arg_desc: dict[str, str] | None = ...,
    ) -> None: ...
    def __call__(self, **kwargs: Any) -> Any: ...
    async def acall(self, **kwargs: Any) -> Any: ...
    # `session` and `tool` are `mcp.ClientSession` / `mcp.types.Tool`. Typed as Any
    # because `mcp` is an optional extra: a real annotation would make the stub
    # unresolvable for anyone who has not installed it.
    @classmethod
    def from_mcp_tool(cls, session: Any, tool: Any, *, result_mode: Literal["text", "structured"] = ...) -> Tool: ...
    @classmethod
    def model_construct(cls, **values: Any) -> Tool: ...
