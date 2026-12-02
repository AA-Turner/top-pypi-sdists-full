from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_message_catalogue_messages import PublicMessageCatalogueMessages


T = TypeVar("T", bound="PublicMessageCatalogue")


@_attrs_define
class PublicMessageCatalogue:
    """
    Attributes:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        messages (PublicMessageCatalogueMessages): The catalogue, **nested** — `nav.link.pbn` arrives as three levels of
            object, not as a dotted key — because the consumer is `next-intl`, which reads this shape directly. It is the
            same shape as the committed `marketplace-web/messages/<locale>.json`, and it must stay so: the site merges one
            over the other, and a flat response would not fail, it would silently render every string in English.

            Values are always strings; the nesting depth is whatever the key implies. An empty object means the pipeline has
            not produced any `up_to_date` string for this locale yet, which is a normal state and not an error. Example:
            {'nav': {'link': {'pbn': 'Footprint-Free', 'hosting': 'Hosting'}}, 'hero': {'title': 'Jede Art zu hosten'}}.
    """

    locale: str
    messages: PublicMessageCatalogueMessages
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        messages = self.messages.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "messages": messages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_message_catalogue_messages import PublicMessageCatalogueMessages  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        messages = PublicMessageCatalogueMessages.from_dict(d.pop("messages"))

        public_message_catalogue = cls(
            locale=locale,
            messages=messages,
        )

        public_message_catalogue.additional_properties = d
        return public_message_catalogue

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
