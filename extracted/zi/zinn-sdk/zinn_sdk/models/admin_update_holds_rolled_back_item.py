from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_update_attempt_outcome import PluginUpdateAttemptOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminUpdateHoldsRolledBackItem")


@_attrs_define
class AdminUpdateHoldsRolledBackItem:
    """
    Attributes:
        id (UUID):
        plugin (str):
        from_version (str):
        to_version (str):
        outcome (PluginUpdateAttemptOutcome):
        created_at (datetime.datetime):
        detail (str | Unset):
        door (str | Unset):
        domain (str | Unset):
        site_id (str | Unset):
    """

    id: UUID
    plugin: str
    from_version: str
    to_version: str
    outcome: PluginUpdateAttemptOutcome
    created_at: datetime.datetime
    detail: str | Unset = UNSET
    door: str | Unset = UNSET
    domain: str | Unset = UNSET
    site_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        plugin = self.plugin

        from_version = self.from_version

        to_version = self.to_version

        outcome = self.outcome.value

        created_at = self.created_at.isoformat()

        detail = self.detail

        door = self.door

        domain = self.domain

        site_id = self.site_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "plugin": plugin,
                "from_version": from_version,
                "to_version": to_version,
                "outcome": outcome,
                "created_at": created_at,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if door is not UNSET:
            field_dict["door"] = door
        if domain is not UNSET:
            field_dict["domain"] = domain
        if site_id is not UNSET:
            field_dict["site_id"] = site_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        plugin = d.pop("plugin")

        from_version = d.pop("from_version")

        to_version = d.pop("to_version")

        outcome = PluginUpdateAttemptOutcome(d.pop("outcome"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        detail = d.pop("detail", UNSET)

        door = d.pop("door", UNSET)

        domain = d.pop("domain", UNSET)

        site_id = d.pop("site_id", UNSET)

        admin_update_holds_rolled_back_item = cls(
            id=id,
            plugin=plugin,
            from_version=from_version,
            to_version=to_version,
            outcome=outcome,
            created_at=created_at,
            detail=detail,
            door=door,
            domain=domain,
            site_id=site_id,
        )

        admin_update_holds_rolled_back_item.additional_properties = d
        return admin_update_holds_rolled_back_item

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
