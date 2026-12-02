from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_marketplace_deal_desk_case_body_stage import UpdateMarketplaceDealDeskCaseBodyStage
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateMarketplaceDealDeskCaseBody")


@_attrs_define
class UpdateMarketplaceDealDeskCaseBody:
    """
    Attributes:
        stage (UpdateMarketplaceDealDeskCaseBodyStage | Unset):
        assigned_user_id (None | str | Unset):
    """

    stage: UpdateMarketplaceDealDeskCaseBodyStage | Unset = UNSET
    assigned_user_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stage: str | Unset = UNSET
        if not isinstance(self.stage, Unset):
            stage = self.stage.value

        assigned_user_id: None | str | Unset
        if isinstance(self.assigned_user_id, Unset):
            assigned_user_id = UNSET
        else:
            assigned_user_id = self.assigned_user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if stage is not UNSET:
            field_dict["stage"] = stage
        if assigned_user_id is not UNSET:
            field_dict["assigned_user_id"] = assigned_user_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _stage = d.pop("stage", UNSET)
        stage: UpdateMarketplaceDealDeskCaseBodyStage | Unset
        if isinstance(_stage, Unset):
            stage = UNSET
        else:
            stage = UpdateMarketplaceDealDeskCaseBodyStage(_stage)

        def _parse_assigned_user_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        assigned_user_id = _parse_assigned_user_id(d.pop("assigned_user_id", UNSET))

        update_marketplace_deal_desk_case_body = cls(
            stage=stage,
            assigned_user_id=assigned_user_id,
        )

        update_marketplace_deal_desk_case_body.additional_properties = d
        return update_marketplace_deal_desk_case_body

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
