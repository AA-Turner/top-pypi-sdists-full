from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.user_text_translation import UserTextTranslation


T = TypeVar("T", bound="MarketplaceOrderWorkspaceRequirementsTranslations")


@_attrs_define
class MarketplaceOrderWorkspaceRequirementsTranslations:
    """Class B (`communication`) answers translated into the reader's language (`?locale=`, else the account locale), keyed
    by question. Never contains a `verbatim` question. Empty when the reader shares the brief's language, when reader
    translation is switched off, or when a translation would have altered an anchor or URL quoted inside the answer.

    """

    additional_properties: dict[str, UserTextTranslation] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        d = dict(src_dict)
        marketplace_order_workspace_requirements_translations = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = UserTextTranslation.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        marketplace_order_workspace_requirements_translations.additional_properties = additional_properties
        return marketplace_order_workspace_requirements_translations

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> UserTextTranslation:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: UserTextTranslation) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
