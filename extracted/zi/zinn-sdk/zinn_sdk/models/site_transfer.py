from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_transfer_direction import SiteTransferDirection
from ..models.site_transfer_status import SiteTransferStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteTransfer")


@_attrs_define
class SiteTransfer:
    """One offer to move one site from one organization to another, as either party sees it.

    The row survives every outcome. A declined or expired offer is kept rather than deleted: *"did I already send
    this?"* and *"who offered this site to whom, and when?"* are the first two questions asked about a site that changed
    hands.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            direction (SiteTransferDirection): From **this caller's** point of view. Computed per request, never stored —
                the same row is outgoing to one party and incoming to the other.
            status (SiteTransferStatus): Five terminal states rather than one, because *why* an offer ended is what support
                is actually asked. `failed` means it was accepted and could not complete; nothing moved.
            include_domain (bool): Whether the domain, its DNS and its mail travel with the site.
            expires_at (datetime.datetime): An unaccepted offer expires fourteen days after it is made.
            created_at (datetime.datetime):
            site_name (str | Unset): The site's name as it was when the offer was made. Snapshotted onto the offer, not read
                live: while a transfer is pending the site still belongs to the sender, and reading it live would make the row
                unreadable to the very organization that has to accept it.
            primary_domain (str | Unset): The site's domain as it was when the offer was made. Snapshotted, as above.
            recipient_email (str | Unset): Only populated for the **sender**. To the receiver it is their own address and
                carries no information; to anyone else it would be a third party's email address in a row two organizations can
                read.
            message (str | Unset):
            term_ends_at (datetime.datetime | None | Unset):
            renewal_amount_minor (int | None | Unset):
            renewal_currency (str | Unset):
            decided_at (datetime.datetime | None | Unset):
            failure_reason (str | Unset): Why a `failed` transfer could not complete. Empty otherwise.
    """

    id: UUID
    site_id: UUID
    direction: SiteTransferDirection
    status: SiteTransferStatus
    include_domain: bool
    expires_at: datetime.datetime
    created_at: datetime.datetime
    site_name: str | Unset = UNSET
    primary_domain: str | Unset = UNSET
    recipient_email: str | Unset = UNSET
    message: str | Unset = UNSET
    term_ends_at: datetime.datetime | None | Unset = UNSET
    renewal_amount_minor: int | None | Unset = UNSET
    renewal_currency: str | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    failure_reason: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        direction = self.direction.value

        status = self.status.value

        include_domain = self.include_domain

        expires_at = self.expires_at.isoformat()

        created_at = self.created_at.isoformat()

        site_name = self.site_name

        primary_domain = self.primary_domain

        recipient_email = self.recipient_email

        message = self.message

        term_ends_at: None | str | Unset
        if isinstance(self.term_ends_at, Unset):
            term_ends_at = UNSET
        elif isinstance(self.term_ends_at, datetime.datetime):
            term_ends_at = self.term_ends_at.isoformat()
        else:
            term_ends_at = self.term_ends_at

        renewal_amount_minor: int | None | Unset
        if isinstance(self.renewal_amount_minor, Unset):
            renewal_amount_minor = UNSET
        else:
            renewal_amount_minor = self.renewal_amount_minor

        renewal_currency = self.renewal_currency

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        failure_reason = self.failure_reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "direction": direction,
                "status": status,
                "include_domain": include_domain,
                "expires_at": expires_at,
                "created_at": created_at,
            }
        )
        if site_name is not UNSET:
            field_dict["site_name"] = site_name
        if primary_domain is not UNSET:
            field_dict["primary_domain"] = primary_domain
        if recipient_email is not UNSET:
            field_dict["recipient_email"] = recipient_email
        if message is not UNSET:
            field_dict["message"] = message
        if term_ends_at is not UNSET:
            field_dict["term_ends_at"] = term_ends_at
        if renewal_amount_minor is not UNSET:
            field_dict["renewal_amount_minor"] = renewal_amount_minor
        if renewal_currency is not UNSET:
            field_dict["renewal_currency"] = renewal_currency
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if failure_reason is not UNSET:
            field_dict["failure_reason"] = failure_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        direction = SiteTransferDirection(d.pop("direction"))

        status = SiteTransferStatus(d.pop("status"))

        include_domain = d.pop("include_domain")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        site_name = d.pop("site_name", UNSET)

        primary_domain = d.pop("primary_domain", UNSET)

        recipient_email = d.pop("recipient_email", UNSET)

        message = d.pop("message", UNSET)

        def _parse_term_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                term_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return term_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        term_ends_at = _parse_term_ends_at(d.pop("term_ends_at", UNSET))

        def _parse_renewal_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        renewal_amount_minor = _parse_renewal_amount_minor(d.pop("renewal_amount_minor", UNSET))

        renewal_currency = d.pop("renewal_currency", UNSET)

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        failure_reason = d.pop("failure_reason", UNSET)

        site_transfer = cls(
            id=id,
            site_id=site_id,
            direction=direction,
            status=status,
            include_domain=include_domain,
            expires_at=expires_at,
            created_at=created_at,
            site_name=site_name,
            primary_domain=primary_domain,
            recipient_email=recipient_email,
            message=message,
            term_ends_at=term_ends_at,
            renewal_amount_minor=renewal_amount_minor,
            renewal_currency=renewal_currency,
            decided_at=decided_at,
            failure_reason=failure_reason,
        )

        return site_transfer
