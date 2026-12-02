from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_field_kind import MarketplaceFieldKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_facet_option import MarketplaceFacetOption


T = TypeVar("T", bound="MarketplaceFacet")


@_attrs_define
class MarketplaceFacet:
    """
    Attributes:
        key (str):
        label (str):
        kind (MarketplaceFieldKind): What a field holds, and therefore how every surface treats it.

            ⛔ Adding a member is a spec change, not a local one: the public renderer switches over this union with
            `assertNever`, so a new kind the frontend has no control for fails the `typescript` job rather than rendering a
            blank box. That is the intended cost.
        unit (str):
        declared (int): How many listings in scope actually carry a value for this field.
        of (int): How many listings are in scope at all. ⛔ Rendered WITH `declared` or not at all — "482" alone reads as
            a result count; "482 of 1,930" is the only form that tells a buyer what the filter cannot see.
        measured (bool | Unset): s1006 (Q59). True when Zinn® measures this field (Trust Flow, Domain Rating, the
            Majestic topic) and the seller cannot set it.
        min_ (None | str | Unset):
        max_ (None | str | Unset):
        options (list[MarketplaceFacetOption] | Unset):
    """

    key: str
    label: str
    kind: MarketplaceFieldKind
    unit: str
    declared: int
    of: int
    measured: bool | Unset = UNSET
    min_: None | str | Unset = UNSET
    max_: None | str | Unset = UNSET
    options: list[MarketplaceFacetOption] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        kind = self.kind.value

        unit = self.unit

        declared = self.declared

        of = self.of

        measured = self.measured

        min_: None | str | Unset
        if isinstance(self.min_, Unset):
            min_ = UNSET
        else:
            min_ = self.min_

        max_: None | str | Unset
        if isinstance(self.max_, Unset):
            max_ = UNSET
        else:
            max_ = self.max_

        options: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = []
            for options_item_data in self.options:
                options_item = options_item_data.to_dict()
                options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "kind": kind,
                "unit": unit,
                "declared": declared,
                "of": of,
            }
        )
        if measured is not UNSET:
            field_dict["measured"] = measured
        if min_ is not UNSET:
            field_dict["min"] = min_
        if max_ is not UNSET:
            field_dict["max"] = max_
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_facet_option import MarketplaceFacetOption  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        kind = MarketplaceFieldKind(d.pop("kind"))

        unit = d.pop("unit")

        declared = d.pop("declared")

        of = d.pop("of")

        measured = d.pop("measured", UNSET)

        def _parse_min_(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        min_ = _parse_min_(d.pop("min", UNSET))

        def _parse_max_(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        max_ = _parse_max_(d.pop("max", UNSET))

        _options = d.pop("options", UNSET)
        options: list[MarketplaceFacetOption] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = MarketplaceFacetOption.from_dict(options_item_data)

                options.append(options_item)

        marketplace_facet = cls(
            key=key,
            label=label,
            kind=kind,
            unit=unit,
            declared=declared,
            of=of,
            measured=measured,
            min_=min_,
            max_=max_,
            options=options,
        )

        marketplace_facet.additional_properties = d
        return marketplace_facet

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
