from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rename_cancel_accepted_status import RenameCancelAcceptedStatus

T = TypeVar("T", bound="RenameCancelAccepted")


@_attrs_define
class RenameCancelAccepted:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-level
            domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        status (RenameCancelAcceptedStatus): `cancelling` — the waiting change is undoing the new name's zones and will
            end; the site stays on its current address.
    """

    site_id: UUID
    domain: str
    status: RenameCancelAcceptedStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        domain = self.domain

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "domain": domain,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        status = RenameCancelAcceptedStatus(d.pop("status"))

        rename_cancel_accepted = cls(
            site_id=site_id,
            domain=domain,
            status=status,
        )

        rename_cancel_accepted.additional_properties = d
        return rename_cancel_accepted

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
