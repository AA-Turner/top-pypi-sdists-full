from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_status import SiteStatus

T = TypeVar("T", bound="TrialFitSitesItem")


@_attrs_define
class TrialFitSitesItem:
    """
    Attributes:
        id (UUID):
        domain (str):
        status (SiteStatus): A site's lifecycle state. A newly created site is `pending` until the provisioning workflow
            picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs — states a site is put into because of a
            signal about it, rather than points in its own lifecycle. A `restricted` site **is still serving**: it has lost
            outbound mail, cron and every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is offline **and**
            execution-disabled, with its files held as evidence — used for a confirmed compromise, and reached immediately
            for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: reverses quarantine after
            "cleanup **and review**", and the next clean scan completes the promotion.
    """

    id: UUID
    domain: str
    status: SiteStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain = self.domain

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        status = SiteStatus(d.pop("status"))

        trial_fit_sites_item = cls(
            id=id,
            domain=domain,
            status=status,
        )

        trial_fit_sites_item.additional_properties = d
        return trial_fit_sites_item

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
