from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.store_people_batch_soft_opt_in import StorePeopleBatchSoftOptIn
    from ..models.store_person_input import StorePersonInput


T = TypeVar("T", bound="StorePeopleBatch")


@_attrs_define
class StorePeopleBatch:
    """
    Attributes:
        people (list[StorePersonInput]):
        soft_opt_in (StorePeopleBatchSoftOptIn | Unset): Present only when the store switched the e-mail soft opt-in on.
            The opt-out it gave at collection, in full (at least 20 characters), kept as evidence.
    """

    people: list[StorePersonInput]
    soft_opt_in: StorePeopleBatchSoftOptIn | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        people = []
        for people_item_data in self.people:
            people_item = people_item_data.to_dict()
            people.append(people_item)

        soft_opt_in: dict[str, Any] | Unset = UNSET
        if not isinstance(self.soft_opt_in, Unset):
            soft_opt_in = self.soft_opt_in.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "people": people,
            }
        )
        if soft_opt_in is not UNSET:
            field_dict["soft_opt_in"] = soft_opt_in

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_people_batch_soft_opt_in import StorePeopleBatchSoftOptIn  # noqa: PLC0415
        from ..models.store_person_input import StorePersonInput  # noqa: PLC0415

        d = dict(src_dict)
        people = []
        _people = d.pop("people")
        for people_item_data in _people:
            people_item = StorePersonInput.from_dict(people_item_data)

            people.append(people_item)

        _soft_opt_in = d.pop("soft_opt_in", UNSET)
        soft_opt_in: StorePeopleBatchSoftOptIn | Unset
        if isinstance(_soft_opt_in, Unset):
            soft_opt_in = UNSET
        else:
            soft_opt_in = StorePeopleBatchSoftOptIn.from_dict(_soft_opt_in)

        store_people_batch = cls(
            people=people,
            soft_opt_in=soft_opt_in,
        )

        store_people_batch.additional_properties = d
        return store_people_batch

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
