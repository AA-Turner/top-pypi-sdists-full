"""Filters for the Retriever query DSL.

A ``Filter`` is a discriminated union of logical combinators
(``And``, ``Or``, ``Not``) and field conditions (``Equal``, ``In``,
``Range``) on a named field. Backends translate it to their own
predicate representation; the types carry no backend-specific logic.

``Filter`` is the ABC root. Each backend defines its own ``Filter`` union
from the concrete filter types it supports (e.g. via
``Annotated[Union[...], Field(discriminator="type")]``).
"""

from __future__ import annotations

import datetime
from abc import ABC
from collections.abc import Mapping
from typing import Annotated, Any, Generic, Literal, TypeVar, Union

from pydantic import BaseModel, BeforeValidator, Field, field_validator, model_validator

FilterT = TypeVar("FilterT", bound="Filter")
"""TypeVar for the filter union a backend accepts on its logical filters."""


class Filter(BaseModel, ABC, frozen=True):
    """Base class for all filter types."""

    type: str
    """Discriminator value. Each subclass narrows this to a ``Literal``."""


class Not(Filter, Generic[FilterT], frozen=True):
    """Negate a filter: rows must not match."""

    type: Literal["not"] = "not"

    match: FilterT


class And(Filter, Generic[FilterT], frozen=True):
    """Conjunction: rows must match every sub-filter."""

    type: Literal["and"] = "and"

    matches: list[FilterT]


class Or(Filter, Generic[FilterT], frozen=True):
    """Disjunction: rows must match at least one sub-filter."""

    type: Literal["or"] = "or"

    matches: list[FilterT]


class Equal[N: (bool, int, float, datetime.datetime, str)](Filter, frozen=True):
    """Field equals a scalar value."""

    type: Literal["equal"] = "equal"

    field: str
    value: N


class In[N: (bool, int, float, datetime.datetime, str)](Filter, frozen=True):
    """Field is one of a set of values."""

    type: Literal["in"] = "in"

    field: str
    values: list[N]


def _is_numeric_string(value: str | bytes | bytearray) -> bool:
    try:
        float(value)
    except ValueError:
        return False
    return True


class Range[N: (int, float, datetime.datetime)](Filter, frozen=True):
    """
    Check that the given field falls in a range.

    Requires at least one operator.
    """

    type: Literal["range"] = "range"

    field: str

    gt: N | None = None
    """Greater than."""

    gte: N | None = None
    """Greater than or equal to."""

    lt: N | None = None
    """Less than."""

    lte: N | None = None
    """Less than or equal to."""

    @field_validator("gt", "gte", "lt", "lte", mode="before")
    @classmethod
    def _reject_coerced_bounds(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("range does not accept boolean bounds")
        if isinstance(value, (str, bytes, bytearray)) and _is_numeric_string(value):
            raise ValueError("range does not accept numeric string bounds")
        return value

    @model_validator(mode="after")
    def validate_bounds(self) -> Range[N]:
        bounds = {op: val for op in ("gt", "gte", "lt", "lte") if (val := getattr(self, op)) is not None}
        if not bounds:
            raise ValueError("range requires at least one of gt, gte, lt, lte")
        # int and float are both numeric and directly comparable in PG, so treat
        # them as one family; any other type mix (e.g. int vs datetime) is rejected.
        families = {"numeric" if isinstance(val, (int, float)) else type(val).__name__ for val in bounds.values()}
        if len(families) > 1:
            raise ValueError(f"range bounds must share one type, got {sorted(families)}")
        zoned = {val.tzinfo is not None for val in bounds.values() if isinstance(val, datetime.datetime)}
        if len(zoned) > 1:
            raise ValueError("range bounds must all have a time zone or none")
        if self.gte is not None and self.gt is not None:
            raise ValueError("cannot set both `gte` and `gt` for the same range filter")
        if self.lte is not None and self.lt is not None:
            raise ValueError("cannot set both `lte` and `lt` for the same range filter")
        lower = self.gte if self.gte is not None else self.gt
        upper = self.lte if self.lte is not None else self.lt
        if lower is not None and upper is not None and lower >= upper:
            raise ValueError(f"range lower bound ({lower}) exceeds or is equal to upper bound ({upper})")
        return self


def union_guard(kind: str, *members: type[BaseModel], module: str | None = None) -> BeforeValidator:
    """Explain a value the ``kind`` union rejects, instead of pydantic's discriminator error.

    Only inputs the union would reject anyway raise here, so validation outcomes,
    the JSON schema and serialization stay unchanged. Messages name classes by
    ``module`` (the public module that exports the union), or by each member's own module.
    """
    by_tag = {member.model_fields["type"].default: member for member in members}
    accepted = ", ".join(f"{member.__name__} (type={tag!r})" for tag, member in by_tag.items())
    home = module or members[0].__module__

    def member_for(tag: Any) -> type[BaseModel] | None:
        try:
            return by_tag.get(tag)
        except TypeError:  # unhashable tag, e.g. a list
            return None

    def check(value: Any) -> Any:
        if isinstance(value, members):
            return value
        if isinstance(value, Mapping):
            tag = value.get("type")
            if member_for(tag) is not None:
                return value
            got = f"type={tag!r}" if "type" in value else "no 'type'"
            raise ValueError(f"a {kind} must be one of {accepted}; got a dict with {got}")
        name = f"{type(value).__module__}.{type(value).__qualname__}"
        use = member_for(getattr(value, "type", None))
        if use is not None:
            raise ValueError(f"use {module or use.__module__}.{use.__name__}, not {name}")
        raise ValueError(f"a {kind} must be one of {accepted} from {home}; got {name}")

    return BeforeValidator(check)


class SearchAnd(And["SearchFilter"], frozen=True):
    """Conjunction, in the filter a store index's search query carries."""


class SearchOr(Or["SearchFilter"], frozen=True):
    """Disjunction, in the filter a store index's search query carries."""


class SearchNot(Not["SearchFilter"], frozen=True):
    """Negation, in the filter a store index's search query carries."""


SearchFilter = Annotated[
    Union[SearchAnd, SearchOr, SearchNot, Equal, In, Range],
    Field(discriminator="type"),
    union_guard("search filter", SearchAnd, SearchOr, SearchNot, Equal, In, Range),
]
"""The filter a :class:`~mistralai.search.toolkit.search.models.BaseSearchQuery` carries.

Fields name a chunk's columns (``chunk_type``, ``source_id``, ``document_id``, ``id``) or, dotted,
a path into its metadata (``metadata.claim.field``). A backend that cannot apply a filter refuses
the query rather than returning unfiltered results.
"""

SearchAnd.model_rebuild()
SearchOr.model_rebuild()
SearchNot.model_rebuild()
