from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_application_reinstall_mode import SiteApplicationReinstallMode
from ..models.site_application_reinstall_modes_item_reason_type_1 import SiteApplicationReinstallModesItemReasonType1
from ..models.site_application_reinstall_modes_item_reason_type_2_type_1 import (
    SiteApplicationReinstallModesItemReasonType2Type1,
)
from ..models.site_application_reinstall_modes_item_reason_type_3_type_1 import (
    SiteApplicationReinstallModesItemReasonType3Type1,
)

T = TypeVar("T", bound="SiteApplicationReinstallModesItem")


@_attrs_define
class SiteApplicationReinstallModesItem:
    """
    Attributes:
        mode (SiteApplicationReinstallMode): `keep_database` — fresh files reconnected to the existing tables; `fresh` —
            files, data directory and tables cleared and the application installed from nothing. Both back the database and
            files up first.
        available (bool):
        reason (None | SiteApplicationReinstallModesItemReasonType1 | SiteApplicationReinstallModesItemReasonType2Type1
            | SiteApplicationReinstallModesItemReasonType3Type1):
    """

    mode: SiteApplicationReinstallMode
    available: bool
    reason: (
        None
        | SiteApplicationReinstallModesItemReasonType1
        | SiteApplicationReinstallModesItemReasonType2Type1
        | SiteApplicationReinstallModesItemReasonType3Type1
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        available = self.available

        reason: None | str
        if isinstance(self.reason, SiteApplicationReinstallModesItemReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, SiteApplicationReinstallModesItemReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, SiteApplicationReinstallModesItemReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "available": available,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = SiteApplicationReinstallMode(d.pop("mode"))

        available = d.pop("available")

        def _parse_reason(
            data: object,
        ) -> (
            None
            | SiteApplicationReinstallModesItemReasonType1
            | SiteApplicationReinstallModesItemReasonType2Type1
            | SiteApplicationReinstallModesItemReasonType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = SiteApplicationReinstallModesItemReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = SiteApplicationReinstallModesItemReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = SiteApplicationReinstallModesItemReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteApplicationReinstallModesItemReasonType1
                | SiteApplicationReinstallModesItemReasonType2Type1
                | SiteApplicationReinstallModesItemReasonType3Type1,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        site_application_reinstall_modes_item = cls(
            mode=mode,
            available=available,
            reason=reason,
        )

        site_application_reinstall_modes_item.additional_properties = d
        return site_application_reinstall_modes_item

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
