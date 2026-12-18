from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tld_requirement_field_scope import TldRequirementFieldScope
from ..models.tld_requirement_field_type import TldRequirementFieldType

if TYPE_CHECKING:
    from ..models.tld_requirement_field_options_item import TldRequirementFieldOptionsItem


T = TypeVar("T", bound="TldRequirementField")


@_attrs_define
class TldRequirementField:
    """
    Attributes:
        key (str): The name to send in `registry_data`.
        scope (TldRequirementFieldScope): Where the registry records it: on the domain call, as extension data on the
            owner contact, or as the owner's identity data (ID, tax, company or VAT number, birth date).
        type_ (TldRequirementFieldType):
        required (bool):
        when (str): When a `required` field applies: `always`, `individual`, `company` (the registrant is a company when
            `org_name` is filled — the registry's own rule), optionally suffixed `_local` / `_nonlocal`, or `nonlocal`.
        label_en (str): The registry's English label (a fallback).
        options (list[TldRequirementFieldOptionsItem]):
        pattern (str): A full-match regular expression, or empty.
        help_ (str): A curated help key (`domainRegistry.help.<help>`), or empty.
    """

    key: str
    scope: TldRequirementFieldScope
    type_: TldRequirementFieldType
    required: bool
    when: str
    label_en: str
    options: list[TldRequirementFieldOptionsItem]
    pattern: str
    help_: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        scope = self.scope.value

        type_ = self.type_.value

        required = self.required

        when = self.when

        label_en = self.label_en

        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        pattern = self.pattern

        help_ = self.help_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "scope": scope,
                "type": type_,
                "required": required,
                "when": when,
                "label_en": label_en,
                "options": options,
                "pattern": pattern,
                "help": help_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tld_requirement_field_options_item import TldRequirementFieldOptionsItem  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        scope = TldRequirementFieldScope(d.pop("scope"))

        type_ = TldRequirementFieldType(d.pop("type"))

        required = d.pop("required")

        when = d.pop("when")

        label_en = d.pop("label_en")

        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = TldRequirementFieldOptionsItem.from_dict(options_item_data)

            options.append(options_item)

        pattern = d.pop("pattern")

        help_ = d.pop("help")

        tld_requirement_field = cls(
            key=key,
            scope=scope,
            type_=type_,
            required=required,
            when=when,
            label_en=label_en,
            options=options,
            pattern=pattern,
            help_=help_,
        )

        tld_requirement_field.additional_properties = d
        return tld_requirement_field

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
