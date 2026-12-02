from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.error_detail import ErrorDetail


T = TypeVar("T", bound="SiteTransferPreview")


@_attrs_define
class SiteTransferPreview:
    """Whether a proposed transfer would go through, and what it would take with it.

    Attributes:
        allowed (bool): Whether the transfer would be permitted right now.
        message (str): The refusal in words, composed by the engine for API and staff-console readers. Empty when
            `allowed`. The dashboard renders its own localised sentences from `details[].field` and never shows this.
        details (list[ErrorDetail]): One entry per reason, machine-readable. `field` is the blocker code
            (`unpaid_invoices`, `dunning_active`, `page_view_overage`, `bandwidth_overage`, `wholesale_statement`,
            `failed_payment`, `shared_subscription`, `comp_subscription`, `no_subscription`, `site_busy`, `job_in_flight`,
            `deletion_scheduled`, `zone_collision`, `included_domain_locked`, `free_transfer_locked`) — **or**
            `target_account` / `source_account`, the single opaque entry standing in for a side whose financial detail this
            reader is not entitled to.
        include_domain (bool):
        domain_names (list[str]): The domains that would change hands. Read from the registrations we actually hold — a
            site on a domain registered elsewhere lists none, rather than naming a registration we cannot transfer.
        moving_tables (int): How many of the platform's site-attached record types would move.
        staying_tables (int): How many would stay with the sender — traffic and usage evidence, tickets, abuse history,
            paid add-ons.
        term_ends_at (datetime.datetime | None | Unset): When the inherited paid term runs out. The receiver pays
            nothing until then.
        renewal_amount_minor (int | None | Unset): What it renews at, in minor units of `renewal_currency`.
        renewal_currency (str | Unset): The **subscription's** currency, which does not change on transfer. A locked
            price is already currency-locked, and converting it would silently re-price a paid term at a rate nobody agreed.
    """

    allowed: bool
    message: str
    details: list[ErrorDetail]
    include_domain: bool
    domain_names: list[str]
    moving_tables: int
    staying_tables: int
    term_ends_at: datetime.datetime | None | Unset = UNSET
    renewal_amount_minor: int | None | Unset = UNSET
    renewal_currency: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        message = self.message

        details = []
        for details_item_data in self.details:
            details_item = details_item_data.to_dict()
            details.append(details_item)

        include_domain = self.include_domain

        domain_names = self.domain_names

        moving_tables = self.moving_tables

        staying_tables = self.staying_tables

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

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "allowed": allowed,
                "message": message,
                "details": details,
                "include_domain": include_domain,
                "domain_names": domain_names,
                "moving_tables": moving_tables,
                "staying_tables": staying_tables,
            }
        )
        if term_ends_at is not UNSET:
            field_dict["term_ends_at"] = term_ends_at
        if renewal_amount_minor is not UNSET:
            field_dict["renewal_amount_minor"] = renewal_amount_minor
        if renewal_currency is not UNSET:
            field_dict["renewal_currency"] = renewal_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.error_detail import ErrorDetail  # noqa: PLC0415

        d = dict(src_dict)
        allowed = d.pop("allowed")

        message = d.pop("message")

        details = []
        _details = d.pop("details")
        for details_item_data in _details:
            details_item = ErrorDetail.from_dict(details_item_data)

            details.append(details_item)

        include_domain = d.pop("include_domain")

        domain_names = cast(list[str], d.pop("domain_names"))

        moving_tables = d.pop("moving_tables")

        staying_tables = d.pop("staying_tables")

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

        site_transfer_preview = cls(
            allowed=allowed,
            message=message,
            details=details,
            include_domain=include_domain,
            domain_names=domain_names,
            moving_tables=moving_tables,
            staying_tables=staying_tables,
            term_ends_at=term_ends_at,
            renewal_amount_minor=renewal_amount_minor,
            renewal_currency=renewal_currency,
        )

        return site_transfer_preview
