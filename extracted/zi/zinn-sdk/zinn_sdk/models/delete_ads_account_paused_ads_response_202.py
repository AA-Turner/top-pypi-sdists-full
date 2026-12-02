from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_change import AdsChange


T = TypeVar("T", bound="DeleteAdsAccountPausedAdsResponse202")


@_attrs_define
class DeleteAdsAccountPausedAdsResponse202:
    """
    Attributes:
        connection_id (UUID):
        count (int):
        started (bool):
        changes (list[AdsChange]):
    """

    connection_id: UUID
    count: int
    started: bool
    changes: list[AdsChange]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        count = self.count

        started = self.started

        changes = []
        for changes_item_data in self.changes:
            changes_item = changes_item_data.to_dict()
            changes.append(changes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "count": count,
                "started": started,
                "changes": changes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_change import AdsChange  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        count = d.pop("count")

        started = d.pop("started")

        changes = []
        _changes = d.pop("changes")
        for changes_item_data in _changes:
            changes_item = AdsChange.from_dict(changes_item_data)

            changes.append(changes_item)

        delete_ads_account_paused_ads_response_202 = cls(
            connection_id=connection_id,
            count=count,
            started=started,
            changes=changes,
        )

        delete_ads_account_paused_ads_response_202.additional_properties = d
        return delete_ads_account_paused_ads_response_202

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
