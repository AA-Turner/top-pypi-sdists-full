from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_provisioning_retry_refusal import SiteProvisioningRetryRefusal
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteProvisioningRetry")


@_attrs_define
class SiteProvisioningRetry:
    """The outcome of asking for a failed site to be built again.

    Attributes:
        site_id (UUID):
        status (str): The site's status after the call — `provisioning` on both outcomes. Example: provisioning.
        restarted (bool): `true` when this call moved the row and queued a build; `false` when the site was **already**
            provisioning, which is a success and not a conflict.

            ⛔ Its own field rather than derived from `status`: after a successful retry and after a no-op retry the status
            is the same word, and the two produce different sentences on screen. Example: True.
        refusal (SiteProvisioningRetryRefusal | Unset): Why nothing was restarted, as a machine key: `in_flight` when a
            build is already running (a second press while one is in flight is never a second workflow). `null` when
            `restarted` is `true`.
    """

    site_id: UUID
    status: str
    restarted: bool
    refusal: SiteProvisioningRetryRefusal | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        status = self.status

        restarted = self.restarted

        refusal: str | Unset = UNSET
        if not isinstance(self.refusal, Unset):
            refusal = self.refusal.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "status": status,
                "restarted": restarted,
            }
        )
        if refusal is not UNSET:
            field_dict["refusal"] = refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        status = d.pop("status")

        restarted = d.pop("restarted")

        _refusal = d.pop("refusal", UNSET)
        refusal: SiteProvisioningRetryRefusal | Unset
        if isinstance(_refusal, Unset):
            refusal = UNSET
        else:
            refusal = SiteProvisioningRetryRefusal(_refusal)

        site_provisioning_retry = cls(
            site_id=site_id,
            status=status,
            restarted=restarted,
            refusal=refusal,
        )

        return site_provisioning_retry
