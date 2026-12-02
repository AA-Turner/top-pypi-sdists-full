from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerDefaultPackageWrite")


@_attrs_define
class ResellerDefaultPackageWrite:
    """
    Attributes:
        plan_version_id (None | UUID): One of the GET's `choices`, or null to clear the default.
    """

    plan_version_id: None | UUID

    def to_dict(self) -> dict[str, Any]:
        plan_version_id: None | str
        if isinstance(self.plan_version_id, UUID):
            plan_version_id = str(self.plan_version_id)
        else:
            plan_version_id = self.plan_version_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_version_id": plan_version_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_plan_version_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                plan_version_id_type_0 = UUID(data)

                return plan_version_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        plan_version_id = _parse_plan_version_id(d.pop("plan_version_id"))

        reseller_default_package_write = cls(
            plan_version_id=plan_version_id,
        )

        return reseller_default_package_write
