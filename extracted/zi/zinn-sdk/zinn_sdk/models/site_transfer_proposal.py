from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteTransferProposal")


@_attrs_define
class SiteTransferProposal:
    """What a sender is proposing, before they commit to it.

    Attributes:
        target_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        include_domain (bool | Unset): Whether the domain registration, its DNS zone and records, and its mail travel
            with the site. `false` moves the site alone and the receiver points a domain of their own at it. Default: True.
    """

    target_org_id: UUID
    include_domain: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        target_org_id = str(self.target_org_id)

        include_domain = self.include_domain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "target_org_id": target_org_id,
            }
        )
        if include_domain is not UNSET:
            field_dict["include_domain"] = include_domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_org_id = UUID(d.pop("target_org_id"))

        include_domain = d.pop("include_domain", UNSET)

        site_transfer_proposal = cls(
            target_org_id=target_org_id,
            include_domain=include_domain,
        )

        return site_transfer_proposal
