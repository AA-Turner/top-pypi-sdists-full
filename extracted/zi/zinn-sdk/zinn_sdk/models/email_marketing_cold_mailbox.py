from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_mailbox_alerts_item import EmailMarketingColdMailboxAlertsItem
from ..models.email_marketing_cold_mailbox_auth_mode import EmailMarketingColdMailboxAuthMode
from ..models.email_marketing_cold_mailbox_status import EmailMarketingColdMailboxStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_mailbox_hold import EmailMarketingColdMailboxHold
    from ..models.email_marketing_cold_mailbox_send_ramp import EmailMarketingColdMailboxSendRamp
    from ..models.email_marketing_cold_mailbox_warmup import EmailMarketingColdMailboxWarmup
    from ..models.email_marketing_sender_health import EmailMarketingSenderHealth


T = TypeVar("T", bound="EmailMarketingColdMailbox")


@_attrs_define
class EmailMarketingColdMailbox:
    """
    Attributes:
        id (UUID):
        provider (str):
        email (str):
        domain (str):
        status (EmailMarketingColdMailboxStatus):
        daily_cap (int):
        min_gap_seconds (int):
        paused (bool):
        created_at (datetime.datetime):
        display_name (str | Unset):
        smtp_host (str | Unset):
        smtp_port (int | Unset):
        smtp_tls (str | Unset):
        imap_host (str | Unset):
        imap_port (int | Unset):
        username (str | Unset):
        auth_mode (EmailMarketingColdMailboxAuthMode | Unset): How the mailbox logs in: an app password, a Google sign-
            in (send-only, `gmail.send` over the Gmail API; never read), a Microsoft sign-in (SASL XOAUTH2) or Google
            Workspace domain-wide delegation (`google_delegated`,: no sign-in, a token minted for the address by the
            delegated service account, SMTP and IMAP over SASL XOAUTH2, so it sends and reads). A signed-in mailbox whose
            sign-in stopped working shows `failing` with `refusal.campaigns.mailboxOAuth.needsReconnect`; signing in again
            reconnects it.
        takes_password (bool | Unset): Whether a new password can be saved for this mailbox. False for a mailbox signed
            in with Google or Microsoft (sign in again instead) and for one bought from us.
        status_code (str | Unset): Why the last check failed, as a refusal key (`refusal.campaigns.cold*` or a
            connection refusal) the dashboard translates, or empty.
        verified_at (datetime.datetime | None | Unset):
        send_ramp (EmailMarketingColdMailboxSendRamp | Unset): The new-box send ramp. today_limit is today's prospect
            limit (daily_cap once the ramp is over or off); full_on is the UTC day the box reaches daily_cap, null when it
            already has or the ramp is off.
        hold (EmailMarketingColdMailboxHold | Unset): CB-A2: a staff hold. When `staff` is true the box is paused by our
            team and the customer cannot resume it (`refusal.campaigns.coldStaffHold`, 409); staff lift it by resolving the
            box's abuse case with `reinstate: true`. CB-A3: `auto_until` is set while a bounce auto-pause runs (over 5% hard
            bounces of 20+ sends in 24 h, customer boxes only); the customer cannot resume before it
            (`refusal.campaigns.coldAutoPausedBounces`, 409) and the box restarts itself then.
        warmup (EmailMarketingColdMailboxWarmup | Unset): Warm-up at a glance; the full panel is `GET …/warmup`.
        dns_health (EmailMarketingSenderHealth | None | Unset): The newest SPF / DKIM / DMARC reading of the mailbox's
            domain, taken by every check (on connect and "Check"), with the exact record to publish for anything missing;
            expected values follow the provider the mailbox was connected with. Blocklists are not looked up here. `null`
            until the first check has run.
        alerts (list[EmailMarketingColdMailboxAlertsItem] | Unset): The deliverability problems open on this mailbox
            right now (each one was e-mailed once when it opened): too much mail in spam, a blocklisted domain, or too many
            bounces. Empty when all is well.
    """

    id: UUID
    provider: str
    email: str
    domain: str
    status: EmailMarketingColdMailboxStatus
    daily_cap: int
    min_gap_seconds: int
    paused: bool
    created_at: datetime.datetime
    display_name: str | Unset = UNSET
    smtp_host: str | Unset = UNSET
    smtp_port: int | Unset = UNSET
    smtp_tls: str | Unset = UNSET
    imap_host: str | Unset = UNSET
    imap_port: int | Unset = UNSET
    username: str | Unset = UNSET
    auth_mode: EmailMarketingColdMailboxAuthMode | Unset = UNSET
    takes_password: bool | Unset = UNSET
    status_code: str | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    send_ramp: EmailMarketingColdMailboxSendRamp | Unset = UNSET
    hold: EmailMarketingColdMailboxHold | Unset = UNSET
    warmup: EmailMarketingColdMailboxWarmup | Unset = UNSET
    dns_health: EmailMarketingSenderHealth | None | Unset = UNSET
    alerts: list[EmailMarketingColdMailboxAlertsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_sender_health import EmailMarketingSenderHealth  # noqa: PLC0415

        id = str(self.id)

        provider = self.provider

        email = self.email

        domain = self.domain

        status = self.status.value

        daily_cap = self.daily_cap

        min_gap_seconds = self.min_gap_seconds

        paused = self.paused

        created_at = self.created_at.isoformat()

        display_name = self.display_name

        smtp_host = self.smtp_host

        smtp_port = self.smtp_port

        smtp_tls = self.smtp_tls

        imap_host = self.imap_host

        imap_port = self.imap_port

        username = self.username

        auth_mode: str | Unset = UNSET
        if not isinstance(self.auth_mode, Unset):
            auth_mode = self.auth_mode.value

        takes_password = self.takes_password

        status_code = self.status_code

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        send_ramp: dict[str, Any] | Unset = UNSET
        if not isinstance(self.send_ramp, Unset):
            send_ramp = self.send_ramp.to_dict()

        hold: dict[str, Any] | Unset = UNSET
        if not isinstance(self.hold, Unset):
            hold = self.hold.to_dict()

        warmup: dict[str, Any] | Unset = UNSET
        if not isinstance(self.warmup, Unset):
            warmup = self.warmup.to_dict()

        dns_health: dict[str, Any] | None | Unset
        if isinstance(self.dns_health, Unset):
            dns_health = UNSET
        elif isinstance(self.dns_health, EmailMarketingSenderHealth):
            dns_health = self.dns_health.to_dict()
        else:
            dns_health = self.dns_health

        alerts: list[str] | Unset = UNSET
        if not isinstance(self.alerts, Unset):
            alerts = []
            for alerts_item_data in self.alerts:
                alerts_item = alerts_item_data.value
                alerts.append(alerts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "email": email,
                "domain": domain,
                "status": status,
                "daily_cap": daily_cap,
                "min_gap_seconds": min_gap_seconds,
                "paused": paused,
                "created_at": created_at,
            }
        )
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if smtp_host is not UNSET:
            field_dict["smtp_host"] = smtp_host
        if smtp_port is not UNSET:
            field_dict["smtp_port"] = smtp_port
        if smtp_tls is not UNSET:
            field_dict["smtp_tls"] = smtp_tls
        if imap_host is not UNSET:
            field_dict["imap_host"] = imap_host
        if imap_port is not UNSET:
            field_dict["imap_port"] = imap_port
        if username is not UNSET:
            field_dict["username"] = username
        if auth_mode is not UNSET:
            field_dict["auth_mode"] = auth_mode
        if takes_password is not UNSET:
            field_dict["takes_password"] = takes_password
        if status_code is not UNSET:
            field_dict["status_code"] = status_code
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if send_ramp is not UNSET:
            field_dict["send_ramp"] = send_ramp
        if hold is not UNSET:
            field_dict["hold"] = hold
        if warmup is not UNSET:
            field_dict["warmup"] = warmup
        if dns_health is not UNSET:
            field_dict["dns_health"] = dns_health
        if alerts is not UNSET:
            field_dict["alerts"] = alerts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_mailbox_hold import EmailMarketingColdMailboxHold  # noqa: PLC0415
        from ..models.email_marketing_cold_mailbox_send_ramp import EmailMarketingColdMailboxSendRamp  # noqa: PLC0415
        from ..models.email_marketing_cold_mailbox_warmup import EmailMarketingColdMailboxWarmup  # noqa: PLC0415
        from ..models.email_marketing_sender_health import EmailMarketingSenderHealth  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = d.pop("provider")

        email = d.pop("email")

        domain = d.pop("domain")

        status = EmailMarketingColdMailboxStatus(d.pop("status"))

        daily_cap = d.pop("daily_cap")

        min_gap_seconds = d.pop("min_gap_seconds")

        paused = d.pop("paused")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        display_name = d.pop("display_name", UNSET)

        smtp_host = d.pop("smtp_host", UNSET)

        smtp_port = d.pop("smtp_port", UNSET)

        smtp_tls = d.pop("smtp_tls", UNSET)

        imap_host = d.pop("imap_host", UNSET)

        imap_port = d.pop("imap_port", UNSET)

        username = d.pop("username", UNSET)

        _auth_mode = d.pop("auth_mode", UNSET)
        auth_mode: EmailMarketingColdMailboxAuthMode | Unset
        if isinstance(_auth_mode, Unset):
            auth_mode = UNSET
        else:
            auth_mode = EmailMarketingColdMailboxAuthMode(_auth_mode)

        takes_password = d.pop("takes_password", UNSET)

        status_code = d.pop("status_code", UNSET)

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        _send_ramp = d.pop("send_ramp", UNSET)
        send_ramp: EmailMarketingColdMailboxSendRamp | Unset
        if isinstance(_send_ramp, Unset):
            send_ramp = UNSET
        else:
            send_ramp = EmailMarketingColdMailboxSendRamp.from_dict(_send_ramp)

        _hold = d.pop("hold", UNSET)
        hold: EmailMarketingColdMailboxHold | Unset
        if isinstance(_hold, Unset):
            hold = UNSET
        else:
            hold = EmailMarketingColdMailboxHold.from_dict(_hold)

        _warmup = d.pop("warmup", UNSET)
        warmup: EmailMarketingColdMailboxWarmup | Unset
        if isinstance(_warmup, Unset):
            warmup = UNSET
        else:
            warmup = EmailMarketingColdMailboxWarmup.from_dict(_warmup)

        def _parse_dns_health(data: object) -> EmailMarketingSenderHealth | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dns_health_type_1 = EmailMarketingSenderHealth.from_dict(data)

                return dns_health_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderHealth | None | Unset, data)

        dns_health = _parse_dns_health(d.pop("dns_health", UNSET))

        _alerts = d.pop("alerts", UNSET)
        alerts: list[EmailMarketingColdMailboxAlertsItem] | Unset = UNSET
        if _alerts is not UNSET:
            alerts = []
            for alerts_item_data in _alerts:
                alerts_item = EmailMarketingColdMailboxAlertsItem(alerts_item_data)

                alerts.append(alerts_item)

        email_marketing_cold_mailbox = cls(
            id=id,
            provider=provider,
            email=email,
            domain=domain,
            status=status,
            daily_cap=daily_cap,
            min_gap_seconds=min_gap_seconds,
            paused=paused,
            created_at=created_at,
            display_name=display_name,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_tls=smtp_tls,
            imap_host=imap_host,
            imap_port=imap_port,
            username=username,
            auth_mode=auth_mode,
            takes_password=takes_password,
            status_code=status_code,
            verified_at=verified_at,
            send_ramp=send_ramp,
            hold=hold,
            warmup=warmup,
            dns_health=dns_health,
            alerts=alerts,
        )

        email_marketing_cold_mailbox.additional_properties = d
        return email_marketing_cold_mailbox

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
