from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dunning_step import DunningStep


T = TypeVar("T", bound="DunningPolicyVersion")


@_attrs_define
class DunningPolicyVersion:
    """An immutable snapshot of one ladder's rungs.

    Attributes:
        version (int):
        is_active (bool): Whether NEW runs start on this version. Retiring one never rewrites it.
        steps (list[DunningStep]):
        id (None | Unset | UUID): Null only on the reseller surface's synthesised platform-default view, which describes
            rungs that are in force without being the caller's row.
        published_by (str | Unset): The principal that published it, e.g. `user:<id>`. Never client-supplied.
        publish_reason (str | Unset):
        created_at (datetime.datetime | None | Unset):
    """

    version: int
    is_active: bool
    steps: list[DunningStep]
    id: None | Unset | UUID = UNSET
    published_by: str | Unset = UNSET
    publish_reason: str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        is_active = self.is_active

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        id: None | str | Unset
        if isinstance(self.id, Unset):
            id = UNSET
        elif isinstance(self.id, UUID):
            id = str(self.id)
        else:
            id = self.id

        published_by = self.published_by

        publish_reason = self.publish_reason

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "is_active": is_active,
                "steps": steps,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if published_by is not UNSET:
            field_dict["published_by"] = published_by
        if publish_reason is not UNSET:
            field_dict["publish_reason"] = publish_reason
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dunning_step import DunningStep  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        is_active = d.pop("is_active")

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = DunningStep.from_dict(steps_item_data)

            steps.append(steps_item)

        def _parse_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                id_type_0 = UUID(data)

                return id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        id = _parse_id(d.pop("id", UNSET))

        published_by = d.pop("published_by", UNSET)

        publish_reason = d.pop("publish_reason", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        dunning_policy_version = cls(
            version=version,
            is_active=is_active,
            steps=steps,
            id=id,
            published_by=published_by,
            publish_reason=publish_reason,
            created_at=created_at,
        )

        dunning_policy_version.additional_properties = d
        return dunning_policy_version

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
