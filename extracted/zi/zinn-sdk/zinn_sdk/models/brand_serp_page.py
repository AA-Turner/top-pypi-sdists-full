from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.brand_serp_quote import BrandSerpQuote
    from ..models.brand_serp_result import BrandSerpResult
    from ..models.visibility_audit import VisibilityAudit


T = TypeVar("T", bound="BrandSerpPage")


@_attrs_define
class BrandSerpPage:
    """
    Attributes:
        enabled (bool): Brand page 1 is switched on for this domain (it watches `brand_serp` and pays per check from
            Zinn® credits). Before it is, the page carries the quote and no results.
        terms (list[str]): The searches each run checks (the brand, when none are set).
        custom_terms (list[str]):
        max_terms (int):
        quote (BrandSerpQuote): What brand page 1 costs, read from the live per-check Zinn® credit price row — the same
            product the run debits, so the quote is the charge. USD micros (a check is under two cents, which minor units
            cannot express).
        results (list[BrandSerpResult]):
        total (int):
        limit (int):
        offset (int):
        held (bool): Checks are paused for want of Zinn® credit; a top-up resumes them.
        last_run (None | Unset | VisibilityAudit):
    """

    enabled: bool
    terms: list[str]
    custom_terms: list[str]
    max_terms: int
    quote: BrandSerpQuote
    results: list[BrandSerpResult]
    total: int
    limit: int
    offset: int
    held: bool
    last_run: None | Unset | VisibilityAudit = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.visibility_audit import VisibilityAudit  # noqa: PLC0415

        enabled = self.enabled

        terms = self.terms

        custom_terms = self.custom_terms

        max_terms = self.max_terms

        quote = self.quote.to_dict()

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        total = self.total

        limit = self.limit

        offset = self.offset

        held = self.held

        last_run: dict[str, Any] | None | Unset
        if isinstance(self.last_run, Unset):
            last_run = UNSET
        elif isinstance(self.last_run, VisibilityAudit):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "terms": terms,
                "custom_terms": custom_terms,
                "max_terms": max_terms,
                "quote": quote,
                "results": results,
                "total": total,
                "limit": limit,
                "offset": offset,
                "held": held,
            }
        )
        if last_run is not UNSET:
            field_dict["last_run"] = last_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_serp_quote import BrandSerpQuote  # noqa: PLC0415
        from ..models.brand_serp_result import BrandSerpResult  # noqa: PLC0415
        from ..models.visibility_audit import VisibilityAudit  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        terms = cast(list[str], d.pop("terms"))

        custom_terms = cast(list[str], d.pop("custom_terms"))

        max_terms = d.pop("max_terms")

        quote = BrandSerpQuote.from_dict(d.pop("quote"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = BrandSerpResult.from_dict(results_item_data)

            results.append(results_item)

        total = d.pop("total")

        limit = d.pop("limit")

        offset = d.pop("offset")

        held = d.pop("held")

        def _parse_last_run(data: object) -> None | Unset | VisibilityAudit:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_1 = VisibilityAudit.from_dict(data)

                return last_run_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VisibilityAudit, data)

        last_run = _parse_last_run(d.pop("last_run", UNSET))

        brand_serp_page = cls(
            enabled=enabled,
            terms=terms,
            custom_terms=custom_terms,
            max_terms=max_terms,
            quote=quote,
            results=results,
            total=total,
            limit=limit,
            offset=offset,
            held=held,
            last_run=last_run,
        )

        brand_serp_page.additional_properties = d
        return brand_serp_page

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
