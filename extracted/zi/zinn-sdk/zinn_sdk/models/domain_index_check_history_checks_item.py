from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_index_check_history_checks_item_state import DomainIndexCheckHistoryChecksItemState
from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainIndexCheckHistoryChecksItem")


@_attrs_define
class DomainIndexCheckHistoryChecksItem:
    """
    Attributes:
        state (DomainIndexCheckHistoryChecksItemState):
        checked_at (datetime.datetime):
        estimated_indexed_pages (int | None | Unset):
    """

    state: DomainIndexCheckHistoryChecksItemState
    checked_at: datetime.datetime
    estimated_indexed_pages: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        checked_at = self.checked_at.isoformat()

        estimated_indexed_pages: int | None | Unset
        if isinstance(self.estimated_indexed_pages, Unset):
            estimated_indexed_pages = UNSET
        else:
            estimated_indexed_pages = self.estimated_indexed_pages

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "checked_at": checked_at,
            }
        )
        if estimated_indexed_pages is not UNSET:
            field_dict["estimated_indexed_pages"] = estimated_indexed_pages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = DomainIndexCheckHistoryChecksItemState(d.pop("state"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        def _parse_estimated_indexed_pages(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        estimated_indexed_pages = _parse_estimated_indexed_pages(d.pop("estimated_indexed_pages", UNSET))

        domain_index_check_history_checks_item = cls(
            state=state,
            checked_at=checked_at,
            estimated_indexed_pages=estimated_indexed_pages,
        )

        domain_index_check_history_checks_item.additional_properties = d
        return domain_index_check_history_checks_item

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
