"""Filter types accepted by the Mistral Search Index backend.

Defines concrete subclasses of the core logical filters bound to the
Mistral Search Index ``Filter`` union, and the closed ``Filter`` union itself. All
Mistral Search Index and search-studio code imports filter types from here rather
than from the core toolkit filter module.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal, Union

from pydantic import Field, field_validator

from mistralai.search.toolkit.search.filter import And as CoreAnd
from mistralai.search.toolkit.search.filter import Equal as CoreEqual
from mistralai.search.toolkit.search.filter import Filter as CoreFilter
from mistralai.search.toolkit.search.filter import In as CoreIn
from mistralai.search.toolkit.search.filter import Not as CoreNot
from mistralai.search.toolkit.search.filter import Or as CoreOr
from mistralai.search.toolkit.search.filter import Range, union_guard

__all__ = [
    "And",
    "Contains",
    "Equal",
    "Filter",
    "In",
    "Not",
    "Or",
    "Range",
]


class And(CoreAnd["_MistralSearchIndexFilter"]):  # noqa: F821
    """Conjunction: rows must match every sub-filter."""


class Or(CoreOr["_MistralSearchIndexFilter"]):  # noqa: F821
    """Disjunction: rows must match at least one sub-filter."""


class Not(CoreNot["_MistralSearchIndexFilter"]):  # noqa: F821
    """Negate a filter: rows must not match."""


def _reject_nul[N: (int, float, datetime, str)](value: N) -> N:
    if isinstance(value, str) and "\x00" in value:
        raise ValueError("string values cannot contain NUL characters")
    return value


def _reject_nul_values[N: (int, float, datetime, str)](values: list[N]) -> list[N]:
    for value in values:
        _reject_nul(value)
    return values


class Equal[N: (bool, int, float, datetime, str)](CoreEqual[N]):
    """Field equals a scalar value."""

    _validate_value = field_validator("value")(_reject_nul)


class In[N: (bool, int, float, datetime, str)](CoreIn[N]):
    """Field is one of a set of values."""

    _validate_values = field_validator("values")(_reject_nul_values)


class Contains[N: (int, float, datetime, str)](CoreFilter, frozen=True):
    """The array field contains any or all of the supplied values."""

    type: Literal["contains"] = "contains"
    field: str
    values: list[N] = Field(min_length=1)
    mode: Literal["any", "all"]

    @field_validator("values", mode="before")
    @classmethod
    def _reject_booleans(cls, values: object) -> object:
        if isinstance(values, (list, tuple, set, frozenset)) and any(isinstance(value, bool) for value in values):
            raise ValueError("contains does not accept boolean values")
        return values

    _validate_values = field_validator("values")(_reject_nul_values)


Filter = Annotated[
    # Leaf filters first: Speakeasy docs-md builds the docs' sample request from
    # the first member with no recursion guard, so And first recurses forever
    # through And.matches. The discriminator picks the member, so order is free.
    Union[
        Equal,
        In,
        Contains,
        Range,
        And,
        Or,
        Not,
    ],
    Field(discriminator="type"),
    union_guard("filter", And, Or, Not, Contains, Equal, Range, In),
]
"""The closed filter union accepted by the Mistral Search Index backend."""

# ``"Filter"`` would resolve to the core ABC; bind the distinct forward ref
# to this module's closed union after it is defined.
_MistralSearchIndexFilter = Filter
And.model_rebuild()
Or.model_rebuild()
Not.model_rebuild()
