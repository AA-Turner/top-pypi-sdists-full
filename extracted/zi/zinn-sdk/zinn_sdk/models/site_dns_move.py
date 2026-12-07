from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_dns_move_status import SiteDnsMoveStatus

T = TypeVar("T", bound="SiteDnsMove")


@_attrs_define
class SiteDnsMove:
    """
    Attributes:
        id (UUID):
        from_own_account (bool): P6e-035: the move leaves the customer's own DNS account. Their zone there is never
            deleted; the site switches to Zinn® DNS only once `nameservers` are observed.
        status (SiteDnsMoveStatus): `awaiting_delegation`: both zones answer with the same records and the move waits
            for the domain's nameservers to show `nameservers`; nothing is removed until then.
        from_vendor (str):
        to_vendor (str):
        paid (bool): Started by a paid add-on purchase.
        nameservers (list[str]): The new zone's nameservers (set at the registrar if we do not hold the domain).
        records_copied (int):
        delegation_observed (bool):
        delegation_observed_at (datetime.datetime | None): When the domain's public nameservers were first seen showing
            `nameservers` (RECOVER r36). Set while the status is still `awaiting_delegation`: the old zone is kept answering
            for a safety window after this moment, so the move is no longer waiting on the customer.
        old_zone_kept_until (datetime.datetime | None): When the old provider's zone is removed and the move completes:
            `delegation_observed_at` plus the safety window. Null until delegation is observed.
        detail (str): Why a move rolled back or failed (empty otherwise).
        created_at (datetime.datetime | None):
        completed_at (datetime.datetime | None):
    """

    id: UUID
    from_own_account: bool
    status: SiteDnsMoveStatus
    from_vendor: str
    to_vendor: str
    paid: bool
    nameservers: list[str]
    records_copied: int
    delegation_observed: bool
    delegation_observed_at: datetime.datetime | None
    old_zone_kept_until: datetime.datetime | None
    detail: str
    created_at: datetime.datetime | None
    completed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        from_own_account = self.from_own_account

        status = self.status.value

        from_vendor = self.from_vendor

        to_vendor = self.to_vendor

        paid = self.paid

        nameservers = self.nameservers

        records_copied = self.records_copied

        delegation_observed = self.delegation_observed

        delegation_observed_at: None | str
        if isinstance(self.delegation_observed_at, datetime.datetime):
            delegation_observed_at = self.delegation_observed_at.isoformat()
        else:
            delegation_observed_at = self.delegation_observed_at

        old_zone_kept_until: None | str
        if isinstance(self.old_zone_kept_until, datetime.datetime):
            old_zone_kept_until = self.old_zone_kept_until.isoformat()
        else:
            old_zone_kept_until = self.old_zone_kept_until

        detail = self.detail

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        completed_at: None | str
        if isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "from_own_account": from_own_account,
                "status": status,
                "from_vendor": from_vendor,
                "to_vendor": to_vendor,
                "paid": paid,
                "nameservers": nameservers,
                "records_copied": records_copied,
                "delegation_observed": delegation_observed,
                "delegation_observed_at": delegation_observed_at,
                "old_zone_kept_until": old_zone_kept_until,
                "detail": detail,
                "created_at": created_at,
                "completed_at": completed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        from_own_account = d.pop("from_own_account")

        status = SiteDnsMoveStatus(d.pop("status"))

        from_vendor = d.pop("from_vendor")

        to_vendor = d.pop("to_vendor")

        paid = d.pop("paid")

        nameservers = cast(list[str], d.pop("nameservers"))

        records_copied = d.pop("records_copied")

        delegation_observed = d.pop("delegation_observed")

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

        def _parse_old_zone_kept_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                old_zone_kept_until_type_0 = datetime.datetime.fromisoformat(data)

                return old_zone_kept_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        old_zone_kept_until = _parse_old_zone_kept_until(d.pop("old_zone_kept_until"))

        detail = d.pop("detail")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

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

        site_dns_move = cls(
            id=id,
            from_own_account=from_own_account,
            status=status,
            from_vendor=from_vendor,
            to_vendor=to_vendor,
            paid=paid,
            nameservers=nameservers,
            records_copied=records_copied,
            delegation_observed=delegation_observed,
            delegation_observed_at=delegation_observed_at,
            old_zone_kept_until=old_zone_kept_until,
            detail=detail,
            created_at=created_at,
            completed_at=completed_at,
        )

        site_dns_move.additional_properties = d
        return site_dns_move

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
