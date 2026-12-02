from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_plan_write_approval_mode import SyndicationPlanWriteApprovalMode
from ..models.syndication_plan_write_scope import SyndicationPlanWriteScope
from ..models.syndication_plan_write_write_mode import SyndicationPlanWriteWriteMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SyndicationPlanWrite")


@_attrs_define
class SyndicationPlanWrite:
    """
    Attributes:
        scope (SyndicationPlanWriteScope):
        post_id (None | Unset | UUID):
        recipe_id (None | Unset | UUID):
        enabled (bool | Unset):  Default: True.
        write_mode (SyndicationPlanWriteWriteMode | Unset):  Default: SyndicationPlanWriteWriteMode.AI_PER_CHANNEL.
        approval_mode (SyndicationPlanWriteApprovalMode | Unset):  Default: SyndicationPlanWriteApprovalMode.HOLD.
        connection_ids (list[UUID] | Unset):
    """

    scope: SyndicationPlanWriteScope
    post_id: None | Unset | UUID = UNSET
    recipe_id: None | Unset | UUID = UNSET
    enabled: bool | Unset = True
    write_mode: SyndicationPlanWriteWriteMode | Unset = SyndicationPlanWriteWriteMode.AI_PER_CHANNEL
    approval_mode: SyndicationPlanWriteApprovalMode | Unset = SyndicationPlanWriteApprovalMode.HOLD
    connection_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scope = self.scope.value

        post_id: None | str | Unset
        if isinstance(self.post_id, Unset):
            post_id = UNSET
        elif isinstance(self.post_id, UUID):
            post_id = str(self.post_id)
        else:
            post_id = self.post_id

        recipe_id: None | str | Unset
        if isinstance(self.recipe_id, Unset):
            recipe_id = UNSET
        elif isinstance(self.recipe_id, UUID):
            recipe_id = str(self.recipe_id)
        else:
            recipe_id = self.recipe_id

        enabled = self.enabled

        write_mode: str | Unset = UNSET
        if not isinstance(self.write_mode, Unset):
            write_mode = self.write_mode.value

        approval_mode: str | Unset = UNSET
        if not isinstance(self.approval_mode, Unset):
            approval_mode = self.approval_mode.value

        connection_ids: list[str] | Unset = UNSET
        if not isinstance(self.connection_ids, Unset):
            connection_ids = []
            for connection_ids_item_data in self.connection_ids:
                connection_ids_item = str(connection_ids_item_data)
                connection_ids.append(connection_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scope": scope,
            }
        )
        if post_id is not UNSET:
            field_dict["post_id"] = post_id
        if recipe_id is not UNSET:
            field_dict["recipe_id"] = recipe_id
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if write_mode is not UNSET:
            field_dict["write_mode"] = write_mode
        if approval_mode is not UNSET:
            field_dict["approval_mode"] = approval_mode
        if connection_ids is not UNSET:
            field_dict["connection_ids"] = connection_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scope = SyndicationPlanWriteScope(d.pop("scope"))

        def _parse_post_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                post_id_type_0 = UUID(data)

                return post_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        post_id = _parse_post_id(d.pop("post_id", UNSET))

        def _parse_recipe_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recipe_id_type_0 = UUID(data)

                return recipe_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        recipe_id = _parse_recipe_id(d.pop("recipe_id", UNSET))

        enabled = d.pop("enabled", UNSET)

        _write_mode = d.pop("write_mode", UNSET)
        write_mode: SyndicationPlanWriteWriteMode | Unset
        if isinstance(_write_mode, Unset):
            write_mode = UNSET
        else:
            write_mode = SyndicationPlanWriteWriteMode(_write_mode)

        _approval_mode = d.pop("approval_mode", UNSET)
        approval_mode: SyndicationPlanWriteApprovalMode | Unset
        if isinstance(_approval_mode, Unset):
            approval_mode = UNSET
        else:
            approval_mode = SyndicationPlanWriteApprovalMode(_approval_mode)

        _connection_ids = d.pop("connection_ids", UNSET)
        connection_ids: list[UUID] | Unset = UNSET
        if _connection_ids is not UNSET:
            connection_ids = []
            for connection_ids_item_data in _connection_ids:
                connection_ids_item = UUID(connection_ids_item_data)

                connection_ids.append(connection_ids_item)

        syndication_plan_write = cls(
            scope=scope,
            post_id=post_id,
            recipe_id=recipe_id,
            enabled=enabled,
            write_mode=write_mode,
            approval_mode=approval_mode,
            connection_ids=connection_ids,
        )

        syndication_plan_write.additional_properties = d
        return syndication_plan_write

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
