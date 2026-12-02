from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_search_result_retrieval_item import MarketplaceSearchResultRetrievalItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_facet import MarketplaceFacet
    from ..models.marketplace_search_card import MarketplaceSearchCard
    from ..models.marketplace_search_result_marketplace import MarketplaceSearchResultMarketplace


T = TypeVar("T", bound="MarketplaceSearchResult")


@_attrs_define
class MarketplaceSearchResult:
    """
    Attributes:
        marketplace (MarketplaceSearchResultMarketplace):
        results (list[MarketplaceSearchCard]):
        next_cursor (str): Empty when there is no next page. Opaque — never build one by hand.
        total (int):
        total_is_capped (bool): True when there are more than `total` results. The page renders "10,000+"; showing a
            flat "10,000" for a catalogue of two million would be false.
        sort (str):
        sorts (list[str]): The sorts this catalogue offers, served with the data so the storefront is not compiled
            against a copy of the list.
        facets (list[MarketplaceFacet]):
        query (str): What was actually searched for, after the filter language took its bite. Empty when no phrase was
            given.

            ⭐ Differs from what the buyer typed whenever `interpreted` is non-empty: `DR 40-50 finance` searches for
            `finance` and filters on DR. Carried so that "why did this match?" has an answer from outside the process.
        interpreted (list[str]): Human-readable chips for filters INFERRED from the phrase rather than ticked on the
            rail — already in the requested locale.

            ⛔⛔ **Render these.** A search box that silently rewrites a query is the most confusing thing a search box can
            do: the buyer sees a result set that does not match what they typed, cannot tell why, and has no way to undo it.
            An explicitly ticked filter always wins over an inferred one, and when it does the chip is withdrawn rather than
            shown alongside.
        retrieval (list[MarketplaceSearchResultRetrievalItem]): Which retrieval paths actually ran for this request
            (docs/83 §2a, D-W15-9). Empty when no phrase was given, or when the deployment has no retrieval objects.

            ⛔⛔ **Not diagnostics.** "Nothing matched" and "the path that would have matched is switched off here" produce an
            identical empty list and an identical healthy 200. `semantic` is absent when the `vector` extension is
            unavailable or no embeddings provider is configured; `trigram` is skipped for phrases under three characters,
            where a GIN trigram index cannot help.
        canonical_vertical (None | str | Unset): Set when the request used a SUPERSEDED slug — the segment this page
            should 301 to. `null` on the normal path.

            ⛔ A retired slug still RESOLVES rather than 404ing: docs/83 §6 puts real ranking on these URLs and a 404 throws
            away what the old link earned. This field is what lets the storefront redirect instead of quietly serving a non-
            canonical URL — a boolean would leave the page knowing something was wrong and unable to act.
        listing_type (None | str | Unset):
    """

    marketplace: MarketplaceSearchResultMarketplace
    results: list[MarketplaceSearchCard]
    next_cursor: str
    total: int
    total_is_capped: bool
    sort: str
    sorts: list[str]
    facets: list[MarketplaceFacet]
    query: str
    interpreted: list[str]
    retrieval: list[MarketplaceSearchResultRetrievalItem]
    canonical_vertical: None | str | Unset = UNSET
    listing_type: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        marketplace = self.marketplace.to_dict()

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        next_cursor = self.next_cursor

        total = self.total

        total_is_capped = self.total_is_capped

        sort = self.sort

        sorts = self.sorts

        facets = []
        for facets_item_data in self.facets:
            facets_item = facets_item_data.to_dict()
            facets.append(facets_item)

        query = self.query

        interpreted = self.interpreted

        retrieval = []
        for retrieval_item_data in self.retrieval:
            retrieval_item = retrieval_item_data.value
            retrieval.append(retrieval_item)

        canonical_vertical: None | str | Unset
        if isinstance(self.canonical_vertical, Unset):
            canonical_vertical = UNSET
        else:
            canonical_vertical = self.canonical_vertical

        listing_type: None | str | Unset
        if isinstance(self.listing_type, Unset):
            listing_type = UNSET
        else:
            listing_type = self.listing_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "marketplace": marketplace,
                "results": results,
                "next_cursor": next_cursor,
                "total": total,
                "total_is_capped": total_is_capped,
                "sort": sort,
                "sorts": sorts,
                "facets": facets,
                "query": query,
                "interpreted": interpreted,
                "retrieval": retrieval,
            }
        )
        if canonical_vertical is not UNSET:
            field_dict["canonical_vertical"] = canonical_vertical
        if listing_type is not UNSET:
            field_dict["listing_type"] = listing_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_facet import MarketplaceFacet  # noqa: PLC0415
        from ..models.marketplace_search_card import MarketplaceSearchCard  # noqa: PLC0415
        from ..models.marketplace_search_result_marketplace import MarketplaceSearchResultMarketplace  # noqa: PLC0415

        d = dict(src_dict)
        marketplace = MarketplaceSearchResultMarketplace.from_dict(d.pop("marketplace"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = MarketplaceSearchCard.from_dict(results_item_data)

            results.append(results_item)

        next_cursor = d.pop("next_cursor")

        total = d.pop("total")

        total_is_capped = d.pop("total_is_capped")

        sort = d.pop("sort")

        sorts = cast(list[str], d.pop("sorts"))

        facets = []
        _facets = d.pop("facets")
        for facets_item_data in _facets:
            facets_item = MarketplaceFacet.from_dict(facets_item_data)

            facets.append(facets_item)

        query = d.pop("query")

        interpreted = cast(list[str], d.pop("interpreted"))

        retrieval = []
        _retrieval = d.pop("retrieval")
        for retrieval_item_data in _retrieval:
            retrieval_item = MarketplaceSearchResultRetrievalItem(retrieval_item_data)

            retrieval.append(retrieval_item)

        def _parse_canonical_vertical(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        canonical_vertical = _parse_canonical_vertical(d.pop("canonical_vertical", UNSET))

        def _parse_listing_type(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        listing_type = _parse_listing_type(d.pop("listing_type", UNSET))

        marketplace_search_result = cls(
            marketplace=marketplace,
            results=results,
            next_cursor=next_cursor,
            total=total,
            total_is_capped=total_is_capped,
            sort=sort,
            sorts=sorts,
            facets=facets,
            query=query,
            interpreted=interpreted,
            retrieval=retrieval,
            canonical_vertical=canonical_vertical,
            listing_type=listing_type,
        )

        marketplace_search_result.additional_properties = d
        return marketplace_search_result

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
