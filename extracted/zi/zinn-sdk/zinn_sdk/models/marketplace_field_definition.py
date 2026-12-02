from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_field_kind import MarketplaceFieldKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_field_option import MarketplaceFieldOption


T = TypeVar("T", bound="MarketplaceFieldDefinition")


@_attrs_define
class MarketplaceFieldDefinition:
    """
    Attributes:
        key (str): Permanent. It is the stable half of the translation reference, the key every listing's values are
            addressed by, and what a facet query names — renaming it orphans all three silently. Capped at 40 characters so
            a legal key can never produce a translation reference the i18n tables cannot store.
        kind (MarketplaceFieldKind): What a field holds, and therefore how every surface treats it.

            ⛔ Adding a member is a spec change, not a local one: the public renderer switches over this union with
            `assertNever`, so a new kind the frontend has no control for fails the `typescript` job rather than rendering a
            blank box. That is the intended cost.
        label (str):
        help_ (str | Unset):
        unit (str | Unset): Rendered after the value — `DA`, `/mo`, `words`.
        required (bool | Unset):
        facet (bool | Unset): Whether buyers can filter on it. Only numeric, money, yes/no and choice fields may. Free
            text and links have one value per listing, so a filter built on them offers every listing its own option and
            matches nothing else. A per-package field and a private field are both refused too — the first has no single
            value to match on, the second would be published by its own filter list.
        public (bool | Unset): Defaults true, except for `domain`, `url` and `file`, which default **closed** — docs/83
            §3's whole argument is that the domain is what the buyer is paying to learn.
        per_package (bool | Unset):
        material (bool | Unset): Whether editing this field on a LIVE listing sends it back for review (docs/78 §4.3). ⛔
            Defaults **true**, and the direction is the security property: if the default were "cosmetic", the evasion
            writes itself — submit a clean listing, get it approved, then edit the description to whatever the content
            policy would have refused. Marking a field cosmetic is an explicit act by the operator who added it.
        deprecated (bool | Unset): Hidden on the authoring form, still rendered on listings that already carry it. This
            is what replaces deleting a field.
        min_ (None | str | Unset):
        max_ (None | str | Unset):
        options (list[MarketplaceFieldOption] | Unset):
    """

    key: str
    kind: MarketplaceFieldKind
    label: str
    help_: str | Unset = UNSET
    unit: str | Unset = UNSET
    required: bool | Unset = UNSET
    facet: bool | Unset = UNSET
    public: bool | Unset = UNSET
    per_package: bool | Unset = UNSET
    material: bool | Unset = UNSET
    deprecated: bool | Unset = UNSET
    min_: None | str | Unset = UNSET
    max_: None | str | Unset = UNSET
    options: list[MarketplaceFieldOption] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        kind = self.kind.value

        label = self.label

        help_ = self.help_

        unit = self.unit

        required = self.required

        facet = self.facet

        public = self.public

        per_package = self.per_package

        material = self.material

        deprecated = self.deprecated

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
                "kind": kind,
                "label": label,
            }
        )
        if help_ is not UNSET:
            field_dict["help"] = help_
        if unit is not UNSET:
            field_dict["unit"] = unit
        if required is not UNSET:
            field_dict["required"] = required
        if facet is not UNSET:
            field_dict["facet"] = facet
        if public is not UNSET:
            field_dict["public"] = public
        if per_package is not UNSET:
            field_dict["per_package"] = per_package
        if material is not UNSET:
            field_dict["material"] = material
        if deprecated is not UNSET:
            field_dict["deprecated"] = deprecated
        if min_ is not UNSET:
            field_dict["min"] = min_
        if max_ is not UNSET:
            field_dict["max"] = max_
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_field_option import MarketplaceFieldOption  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        kind = MarketplaceFieldKind(d.pop("kind"))

        label = d.pop("label")

        help_ = d.pop("help", UNSET)

        unit = d.pop("unit", UNSET)

        required = d.pop("required", UNSET)

        facet = d.pop("facet", UNSET)

        public = d.pop("public", UNSET)

        per_package = d.pop("per_package", UNSET)

        material = d.pop("material", UNSET)

        deprecated = d.pop("deprecated", UNSET)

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
        options: list[MarketplaceFieldOption] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = MarketplaceFieldOption.from_dict(options_item_data)

                options.append(options_item)

        marketplace_field_definition = cls(
            key=key,
            kind=kind,
            label=label,
            help_=help_,
            unit=unit,
            required=required,
            facet=facet,
            public=public,
            per_package=per_package,
            material=material,
            deprecated=deprecated,
            min_=min_,
            max_=max_,
            options=options,
        )

        marketplace_field_definition.additional_properties = d
        return marketplace_field_definition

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
