from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_status import SiteStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_serving_change import ResellerServingChange


T = TypeVar("T", bound="ResellerServiceDetail")


@_attrs_define
class ResellerServiceDetail:
    """One service, plus its current disk and bandwidth usage.

    Usage is deliberately absent from `listResellerServices` and present only here. Reading it is a round trip to the
    hosting platform (cached, ~minutes), so putting it on the list would be one network call per row — a loop over a
    queryset that calls a network per row, which is exactly what our policy forbids. A billing panel syncing usage walks
    its own service list and reads this endpoint per service, which is bounded by that reseller's own client count and
    served from cache in between.

        Attributes:
            site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            client_org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            client_org_name (str):
            primary_domain (str):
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
            created_at (datetime.datetime):
            name (str | Unset):
            product_line (None | str | Unset):
            plan_code (None | str | Unset):
            plan_name (None | str | Unset):
            held_by_reseller (bool | Unset): True when the current suspension was placed through this surface, which is the
                only case `unsuspendResellerService` will release. A site suspended by the abuse desk reports false and stays
                yours to see but not to release.
            pending_deletion_at (datetime.datetime | None | Unset): When a scheduled deletion falls due, or null.
            sell_amount_minor (int | None | Unset): What YOU charge for this plan, in minor units of `sell_currency` — your
                own price-list row if you have authored one, otherwise our list price with your default markup applied. Null
                when the plan is not priced in that currency.
            sell_currency (None | str | Unset):
            serving_change (None | ResellerServingChange | Unset): A suspend or unsuspend still being applied on the site's
                server, or the last one when it failed; `null` otherwise.
            client_locked (bool | Unset): True while the client's account is in bad standing (suspended, or behind on a
                payment). The site stays on your list so you can find it, but every action on it (hold, release, sign in as
                client, change package) answers 403 `ACCOUNT_RESTRICTED` until the account is settled.
            disk_used_bytes (int | None | Unset): Null when the hosting platform has no usage to report for this site.
            bandwidth_used_bytes (int | None | Unset): Outbound bandwidth this billing period, or null.
            usage_measured_at (datetime.datetime | None | Unset): When the reading was taken. Null alongside null usage — so
                "we have not measured this" is never mistaken for "it used nothing".
            client_site_count (int | Unset): The client's sites that are not deleted.
            mailbox_count (int | Unset): Mailboxes on this site's domain that are not being deleted.
            cdn_traffic_bytes (int | None | Unset): CDN traffic served for this site since the start of this calendar month
                (UTC), in bytes. Null when the site has no CDN reading this month, so "not on the CDN" is never read as "served
                nothing".
    """

    site_id: UUID
    client_org_id: UUID
    client_org_name: str
    primary_domain: str
    status: SiteStatus
    created_at: datetime.datetime
    name: str | Unset = UNSET
    product_line: None | str | Unset = UNSET
    plan_code: None | str | Unset = UNSET
    plan_name: None | str | Unset = UNSET
    held_by_reseller: bool | Unset = UNSET
    pending_deletion_at: datetime.datetime | None | Unset = UNSET
    sell_amount_minor: int | None | Unset = UNSET
    sell_currency: None | str | Unset = UNSET
    serving_change: None | ResellerServingChange | Unset = UNSET
    client_locked: bool | Unset = UNSET
    disk_used_bytes: int | None | Unset = UNSET
    bandwidth_used_bytes: int | None | Unset = UNSET
    usage_measured_at: datetime.datetime | None | Unset = UNSET
    client_site_count: int | Unset = UNSET
    mailbox_count: int | Unset = UNSET
    cdn_traffic_bytes: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.reseller_serving_change import ResellerServingChange  # noqa: PLC0415

        site_id = str(self.site_id)

        client_org_id = str(self.client_org_id)

        client_org_name = self.client_org_name

        primary_domain = self.primary_domain

        status = self.status.value

        created_at = self.created_at.isoformat()

        name = self.name

        product_line: None | str | Unset
        if isinstance(self.product_line, Unset):
            product_line = UNSET
        else:
            product_line = self.product_line

        plan_code: None | str | Unset
        if isinstance(self.plan_code, Unset):
            plan_code = UNSET
        else:
            plan_code = self.plan_code

        plan_name: None | str | Unset
        if isinstance(self.plan_name, Unset):
            plan_name = UNSET
        else:
            plan_name = self.plan_name

        held_by_reseller = self.held_by_reseller

        pending_deletion_at: None | str | Unset
        if isinstance(self.pending_deletion_at, Unset):
            pending_deletion_at = UNSET
        elif isinstance(self.pending_deletion_at, datetime.datetime):
            pending_deletion_at = self.pending_deletion_at.isoformat()
        else:
            pending_deletion_at = self.pending_deletion_at

        sell_amount_minor: int | None | Unset
        if isinstance(self.sell_amount_minor, Unset):
            sell_amount_minor = UNSET
        else:
            sell_amount_minor = self.sell_amount_minor

        sell_currency: None | str | Unset
        if isinstance(self.sell_currency, Unset):
            sell_currency = UNSET
        else:
            sell_currency = self.sell_currency

        serving_change: dict[str, Any] | None | Unset
        if isinstance(self.serving_change, Unset):
            serving_change = UNSET
        elif isinstance(self.serving_change, ResellerServingChange):
            serving_change = self.serving_change.to_dict()
        else:
            serving_change = self.serving_change

        client_locked = self.client_locked

        disk_used_bytes: int | None | Unset
        if isinstance(self.disk_used_bytes, Unset):
            disk_used_bytes = UNSET
        else:
            disk_used_bytes = self.disk_used_bytes

        bandwidth_used_bytes: int | None | Unset
        if isinstance(self.bandwidth_used_bytes, Unset):
            bandwidth_used_bytes = UNSET
        else:
            bandwidth_used_bytes = self.bandwidth_used_bytes

        usage_measured_at: None | str | Unset
        if isinstance(self.usage_measured_at, Unset):
            usage_measured_at = UNSET
        elif isinstance(self.usage_measured_at, datetime.datetime):
            usage_measured_at = self.usage_measured_at.isoformat()
        else:
            usage_measured_at = self.usage_measured_at

        client_site_count = self.client_site_count

        mailbox_count = self.mailbox_count

        cdn_traffic_bytes: int | None | Unset
        if isinstance(self.cdn_traffic_bytes, Unset):
            cdn_traffic_bytes = UNSET
        else:
            cdn_traffic_bytes = self.cdn_traffic_bytes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "client_org_id": client_org_id,
                "client_org_name": client_org_name,
                "primary_domain": primary_domain,
                "status": status,
                "created_at": created_at,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if plan_name is not UNSET:
            field_dict["plan_name"] = plan_name
        if held_by_reseller is not UNSET:
            field_dict["held_by_reseller"] = held_by_reseller
        if pending_deletion_at is not UNSET:
            field_dict["pending_deletion_at"] = pending_deletion_at
        if sell_amount_minor is not UNSET:
            field_dict["sell_amount_minor"] = sell_amount_minor
        if sell_currency is not UNSET:
            field_dict["sell_currency"] = sell_currency
        if serving_change is not UNSET:
            field_dict["serving_change"] = serving_change
        if client_locked is not UNSET:
            field_dict["client_locked"] = client_locked
        if disk_used_bytes is not UNSET:
            field_dict["disk_used_bytes"] = disk_used_bytes
        if bandwidth_used_bytes is not UNSET:
            field_dict["bandwidth_used_bytes"] = bandwidth_used_bytes
        if usage_measured_at is not UNSET:
            field_dict["usage_measured_at"] = usage_measured_at
        if client_site_count is not UNSET:
            field_dict["client_site_count"] = client_site_count
        if mailbox_count is not UNSET:
            field_dict["mailbox_count"] = mailbox_count
        if cdn_traffic_bytes is not UNSET:
            field_dict["cdn_traffic_bytes"] = cdn_traffic_bytes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_serving_change import ResellerServingChange  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        client_org_id = UUID(d.pop("client_org_id"))

        client_org_name = d.pop("client_org_name")

        primary_domain = d.pop("primary_domain")

        status = SiteStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        name = d.pop("name", UNSET)

        def _parse_product_line(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        product_line = _parse_product_line(d.pop("product_line", UNSET))

        def _parse_plan_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_code = _parse_plan_code(d.pop("plan_code", UNSET))

        def _parse_plan_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_name = _parse_plan_name(d.pop("plan_name", UNSET))

        held_by_reseller = d.pop("held_by_reseller", UNSET)

        def _parse_pending_deletion_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_deletion_at_type_0 = datetime.datetime.fromisoformat(data)

                return pending_deletion_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        pending_deletion_at = _parse_pending_deletion_at(d.pop("pending_deletion_at", UNSET))

        def _parse_sell_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sell_amount_minor = _parse_sell_amount_minor(d.pop("sell_amount_minor", UNSET))

        def _parse_sell_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sell_currency = _parse_sell_currency(d.pop("sell_currency", UNSET))

        def _parse_serving_change(data: object) -> None | ResellerServingChange | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                serving_change_type_0 = ResellerServingChange.from_dict(data)

                return serving_change_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ResellerServingChange | Unset, data)

        serving_change = _parse_serving_change(d.pop("serving_change", UNSET))

        client_locked = d.pop("client_locked", UNSET)

        def _parse_disk_used_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_used_bytes = _parse_disk_used_bytes(d.pop("disk_used_bytes", UNSET))

        def _parse_bandwidth_used_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        bandwidth_used_bytes = _parse_bandwidth_used_bytes(d.pop("bandwidth_used_bytes", UNSET))

        def _parse_usage_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                usage_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return usage_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        usage_measured_at = _parse_usage_measured_at(d.pop("usage_measured_at", UNSET))

        client_site_count = d.pop("client_site_count", UNSET)

        mailbox_count = d.pop("mailbox_count", UNSET)

        def _parse_cdn_traffic_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cdn_traffic_bytes = _parse_cdn_traffic_bytes(d.pop("cdn_traffic_bytes", UNSET))

        reseller_service_detail = cls(
            site_id=site_id,
            client_org_id=client_org_id,
            client_org_name=client_org_name,
            primary_domain=primary_domain,
            status=status,
            created_at=created_at,
            name=name,
            product_line=product_line,
            plan_code=plan_code,
            plan_name=plan_name,
            held_by_reseller=held_by_reseller,
            pending_deletion_at=pending_deletion_at,
            sell_amount_minor=sell_amount_minor,
            sell_currency=sell_currency,
            serving_change=serving_change,
            client_locked=client_locked,
            disk_used_bytes=disk_used_bytes,
            bandwidth_used_bytes=bandwidth_used_bytes,
            usage_measured_at=usage_measured_at,
            client_site_count=client_site_count,
            mailbox_count=mailbox_count,
            cdn_traffic_bytes=cdn_traffic_bytes,
        )

        reseller_service_detail.additional_properties = d
        return reseller_service_detail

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
