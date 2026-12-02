from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsControlsBody")


@_attrs_define
class UpdateAdsControlsBody:
    """
    Attributes:
        org_id (UUID | Unset):
        killed (bool | Unset):
        daily_email (bool | Unset):
        report_email (bool | Unset): The weekly return-on-ad-spend e-mail and the monthly growth review (za-08).
    """

    org_id: UUID | Unset = UNSET
    killed: bool | Unset = UNSET
    daily_email: bool | Unset = UNSET
    report_email: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        killed = self.killed

        daily_email = self.daily_email

        report_email = self.report_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if killed is not UNSET:
            field_dict["killed"] = killed
        if daily_email is not UNSET:
            field_dict["daily_email"] = daily_email
        if report_email is not UNSET:
            field_dict["report_email"] = report_email

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        killed = d.pop("killed", UNSET)

        daily_email = d.pop("daily_email", UNSET)

        report_email = d.pop("report_email", UNSET)

        update_ads_controls_body = cls(
            org_id=org_id,
            killed=killed,
            daily_email=daily_email,
            report_email=report_email,
        )

        update_ads_controls_body.additional_properties = d
        return update_ads_controls_body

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
