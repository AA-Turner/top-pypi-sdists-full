from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_plan_option_blocked_detail_additional_property import (
        SitePlanOptionBlockedDetailAdditionalProperty,
    )


T = TypeVar("T", bound="SitePlanOptionBlockedDetail")


@_attrs_define
class SitePlanOptionBlockedDetail:
    """The numbers behind `usage_exceeds` **and** `account_over_limit`, keyed by the limit's identifier, each with `in_use`
    and `allowed`. Empty for every other reason. It exists so the screen can say *which* limit and by how much, rather
    than "you are using too much".

    ⛔ For an account-wide limit that is **per-site** (`disk_gb`, `mysql_databases`, `ftp_users`, `subdomains` are pushed
    to each package, so several sites can breach the same limit at once) the entry carries the **worst** breach rather
    than an arbitrary one, so two identical requests do not report different numbers depending on row order. The refusal
    from `changeSitePlan` names every breached site.

    """

    additional_properties: dict[str, SitePlanOptionBlockedDetailAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_plan_option_blocked_detail_additional_property import (
            SitePlanOptionBlockedDetailAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        site_plan_option_blocked_detail = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = SitePlanOptionBlockedDetailAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        site_plan_option_blocked_detail.additional_properties = additional_properties
        return site_plan_option_blocked_detail

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> SitePlanOptionBlockedDetailAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: SitePlanOptionBlockedDetailAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
