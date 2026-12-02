from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.cdn_swap_status import CdnSwapStatus

if TYPE_CHECKING:
    from ..models.cdn_swap_record import CdnSwapRecord


T = TypeVar("T", bound="CdnSwap")


@_attrs_define
class CdnSwap:
    """A CDN move and what it is waiting for.

    Attributes:
        id (UUID):
        site_id (UUID):
        status (CdnSwapStatus): ⭐ `awaiting_delegation` is the state to render carefully: the move is complete on our
            side, **both edges are serving the site**, and it is waiting on your registrar. ⛔ `rolled_back` and `failed` are
            different: the first means the site is back where it started and nobody need do anything; the second means a
            step of the rollback could not complete and somebody must look.
        from_kind (str):
        from_label (str):
        to_kind (str):
        to_label (str):
        to_account_id (None | UUID):
        nameservers (list[str]): The nameservers your domain must be delegated to. ⛔ **The field this operation exists
            to deliver**: without it the move never completes, and it does not fail either — it simply waits, with both
            edges serving, indefinitely. Empty when `customer_record` is set.
        customer_record (CdnSwapRecord | None): Set instead of `nameservers` when the move is onto a pull CDN and your
            domain's DNS is hosted elsewhere: change this one record and keep your nameservers, so your email and other
            records are untouched. `null` for every other move, and once the record is seen pointing at the new CDN.
        nameservers_applied (bool): Whether **we** set them (the domain is registered with us, or with a registrar you
            have connected) or you must.
        delegation_observed_at (datetime.datetime | None): When the new delegation was **observed answering** — never
            when it was requested. The source zone is not removed until this is set.
        old_zone_removed (bool): An observation, not an intention. A source zone we could not delete leaves you being
            billed by that vendor for a site it no longer serves.
        records_copied (int): How many of your OTHER DNS records were carried to the new zone. ⛔ Moving between two
            zone-owning CDNs re-delegates the **whole domain**, so your `MX`, `SPF`, `DMARC` and subdomain records live in
            the zone being left behind. Publishing only the apex would leave a site that works perfectly and a mailbox that
            quietly stops receiving.
        records_source_read (bool): Whether your existing records could be read at all. ⛔ Read this **with**
            `records_copied`, never instead of it: `0` is the truthful answer for a domain that has nothing but an apex, and
            it is also what an unreadable source zone returns. When this is `false`, check your email and subdomain records
            after the delegation moves.
        detail (str):
        created_at (datetime.datetime):
        completed_at (datetime.datetime | None):
        in_flight (bool): ⛔ `awaiting_delegation` counts as in flight. It is the state most likely to be read as
            finished — the site works, both edges serve it — and starting a second move from there would build a third zone
            and orphan two.
        cancellable (bool): Whether `DELETE` can still put the site back. ⛔ Narrower than `in_flight`: false once the
            domain's nameservers have been changed or the new delegation has been seen answering, because a rollback cannot
            move the registrar back and removing the new zone would take the site offline. The move then finishes on its
            own.
        site_offline (bool): True when this is the automatic move of a site whose CDN suspended it and the episode is
            still open: the old edge refuses the site, so it is offline until the move reaches the new edge (for a domain
            registered elsewhere, until its nameservers are changed). False once the new nameservers are observed delegated,
            and false for a move the customer chose, where both edges serve meanwhile.
    """

    id: UUID
    site_id: UUID
    status: CdnSwapStatus
    from_kind: str
    from_label: str
    to_kind: str
    to_label: str
    to_account_id: None | UUID
    nameservers: list[str]
    customer_record: CdnSwapRecord | None
    nameservers_applied: bool
    delegation_observed_at: datetime.datetime | None
    old_zone_removed: bool
    records_copied: int
    records_source_read: bool
    detail: str
    created_at: datetime.datetime
    completed_at: datetime.datetime | None
    in_flight: bool
    cancellable: bool
    site_offline: bool

    def to_dict(self) -> dict[str, Any]:
        from ..models.cdn_swap_record import CdnSwapRecord  # noqa: PLC0415

        id = str(self.id)

        site_id = str(self.site_id)

        status = self.status.value

        from_kind = self.from_kind

        from_label = self.from_label

        to_kind = self.to_kind

        to_label = self.to_label

        to_account_id: None | str
        if isinstance(self.to_account_id, UUID):
            to_account_id = str(self.to_account_id)
        else:
            to_account_id = self.to_account_id

        nameservers = self.nameservers

        customer_record: dict[str, Any] | None
        if isinstance(self.customer_record, CdnSwapRecord):
            customer_record = self.customer_record.to_dict()
        else:
            customer_record = self.customer_record

        nameservers_applied = self.nameservers_applied

        delegation_observed_at: None | str
        if isinstance(self.delegation_observed_at, datetime.datetime):
            delegation_observed_at = self.delegation_observed_at.isoformat()
        else:
            delegation_observed_at = self.delegation_observed_at

        old_zone_removed = self.old_zone_removed

        records_copied = self.records_copied

        records_source_read = self.records_source_read

        detail = self.detail

        created_at = self.created_at.isoformat()

        completed_at: None | str
        if isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        in_flight = self.in_flight

        cancellable = self.cancellable

        site_offline = self.site_offline

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "status": status,
                "from_kind": from_kind,
                "from_label": from_label,
                "to_kind": to_kind,
                "to_label": to_label,
                "to_account_id": to_account_id,
                "nameservers": nameservers,
                "customer_record": customer_record,
                "nameservers_applied": nameservers_applied,
                "delegation_observed_at": delegation_observed_at,
                "old_zone_removed": old_zone_removed,
                "records_copied": records_copied,
                "records_source_read": records_source_read,
                "detail": detail,
                "created_at": created_at,
                "completed_at": completed_at,
                "in_flight": in_flight,
                "cancellable": cancellable,
                "site_offline": site_offline,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_swap_record import CdnSwapRecord  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        status = CdnSwapStatus(d.pop("status"))

        from_kind = d.pop("from_kind")

        from_label = d.pop("from_label")

        to_kind = d.pop("to_kind")

        to_label = d.pop("to_label")

        def _parse_to_account_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                to_account_id_type_0 = UUID(data)

                return to_account_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        to_account_id = _parse_to_account_id(d.pop("to_account_id"))

        nameservers = cast(list[str], d.pop("nameservers"))

        def _parse_customer_record(data: object) -> CdnSwapRecord | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                customer_record_type_0 = CdnSwapRecord.from_dict(data)

                return customer_record_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnSwapRecord | None, data)

        customer_record = _parse_customer_record(d.pop("customer_record"))

        nameservers_applied = d.pop("nameservers_applied")

        def _parse_delegation_observed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delegation_observed_at_type_0 = datetime.datetime.fromisoformat(data)

                return delegation_observed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delegation_observed_at = _parse_delegation_observed_at(d.pop("delegation_observed_at"))

        old_zone_removed = d.pop("old_zone_removed")

        records_copied = d.pop("records_copied")

        records_source_read = d.pop("records_source_read")

        detail = d.pop("detail")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_completed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        completed_at = _parse_completed_at(d.pop("completed_at"))

        in_flight = d.pop("in_flight")

        cancellable = d.pop("cancellable")

        site_offline = d.pop("site_offline")

        cdn_swap = cls(
            id=id,
            site_id=site_id,
            status=status,
            from_kind=from_kind,
            from_label=from_label,
            to_kind=to_kind,
            to_label=to_label,
            to_account_id=to_account_id,
            nameservers=nameservers,
            customer_record=customer_record,
            nameservers_applied=nameservers_applied,
            delegation_observed_at=delegation_observed_at,
            old_zone_removed=old_zone_removed,
            records_copied=records_copied,
            records_source_read=records_source_read,
            detail=detail,
            created_at=created_at,
            completed_at=completed_at,
            in_flight=in_flight,
            cancellable=cancellable,
            site_offline=site_offline,
        )

        return cdn_swap
