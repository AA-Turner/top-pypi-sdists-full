"""Module kind dataclasses + ``Module`` union.

One frozen dataclass per DSPy module kind. Class identity is the kind
tag — there is no kind-discriminator string in the in-memory form.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import types


@dataclass(frozen=True, slots=True)
class Predict:
    signature: types.Signature


@dataclass(frozen=True, slots=True)
class ChainOfThought:
    signature: types.Signature


@dataclass(frozen=True, slots=True)
class MultiChainComparison:
    signature: types.Signature


@dataclass(frozen=True, slots=True)
class ProgramOfThought:
    signature: types.Signature


@dataclass(frozen=True, slots=True)
class RLM:
    signature: types.Signature


@dataclass(frozen=True, slots=True)
class ReAct:
    signature: types.Signature
    tools: tuple[str, ...]

    def __post_init__(self) -> None:
        sorted_tools = tuple(sorted(self.tools))
        if sorted_tools != self.tools:
            object.__setattr__(self, "tools", sorted_tools)


@dataclass(frozen=True, slots=True)
class BestOfN:
    inner: "Module"
    reward_fn_hash: str


@dataclass(frozen=True, slots=True)
class Refine:
    inner: "Module"
    reward_fn_hash: str


@dataclass(frozen=True, slots=True)
class Retry:
    inner: "Module"


@dataclass(frozen=True, slots=True)
class Parallel:
    children: tuple["Module", ...]


@dataclass(frozen=True, slots=True)
class Composite:
    children: tuple["Module", ...]


@dataclass(frozen=True, slots=True)
class Retrieve:
    pass


@dataclass(frozen=True, slots=True)
class KNN:
    trainset_hash: str


@dataclass(frozen=True, slots=True)
class Opaque:
    """Module-level reflector fallback. Carries only the bare class name."""

    name: str


Module = (
    Predict
    | ChainOfThought
    | MultiChainComparison
    | ProgramOfThought
    | RLM
    | ReAct
    | BestOfN
    | Refine
    | Retry
    | Parallel
    | Composite
    | Retrieve
    | KNN
    | Opaque
)
