from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.application_extension import ApplicationExtension


T = TypeVar("T", bound="ApplicationExtensionList")


@_attrs_define
class ApplicationExtensionList:
    """
    Attributes:
        application (str):
        extensions (list[ApplicationExtension]):
        vulnerability_feed (None | str):
        vulnerability_feed_reason (None | str):
        can_update (bool):
    """

    application: str
    extensions: list[ApplicationExtension]
    vulnerability_feed: None | str
    vulnerability_feed_reason: None | str
    can_update: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        application = self.application

        extensions = []
        for extensions_item_data in self.extensions:
            extensions_item = extensions_item_data.to_dict()
            extensions.append(extensions_item)

        vulnerability_feed: None | str
        vulnerability_feed = self.vulnerability_feed

        vulnerability_feed_reason: None | str
        vulnerability_feed_reason = self.vulnerability_feed_reason

        can_update = self.can_update

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "application": application,
                "extensions": extensions,
                "vulnerability_feed": vulnerability_feed,
                "vulnerability_feed_reason": vulnerability_feed_reason,
                "can_update": can_update,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.application_extension import ApplicationExtension  # noqa: PLC0415

        d = dict(src_dict)
        application = d.pop("application")

        extensions = []
        _extensions = d.pop("extensions")
        for extensions_item_data in _extensions:
            extensions_item = ApplicationExtension.from_dict(extensions_item_data)

            extensions.append(extensions_item)

        def _parse_vulnerability_feed(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        vulnerability_feed = _parse_vulnerability_feed(d.pop("vulnerability_feed"))

        def _parse_vulnerability_feed_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        vulnerability_feed_reason = _parse_vulnerability_feed_reason(d.pop("vulnerability_feed_reason"))

        can_update = d.pop("can_update")

        application_extension_list = cls(
            application=application,
            extensions=extensions,
            vulnerability_feed=vulnerability_feed,
            vulnerability_feed_reason=vulnerability_feed_reason,
            can_update=can_update,
        )

        application_extension_list.additional_properties = d
        return application_extension_list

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
