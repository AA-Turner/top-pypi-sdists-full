from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.store_people_synced_rejected_item import StorePeopleSyncedRejectedItem


T = TypeVar("T", bound="StorePeopleSynced")


@_attrs_define
class StorePeopleSynced:
    """
    Attributes:
        upserted (int):
        created (int):
        deleted (int):
        suppressed (int): Upserted people whose contact is suppressed.
        soft_opt_in (int): E-mail soft opt-ins written by this batch.
        limit_reached (bool):
        rejected (list[StorePeopleSyncedRejectedItem]):
    """

    upserted: int
    created: int
    deleted: int
    suppressed: int
    soft_opt_in: int
    limit_reached: bool
    rejected: list[StorePeopleSyncedRejectedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        upserted = self.upserted

        created = self.created

        deleted = self.deleted

        suppressed = self.suppressed

        soft_opt_in = self.soft_opt_in

        limit_reached = self.limit_reached

        rejected = []
        for rejected_item_data in self.rejected:
            rejected_item = rejected_item_data.to_dict()
            rejected.append(rejected_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "upserted": upserted,
                "created": created,
                "deleted": deleted,
                "suppressed": suppressed,
                "soft_opt_in": soft_opt_in,
                "limit_reached": limit_reached,
                "rejected": rejected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_people_synced_rejected_item import StorePeopleSyncedRejectedItem  # noqa: PLC0415

        d = dict(src_dict)
        upserted = d.pop("upserted")

        created = d.pop("created")

        deleted = d.pop("deleted")

        suppressed = d.pop("suppressed")

        soft_opt_in = d.pop("soft_opt_in")

        limit_reached = d.pop("limit_reached")

        rejected = []
        _rejected = d.pop("rejected")
        for rejected_item_data in _rejected:
            rejected_item = StorePeopleSyncedRejectedItem.from_dict(rejected_item_data)

            rejected.append(rejected_item)

        store_people_synced = cls(
            upserted=upserted,
            created=created,
            deleted=deleted,
            suppressed=suppressed,
            soft_opt_in=soft_opt_in,
            limit_reached=limit_reached,
            rejected=rejected,
        )

        store_people_synced.additional_properties = d
        return store_people_synced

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
