from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_loyalty_bonus_row_plan import SeoLoyaltyBonusRowPlan
from ..models.seo_loyalty_bonus_row_state import SeoLoyaltyBonusRowState

T = TypeVar("T", bound="SeoLoyaltyBonusRow")


@_attrs_define
class SeoLoyaltyBonusRow:
    """
    Attributes:
        brand_id (UUID):
        brand_name (str):
        plan (SeoLoyaltyBonusRowPlan):
        state (SeoLoyaltyBonusRowState):
        eligible_at (datetime.datetime):
        pack_id (None | UUID):
        issued_at (datetime.datetime | None):
        directories (int | None):
    """

    brand_id: UUID
    brand_name: str
    plan: SeoLoyaltyBonusRowPlan
    state: SeoLoyaltyBonusRowState
    eligible_at: datetime.datetime
    pack_id: None | UUID
    issued_at: datetime.datetime | None
    directories: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand_id = str(self.brand_id)

        brand_name = self.brand_name

        plan = self.plan.value

        state = self.state.value

        eligible_at = self.eligible_at.isoformat()

        pack_id: None | str
        if isinstance(self.pack_id, UUID):
            pack_id = str(self.pack_id)
        else:
            pack_id = self.pack_id

        issued_at: None | str
        if isinstance(self.issued_at, datetime.datetime):
            issued_at = self.issued_at.isoformat()
        else:
            issued_at = self.issued_at

        directories: int | None
        directories = self.directories

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand_id": brand_id,
                "brand_name": brand_name,
                "plan": plan,
                "state": state,
                "eligible_at": eligible_at,
                "pack_id": pack_id,
                "issued_at": issued_at,
                "directories": directories,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brand_id = UUID(d.pop("brand_id"))

        brand_name = d.pop("brand_name")

        plan = SeoLoyaltyBonusRowPlan(d.pop("plan"))

        state = SeoLoyaltyBonusRowState(d.pop("state"))

        eligible_at = datetime.datetime.fromisoformat(d.pop("eligible_at"))

        def _parse_pack_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pack_id_type_0 = UUID(data)

                return pack_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        pack_id = _parse_pack_id(d.pop("pack_id"))

        def _parse_issued_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                issued_at_type_0 = datetime.datetime.fromisoformat(data)

                return issued_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        issued_at = _parse_issued_at(d.pop("issued_at"))

        def _parse_directories(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        directories = _parse_directories(d.pop("directories"))

        seo_loyalty_bonus_row = cls(
            brand_id=brand_id,
            brand_name=brand_name,
            plan=plan,
            state=state,
            eligible_at=eligible_at,
            pack_id=pack_id,
            issued_at=issued_at,
            directories=directories,
        )

        seo_loyalty_bonus_row.additional_properties = d
        return seo_loyalty_bonus_row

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
