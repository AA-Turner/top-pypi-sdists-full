from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_verification_sanctions_result import AdminVerificationSanctionsResult
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVerificationSanctions")


@_attrs_define
class AdminVerificationSanctions:
    """The manual UK/EU/OFAC screen and its date (docs/82 §7a). ⛔ Staff-only — it appears on no seller-facing payload,
    because telling someone they are a possible match is tipping-off. `not_screened` is a hard payout block, not a
    neutral default: an unrecorded check cannot be shown to anyone later.

        Attributes:
            result (AdminVerificationSanctionsResult):
            checked_by (str):
            note (str):
            checked_at (datetime.datetime | None | Unset):
    """

    result: AdminVerificationSanctionsResult
    checked_by: str
    note: str
    checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        result = self.result.value

        checked_by = self.checked_by

        note = self.note

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "result": result,
                "checked_by": checked_by,
                "note": note,
            }
        )
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        result = AdminVerificationSanctionsResult(d.pop("result"))

        checked_by = d.pop("checked_by")

        note = d.pop("note")

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        admin_verification_sanctions = cls(
            result=result,
            checked_by=checked_by,
            note=note,
            checked_at=checked_at,
        )

        admin_verification_sanctions.additional_properties = d
        return admin_verification_sanctions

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
