from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.esp_connection_status import EspConnectionStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_delivery_counts import CampaignDeliveryCounts
    from ..models.esp_verified_domain import EspVerifiedDomain


T = TypeVar("T", bound="EspConnection")


@_attrs_define
class EspConnection:
    """A tenant's own e-mail provider account. ⚖️ Owner ruling 2026-08-26 — a reseller sends through their own account, and
    one that is missing or unverified is REFUSED rather than quietly served from the platform key. ⛔ `status`
    distinguishes three states because the fix differs in each; one collapsed message tells the operator nothing they
    can act on. ⭐ The platform's own staff org is the one exception: with no account of its own it sends through the
    platform account, and reads `platform` (with the From and Reply-To that account sends as) — or
    `platform_key_missing` when the platform key is absent from this environment, the one case where a staff campaign is
    refused. A customer or reseller org never reads either.

        Attributes:
            connected (bool):
            provider (str):
            status (EspConnectionStatus):
            id (UUID | Unset):
            from_address (str | Unset):
            marketing_from_address (str | Unset): Platform account only (`status: platform`): the From a MARKETING campaign
                sends as, on the separate marketing sending domain. `from_address` is every other purpose.
            from_local_part (str | Unset):
            from_display_name (str | Unset):
            sending_domain (str | Unset):
            reply_to (str | Unset):
            verified_domains (list[EspVerifiedDomain] | Unset):
            last_verified_at (datetime.datetime | None | Unset):
            last_error (str | Unset):
            stats (CampaignDeliveryCounts | Unset): ⛔ `sent` is NOT `delivered`. `sent` means a provider accepted the hand-
                off; `delivered` means the receiving server accepted it, which arrives later by webhook. A screen showing
                "delivered" the second a send finishes is reporting the first number under the second name. `clicked` (docs/1000
                §3) counts recipients who clicked a link at least once (it is not a status: a clicker also counts as opened).
    """

    connected: bool
    provider: str
    status: EspConnectionStatus
    id: UUID | Unset = UNSET
    from_address: str | Unset = UNSET
    marketing_from_address: str | Unset = UNSET
    from_local_part: str | Unset = UNSET
    from_display_name: str | Unset = UNSET
    sending_domain: str | Unset = UNSET
    reply_to: str | Unset = UNSET
    verified_domains: list[EspVerifiedDomain] | Unset = UNSET
    last_verified_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    stats: CampaignDeliveryCounts | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        connected = self.connected

        provider = self.provider

        status = self.status.value

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        from_address = self.from_address

        marketing_from_address = self.marketing_from_address

        from_local_part = self.from_local_part

        from_display_name = self.from_display_name

        sending_domain = self.sending_domain

        reply_to = self.reply_to

        verified_domains: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.verified_domains, Unset):
            verified_domains = []
            for verified_domains_item_data in self.verified_domains:
                verified_domains_item = verified_domains_item_data.to_dict()
                verified_domains.append(verified_domains_item)

        last_verified_at: None | str | Unset
        if isinstance(self.last_verified_at, Unset):
            last_verified_at = UNSET
        elif isinstance(self.last_verified_at, datetime.datetime):
            last_verified_at = self.last_verified_at.isoformat()
        else:
            last_verified_at = self.last_verified_at

        last_error = self.last_error

        stats: dict[str, Any] | Unset = UNSET
        if not isinstance(self.stats, Unset):
            stats = self.stats.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "connected": connected,
                "provider": provider,
                "status": status,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if from_address is not UNSET:
            field_dict["from_address"] = from_address
        if marketing_from_address is not UNSET:
            field_dict["marketing_from_address"] = marketing_from_address
        if from_local_part is not UNSET:
            field_dict["from_local_part"] = from_local_part
        if from_display_name is not UNSET:
            field_dict["from_display_name"] = from_display_name
        if sending_domain is not UNSET:
            field_dict["sending_domain"] = sending_domain
        if reply_to is not UNSET:
            field_dict["reply_to"] = reply_to
        if verified_domains is not UNSET:
            field_dict["verified_domains"] = verified_domains
        if last_verified_at is not UNSET:
            field_dict["last_verified_at"] = last_verified_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if stats is not UNSET:
            field_dict["stats"] = stats

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_delivery_counts import CampaignDeliveryCounts  # noqa: PLC0415
        from ..models.esp_verified_domain import EspVerifiedDomain  # noqa: PLC0415

        d = dict(src_dict)
        connected = d.pop("connected")

        provider = d.pop("provider")

        status = EspConnectionStatus(d.pop("status"))

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        from_address = d.pop("from_address", UNSET)

        marketing_from_address = d.pop("marketing_from_address", UNSET)

        from_local_part = d.pop("from_local_part", UNSET)

        from_display_name = d.pop("from_display_name", UNSET)

        sending_domain = d.pop("sending_domain", UNSET)

        reply_to = d.pop("reply_to", UNSET)

        _verified_domains = d.pop("verified_domains", UNSET)
        verified_domains: list[EspVerifiedDomain] | Unset = UNSET
        if _verified_domains is not UNSET:
            verified_domains = []
            for verified_domains_item_data in _verified_domains:
                verified_domains_item = EspVerifiedDomain.from_dict(verified_domains_item_data)

                verified_domains.append(verified_domains_item)

        def _parse_last_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_verified_at = _parse_last_verified_at(d.pop("last_verified_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        _stats = d.pop("stats", UNSET)
        stats: CampaignDeliveryCounts | Unset
        if isinstance(_stats, Unset):
            stats = UNSET
        else:
            stats = CampaignDeliveryCounts.from_dict(_stats)

        esp_connection = cls(
            connected=connected,
            provider=provider,
            status=status,
            id=id,
            from_address=from_address,
            marketing_from_address=marketing_from_address,
            from_local_part=from_local_part,
            from_display_name=from_display_name,
            sending_domain=sending_domain,
            reply_to=reply_to,
            verified_domains=verified_domains,
            last_verified_at=last_verified_at,
            last_error=last_error,
            stats=stats,
        )

        return esp_connection
