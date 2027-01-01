"""Retriever types accepted by the Mistral Search Index backend.

Defines concrete subclasses of the core retriever models bound to the
Mistral Search Index ``Filter`` union, and the closed ``Retriever`` union the
Mistral Search Index server interprets. All Mistral Search Index and search-studio code
imports retriever types from here rather than from the core toolkit modules,
so the Mistral Search Index backend owns its own supported set.
"""

import re
from typing import Annotated, Union

from pydantic import Field, field_validator

from mistralai.search.toolkit.mistral_search_index.filter import (
    And,
    Contains,
    Equal,
    Filter,
    In,
    Not,
    Or,
    Range,
)
from mistralai.search.toolkit.search.filter import union_guard
from mistralai.search.toolkit.search.retriever import (
    CoreKeywordRetriever,
    CoreNearestNeighbourRetriever,
    CoreRRFRetriever,
)

__all__ = [
    "KEYWORD_QUERY_WORD",
    "MAX_KEYWORD_QUERY_TERMS",
    "MAX_RRF_RETRIEVERS",
    "And",
    "Contains",
    "Equal",
    "Filter",
    "In",
    "KeywordRetriever",
    "NearestNeighbourRetriever",
    "Not",
    "Or",
    "Range",
    "RRFRetriever",
    "LeafRetriever",
    "Retriever",
]

MAX_RRF_RETRIEVERS = 4
"""Most child retrievers one ``RRFRetriever`` fuses: each child is a separate ranked scan."""

MAX_KEYWORD_QUERY_TERMS = 20
"""Most words in a ``KeywordRetriever`` query, split on whitespace and punctuation.

Counted before stop-word removal and stemming, so this bounds the request size rather
than the number of terms the backend ends up matching.
"""

KEYWORD_QUERY_WORD = re.compile(r"[^\W_]+")
"""Matches each word in a ``KeywordRetriever`` query, splitting on whitespace and punctuation."""


class KeywordRetriever(CoreKeywordRetriever[Filter]):
    """
    Retrieve document chunks with similar keywords to the given query.

    Uses the default settings for the index on the field.
    """

    query: str = Field(
        description=(
            "The query string from which to match keywords: at most "
            f"{MAX_KEYWORD_QUERY_TERMS} words, punctuation separating words as spaces do."
        )
    )

    @field_validator("query")
    @classmethod
    def _bounded_terms(cls, query: str) -> str:
        if (terms := len(KEYWORD_QUERY_WORD.findall(query))) > MAX_KEYWORD_QUERY_TERMS:
            raise ValueError(
                f"query has {terms} words, at most {MAX_KEYWORD_QUERY_TERMS} are allowed: shorten it, "
                "or use NearestNeighbourRetriever, which has no word limit"
            )
        return query


class NearestNeighbourRetriever(CoreNearestNeighbourRetriever[Filter]):
    """Retrieve document chunks whose embeddings are closest to the query's."""


LeafRetriever = Annotated[
    Union[KeywordRetriever, NearestNeighbourRetriever],
    Field(discriminator="type"),
    union_guard("child retriever of an RRFRetriever", KeywordRetriever, NearestNeighbourRetriever),
]


class RRFRetriever(CoreRRFRetriever[LeafRetriever, Filter]):
    """Fuse child retriever rankings via reciprocal rank fusion."""

    retrievers: list[LeafRetriever] = Field(min_length=1, max_length=MAX_RRF_RETRIEVERS)
    """Child retrievers to combine, at most ``MAX_RRF_RETRIEVERS``. Each must return at
    least ``top_k`` candidates (its own ``top_k`` must be >= this retriever's ``top_k``)."""


Retriever = Annotated[
    Union[KeywordRetriever, NearestNeighbourRetriever, RRFRetriever],
    Field(discriminator="type"),
    union_guard("retriever", KeywordRetriever, NearestNeighbourRetriever, RRFRetriever),
]
"""The closed retriever union accepted by the Mistral Search Index backend."""
