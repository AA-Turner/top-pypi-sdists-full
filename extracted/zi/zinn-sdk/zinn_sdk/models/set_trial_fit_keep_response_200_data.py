from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SetTrialFitKeepResponse200Data")


@_attrs_define
class SetTrialFitKeepResponse200Data:
    """
    Attributes:
        trial_id (UUID):
        keep_site_ids (list[UUID]):
    """

    trial_id: UUID
    keep_site_ids: list[UUID]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_id = str(self.trial_id)

        keep_site_ids = []
        for keep_site_ids_item_data in self.keep_site_ids:
            keep_site_ids_item = str(keep_site_ids_item_data)
            keep_site_ids.append(keep_site_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trial_id": trial_id,
                "keep_site_ids": keep_site_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        trial_id = UUID(d.pop("trial_id"))

        keep_site_ids = []
        _keep_site_ids = d.pop("keep_site_ids")
        for keep_site_ids_item_data in _keep_site_ids:
            keep_site_ids_item = UUID(keep_site_ids_item_data)

            keep_site_ids.append(keep_site_ids_item)

        set_trial_fit_keep_response_200_data = cls(
            trial_id=trial_id,
            keep_site_ids=keep_site_ids,
        )

        set_trial_fit_keep_response_200_data.additional_properties = d
        return set_trial_fit_keep_response_200_data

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
