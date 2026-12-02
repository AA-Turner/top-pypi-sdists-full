from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetComputeSpendCapRequest")


@_attrs_define
class SetComputeSpendCapRequest:
    """
    Attributes:
        monthly_cap_minor (int | None): The new limit in minor units of the billing currency, or `null` to clear it.
        org_id (None | Unset | UUID): Required only when the caller belongs to more than one organisation.
    """

    monthly_cap_minor: int | None
    org_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        monthly_cap_minor: int | None
        monthly_cap_minor = self.monthly_cap_minor

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "monthly_cap_minor": monthly_cap_minor,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_monthly_cap_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_cap_minor = _parse_monthly_cap_minor(d.pop("monthly_cap_minor"))

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        set_compute_spend_cap_request = cls(
            monthly_cap_minor=monthly_cap_minor,
            org_id=org_id,
        )

        return set_compute_spend_cap_request
