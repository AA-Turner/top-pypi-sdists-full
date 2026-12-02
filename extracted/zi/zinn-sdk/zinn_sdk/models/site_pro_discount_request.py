from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_pro_discount_request_action import SiteProDiscountRequestAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteProDiscountRequest")


@_attrs_define
class SiteProDiscountRequest:
    """
    Attributes:
        plugin (str): The free plugin whose upgrade card is asking. Example: tranzly.
        action (SiteProDiscountRequestAction | Unset):  Default: SiteProDiscountRequestAction.STATUS.
        locale (str | Unset):  Example: de_DE.
    """

    plugin: str
    action: SiteProDiscountRequestAction | Unset = SiteProDiscountRequestAction.STATUS
    locale: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plugin = self.plugin

        action: str | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.value

        locale = self.locale

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plugin": plugin,
            }
        )
        if action is not UNSET:
            field_dict["action"] = action
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plugin = d.pop("plugin")

        _action = d.pop("action", UNSET)
        action: SiteProDiscountRequestAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = SiteProDiscountRequestAction(_action)

        locale = d.pop("locale", UNSET)

        site_pro_discount_request = cls(
            plugin=plugin,
            action=action,
            locale=locale,
        )

        return site_pro_discount_request
