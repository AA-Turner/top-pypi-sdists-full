from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.first_run_item import FirstRunItem


T = TypeVar("T", bound="FirstRunList")


@_attrs_define
class FirstRunList:
    """
    Attributes:
        data (list[FirstRunItem]):
        all_done (bool): Every held product has reached its first success moment.
        reminders (bool): Whether the Overview home card and the trial reminder banner may show (BRIEF 28 switch).
        reddit_lead_conversion_id (None | str | Unset): REDDIT-PIXEL. The SHA-256 hex of `activation:<org id>` (64
            lower-case hex) once this organisation SIGNED UP for a trial or a $0 plan and the server sent, is sending or
            will send its Reddit Lead (owner ruling 2026-12-14: Lead = sign-up), else null. The server's Conversions API
            Lead carries this same value as `conversion_id`, and the browser fires the house pixel's Lead with exactly this
            `conversionId` (the pixel passes a 64-hex id through unhashed), so Reddit counts the two copies once.
    """

    data: list[FirstRunItem]
    all_done: bool
    reminders: bool
    reddit_lead_conversion_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        all_done = self.all_done

        reminders = self.reminders

        reddit_lead_conversion_id: None | str | Unset
        if isinstance(self.reddit_lead_conversion_id, Unset):
            reddit_lead_conversion_id = UNSET
        else:
            reddit_lead_conversion_id = self.reddit_lead_conversion_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "all_done": all_done,
                "reminders": reminders,
            }
        )
        if reddit_lead_conversion_id is not UNSET:
            field_dict["reddit_lead_conversion_id"] = reddit_lead_conversion_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.first_run_item import FirstRunItem  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = FirstRunItem.from_dict(data_item_data)

            data.append(data_item)

        all_done = d.pop("all_done")

        reminders = d.pop("reminders")

        def _parse_reddit_lead_conversion_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        reddit_lead_conversion_id = _parse_reddit_lead_conversion_id(d.pop("reddit_lead_conversion_id", UNSET))

        first_run_list = cls(
            data=data,
            all_done=all_done,
            reminders=reminders,
            reddit_lead_conversion_id=reddit_lead_conversion_id,
        )

        first_run_list.additional_properties = d
        return first_run_list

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
