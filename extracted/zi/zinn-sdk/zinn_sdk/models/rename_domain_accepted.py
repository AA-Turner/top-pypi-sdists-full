from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rename_domain_accepted_status import RenameDomainAcceptedStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.rename_dns_record import RenameDnsRecord


T = TypeVar("T", bound="RenameDomainAccepted")


@_attrs_define
class RenameDomainAccepted:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        new_domain (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-
            level domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        workflow_id (str): The Temporal workflow id running the rename saga (deterministic per site).
        status (RenameDomainAcceptedStatus): `accepted` — the saga started and switches now; `waiting_for_dns` — it
            waits for `dns_record` to be added, then switches on its own; `in_progress` — another change for this site is
            already past its DNS wait and finishes first.
        dns_record (RenameDnsRecord | Unset): The DNS record that makes the new name reach the site.
    """

    site_id: UUID
    new_domain: str
    workflow_id: str
    status: RenameDomainAcceptedStatus
    dns_record: RenameDnsRecord | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        new_domain = self.new_domain

        workflow_id = self.workflow_id

        status = self.status.value

        dns_record: dict[str, Any] | Unset = UNSET
        if not isinstance(self.dns_record, Unset):
            dns_record = self.dns_record.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "new_domain": new_domain,
                "workflow_id": workflow_id,
                "status": status,
            }
        )
        if dns_record is not UNSET:
            field_dict["dns_record"] = dns_record

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.rename_dns_record import RenameDnsRecord  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        new_domain = d.pop("new_domain")

        workflow_id = d.pop("workflow_id")

        status = RenameDomainAcceptedStatus(d.pop("status"))

        _dns_record = d.pop("dns_record", UNSET)
        dns_record: RenameDnsRecord | Unset
        if isinstance(_dns_record, Unset):
            dns_record = UNSET
        else:
            dns_record = RenameDnsRecord.from_dict(_dns_record)

        rename_domain_accepted = cls(
            site_id=site_id,
            new_domain=new_domain,
            workflow_id=workflow_id,
            status=status,
            dns_record=dns_record,
        )

        rename_domain_accepted.additional_properties = d
        return rename_domain_accepted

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
