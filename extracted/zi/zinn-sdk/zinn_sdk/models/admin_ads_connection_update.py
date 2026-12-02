from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ads_connection_update_status import AdminAdsConnectionUpdateStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_ads_connection_update_modes import AdminAdsConnectionUpdateModes


T = TypeVar("T", bound="AdminAdsConnectionUpdate")


@_attrs_define
class AdminAdsConnectionUpdate:
    """A refused setting is named in its own words (VERIFY-OFFERFIT): each field's `422` code is the one whose copy names
    that setting (`badOfferProfile`, `badPacingSetting`, `badCtaWords`, …); only the new-country fields keep `badLimit`.

        Attributes:
            label (str | Unset):
            status (AdminAdsConnectionUpdateStatus | Unset):
            modes (AdminAdsConnectionUpdateModes | Unset):
            daily_ceiling_minor (int | None | Unset):
            monthly_ceiling_minor (int | None | Unset):
            ceiling_currency (str | Unset):
    """

    label: str | Unset = UNSET
    status: AdminAdsConnectionUpdateStatus | Unset = UNSET
    modes: AdminAdsConnectionUpdateModes | Unset = UNSET
    daily_ceiling_minor: int | None | Unset = UNSET
    monthly_ceiling_minor: int | None | Unset = UNSET
    ceiling_currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        modes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.modes, Unset):
            modes = self.modes.to_dict()

        daily_ceiling_minor: int | None | Unset
        if isinstance(self.daily_ceiling_minor, Unset):
            daily_ceiling_minor = UNSET
        else:
            daily_ceiling_minor = self.daily_ceiling_minor

        monthly_ceiling_minor: int | None | Unset
        if isinstance(self.monthly_ceiling_minor, Unset):
            monthly_ceiling_minor = UNSET
        else:
            monthly_ceiling_minor = self.monthly_ceiling_minor

        ceiling_currency = self.ceiling_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if label is not UNSET:
            field_dict["label"] = label
        if status is not UNSET:
            field_dict["status"] = status
        if modes is not UNSET:
            field_dict["modes"] = modes
        if daily_ceiling_minor is not UNSET:
            field_dict["daily_ceiling_minor"] = daily_ceiling_minor
        if monthly_ceiling_minor is not UNSET:
            field_dict["monthly_ceiling_minor"] = monthly_ceiling_minor
        if ceiling_currency is not UNSET:
            field_dict["ceiling_currency"] = ceiling_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ads_connection_update_modes import AdminAdsConnectionUpdateModes  # noqa: PLC0415

        d = dict(src_dict)
        label = d.pop("label", UNSET)

        _status = d.pop("status", UNSET)
        status: AdminAdsConnectionUpdateStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = AdminAdsConnectionUpdateStatus(_status)

        _modes = d.pop("modes", UNSET)
        modes: AdminAdsConnectionUpdateModes | Unset
        if isinstance(_modes, Unset):
            modes = UNSET
        else:
            modes = AdminAdsConnectionUpdateModes.from_dict(_modes)

        def _parse_daily_ceiling_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        daily_ceiling_minor = _parse_daily_ceiling_minor(d.pop("daily_ceiling_minor", UNSET))

        def _parse_monthly_ceiling_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        monthly_ceiling_minor = _parse_monthly_ceiling_minor(d.pop("monthly_ceiling_minor", UNSET))

        ceiling_currency = d.pop("ceiling_currency", UNSET)

        admin_ads_connection_update = cls(
            label=label,
            status=status,
            modes=modes,
            daily_ceiling_minor=daily_ceiling_minor,
            monthly_ceiling_minor=monthly_ceiling_minor,
            ceiling_currency=ceiling_currency,
        )

        admin_ads_connection_update.additional_properties = d
        return admin_ads_connection_update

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
