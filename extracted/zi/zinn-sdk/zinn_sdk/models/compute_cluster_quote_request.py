from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeClusterQuoteRequest")


@_attrs_define
class ComputeClusterQuoteRequest:
    """
    Attributes:
        zone (str):
        plan_code (str):
        worker_count (int):
        org_id (None | Unset | UUID):
    """

    zone: str
    plan_code: str
    worker_count: int
    org_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        plan_code = self.plan_code

        worker_count = self.worker_count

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
                "zone": zone,
                "plan_code": plan_code,
                "worker_count": worker_count,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        plan_code = d.pop("plan_code")

        worker_count = d.pop("worker_count")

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

        compute_cluster_quote_request = cls(
            zone=zone,
            plan_code=plan_code,
            worker_count=worker_count,
            org_id=org_id,
        )

        return compute_cluster_quote_request
