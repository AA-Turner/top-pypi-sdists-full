from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dunning_policy_version import DunningPolicyVersion


T = TypeVar("T", bound="DunningPolicy")


@_attrs_define
class DunningPolicy:
    """A named dunning ladder. Platform reference data — not tenant-scoped.

    Attributes:
        id (UUID):
        code (str):
        name (str):
        is_active (bool):
        version_count (int):
        description (str | Unset):
        active_version (DunningPolicyVersion | None | Unset): The version new runs will climb. `null` is a real state —
            a policy whose versions have all been retired chases nobody, and the screen must be able to say so.
    """

    id: UUID
    code: str
    name: str
    is_active: bool
    version_count: int
    description: str | Unset = UNSET
    active_version: DunningPolicyVersion | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.dunning_policy_version import DunningPolicyVersion  # noqa: PLC0415

        id = str(self.id)

        code = self.code

        name = self.name

        is_active = self.is_active

        version_count = self.version_count

        description = self.description

        active_version: dict[str, Any] | None | Unset
        if isinstance(self.active_version, Unset):
            active_version = UNSET
        elif isinstance(self.active_version, DunningPolicyVersion):
            active_version = self.active_version.to_dict()
        else:
            active_version = self.active_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "name": name,
                "is_active": is_active,
                "version_count": version_count,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if active_version is not UNSET:
            field_dict["active_version"] = active_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dunning_policy_version import DunningPolicyVersion  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        name = d.pop("name")

        is_active = d.pop("is_active")

        version_count = d.pop("version_count")

        description = d.pop("description", UNSET)

        def _parse_active_version(data: object) -> DunningPolicyVersion | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                active_version_type_1 = DunningPolicyVersion.from_dict(data)

                return active_version_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DunningPolicyVersion | None | Unset, data)

        active_version = _parse_active_version(d.pop("active_version", UNSET))

        dunning_policy = cls(
            id=id,
            code=code,
            name=name,
            is_active=is_active,
            version_count=version_count,
            description=description,
            active_version=active_version,
        )

        dunning_policy.additional_properties = d
        return dunning_policy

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
