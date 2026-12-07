"""A completion budget shared by every model call of one Session Tree.

The Host supplies the budget; the Session API does not. The Runtime asks it before each model call
starts and tells it each provider attempt's usage, with the completion route of the call. The
Runtime holds no prices: a Host that limits spend prices each route itself.
"""

from dataclasses import dataclass
from typing import Literal, Protocol

from .config import CompletionConfig
from .models import CompletionUsage

type CompletionBudgetReason = Literal["token_limit", "price_limit", "pricing_unavailable"]
"""The reasons a budget refuses a call with: a spent token or price limit interrupts the Turn,
and ``pricing_unavailable`` fails it when the budget cannot price the call's route. A Host may
give others."""

TOKEN_LIMIT_REASON = "token_limit"
"""The reason of a Turn interrupted because its Session Tree spent its token budget."""

BUDGET_LIMIT_CAUSE = "budget_limit"
"""The cause of every Turn a budget interrupts; its reason names the limit (``token_limit``)."""


@dataclass(frozen=True, slots=True)
class CompletionBudgetStop:
    """Why a budget refuses another model call, and how the call's Turn ends.

    ``interrupt`` ends the Turn cancelled with the cause ``budget_limit`` and ``reason`` as its
    reason, as for a spent limit.
    ``fail`` fails the Turn with ``reason`` as its error code, as for a route the budget cannot
    price. A call outside any Turn, such as a manual compaction, fails with ``reason`` as its code
    either way.
    """

    reason: CompletionBudgetReason | str
    ends_turn: Literal["interrupt", "fail"]


class CompletionBudget(Protocol):
    """What a Session Tree's model calls may still spend, as the Host decides.

    The Runtime asks once before a model call starts; the call's provider retries always run, and
    calls admitted before another one spent the last of the budget may finish past it. The
    usage of every provider attempt that reported one is recorded when that attempt finishes,
    before any retry of it waits, retries included. Once a budget refuses a call, it should
    refuse every later one. A Host that fails a Turn with its own code lists that code with its
    own failure classification. A tree's Sessions share one event loop.

    Neither method may raise: an error from either fails the whole Session, not only its Turn. A
    Host whose store can fail answers ``admission`` with a ``fail`` stop under a code of its own,
    and keeps a usage it could not save to record it later.
    """

    async def admission(self, config: CompletionConfig) -> CompletionBudgetStop | None:
        """Return why a model call on ``config`` may not start, or None to admit it."""
        ...

    async def record(self, usage: CompletionUsage, config: CompletionConfig) -> None:
        """Add the usage one provider attempt on ``config`` reported."""
        ...


class CompletionTokenBudget:
    """A token limit for one root Session and its subagents.

    A call is admitted while the tree has used fewer tokens than the limit; once it reaches the
    limit, every later admission is refused with ``token_limit``.
    """

    def __init__(self, *, max_total_tokens: int) -> None:
        if max_total_tokens < 0:
            raise ValueError("max_total_tokens must be nonnegative")
        self.max_total_tokens = max_total_tokens
        self._total_tokens = 0

    @property
    def total_tokens(self) -> int:
        return self._total_tokens

    async def admission(self, config: CompletionConfig) -> CompletionBudgetStop | None:
        del config
        if self._total_tokens >= self.max_total_tokens:
            return CompletionBudgetStop(TOKEN_LIMIT_REASON, ends_turn="interrupt")
        return None

    async def record(self, usage: CompletionUsage, config: CompletionConfig) -> None:
        del config
        # Input and output, cached input included.
        self._total_tokens += usage.input_tokens + usage.output_tokens


__all__ = [
    "BUDGET_LIMIT_CAUSE",
    "TOKEN_LIMIT_REASON",
    "CompletionBudget",
    "CompletionBudgetReason",
    "CompletionBudgetStop",
    "CompletionTokenBudget",
]
