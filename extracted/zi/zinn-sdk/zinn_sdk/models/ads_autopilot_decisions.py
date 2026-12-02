from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_autopilot_decisions_held_back_item import AdsAutopilotDecisionsHeldBackItem


T = TypeVar("T", bound="AdsAutopilotDecisions")


@_attrs_define
class AdsAutopilotDecisions:
    """The organisation's autopilot decisions (za-166, docs/1006 §77).

    Attributes:
        pinned_campaigns (list[str]):
        held_campaigns (list[str]):
        protected_keywords (list[str]):
        held_back (list[AdsAutopilotDecisionsHeldBackItem]): The latest automatic changes these decisions held back,
            newest first (at most 50 shown).
        held_back_total (int):
        updated_by (str | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    pinned_campaigns: list[str]
    held_campaigns: list[str]
    protected_keywords: list[str]
    held_back: list[AdsAutopilotDecisionsHeldBackItem]
    held_back_total: int
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pinned_campaigns = self.pinned_campaigns

        held_campaigns = self.held_campaigns

        protected_keywords = self.protected_keywords

        held_back = []
        for held_back_item_data in self.held_back:
            held_back_item = held_back_item_data.to_dict()
            held_back.append(held_back_item)

        held_back_total = self.held_back_total

        updated_by = self.updated_by

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pinned_campaigns": pinned_campaigns,
                "held_campaigns": held_campaigns,
                "protected_keywords": protected_keywords,
                "held_back": held_back,
                "held_back_total": held_back_total,
            }
        )
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_autopilot_decisions_held_back_item import AdsAutopilotDecisionsHeldBackItem  # noqa: PLC0415

        d = dict(src_dict)
        pinned_campaigns = cast(list[str], d.pop("pinned_campaigns"))

        held_campaigns = cast(list[str], d.pop("held_campaigns"))

        protected_keywords = cast(list[str], d.pop("protected_keywords"))

        held_back = []
        _held_back = d.pop("held_back")
        for held_back_item_data in _held_back:
            held_back_item = AdsAutopilotDecisionsHeldBackItem.from_dict(held_back_item_data)

            held_back.append(held_back_item)

        held_back_total = d.pop("held_back_total")

        updated_by = d.pop("updated_by", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        ads_autopilot_decisions = cls(
            pinned_campaigns=pinned_campaigns,
            held_campaigns=held_campaigns,
            protected_keywords=protected_keywords,
            held_back=held_back,
            held_back_total=held_back_total,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        ads_autopilot_decisions.additional_properties = d
        return ads_autopilot_decisions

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
