from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_watched_account_status import AdminWatchedAccountStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_watched_account_evidence import AdminWatchedAccountEvidence
    from ..models.admin_watched_account_recent_item import AdminWatchedAccountRecentItem


T = TypeVar("T", bound="AdminWatchedAccount")


@_attrs_define
class AdminWatchedAccount:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str):
        status (AdminWatchedAccountStatus):
        linked_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        linked_org_name (str):
        ban_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ban_reason_code (str): The linked ban's reason code (phishing, spam, fraud, abuse, legal, other).
        ban_reason (str): The linked ban's reason as staff wrote it.
        evidence (AdminWatchedAccountEvidence):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        sites_scanned (int):
        hits (int):
        recent (list[AdminWatchedAccountRecentItem]): The most recent scans, newest first.
        end_reason (str): Empty, ban_lifted, link_gone or self_banned (the account itself is now banned).
        banned_at (datetime.datetime | None | Unset):
        case_id (None | Unset | UUID):
        last_scan_at (datetime.datetime | None | Unset):
        last_hit_at (datetime.datetime | None | Unset):
        ended_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    org_name: str
    status: AdminWatchedAccountStatus
    linked_org_id: UUID
    linked_org_name: str
    ban_id: UUID
    ban_reason_code: str
    ban_reason: str
    evidence: AdminWatchedAccountEvidence
    created_at: datetime.datetime
    updated_at: datetime.datetime
    sites_scanned: int
    hits: int
    recent: list[AdminWatchedAccountRecentItem]
    end_reason: str
    banned_at: datetime.datetime | None | Unset = UNSET
    case_id: None | Unset | UUID = UNSET
    last_scan_at: datetime.datetime | None | Unset = UNSET
    last_hit_at: datetime.datetime | None | Unset = UNSET
    ended_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        org_name = self.org_name

        status = self.status.value

        linked_org_id = str(self.linked_org_id)

        linked_org_name = self.linked_org_name

        ban_id = str(self.ban_id)

        ban_reason_code = self.ban_reason_code

        ban_reason = self.ban_reason

        evidence = self.evidence.to_dict()

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        sites_scanned = self.sites_scanned

        hits = self.hits

        recent = []
        for recent_item_data in self.recent:
            recent_item = recent_item_data.to_dict()
            recent.append(recent_item)

        end_reason = self.end_reason

        banned_at: None | str | Unset
        if isinstance(self.banned_at, Unset):
            banned_at = UNSET
        elif isinstance(self.banned_at, datetime.datetime):
            banned_at = self.banned_at.isoformat()
        else:
            banned_at = self.banned_at

        case_id: None | str | Unset
        if isinstance(self.case_id, Unset):
            case_id = UNSET
        elif isinstance(self.case_id, UUID):
            case_id = str(self.case_id)
        else:
            case_id = self.case_id

        last_scan_at: None | str | Unset
        if isinstance(self.last_scan_at, Unset):
            last_scan_at = UNSET
        elif isinstance(self.last_scan_at, datetime.datetime):
            last_scan_at = self.last_scan_at.isoformat()
        else:
            last_scan_at = self.last_scan_at

        last_hit_at: None | str | Unset
        if isinstance(self.last_hit_at, Unset):
            last_hit_at = UNSET
        elif isinstance(self.last_hit_at, datetime.datetime):
            last_hit_at = self.last_hit_at.isoformat()
        else:
            last_hit_at = self.last_hit_at

        ended_at: None | str | Unset
        if isinstance(self.ended_at, Unset):
            ended_at = UNSET
        elif isinstance(self.ended_at, datetime.datetime):
            ended_at = self.ended_at.isoformat()
        else:
            ended_at = self.ended_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "org_name": org_name,
                "status": status,
                "linked_org_id": linked_org_id,
                "linked_org_name": linked_org_name,
                "ban_id": ban_id,
                "ban_reason_code": ban_reason_code,
                "ban_reason": ban_reason,
                "evidence": evidence,
                "created_at": created_at,
                "updated_at": updated_at,
                "sites_scanned": sites_scanned,
                "hits": hits,
                "recent": recent,
                "end_reason": end_reason,
            }
        )
        if banned_at is not UNSET:
            field_dict["banned_at"] = banned_at
        if case_id is not UNSET:
            field_dict["case_id"] = case_id
        if last_scan_at is not UNSET:
            field_dict["last_scan_at"] = last_scan_at
        if last_hit_at is not UNSET:
            field_dict["last_hit_at"] = last_hit_at
        if ended_at is not UNSET:
            field_dict["ended_at"] = ended_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_watched_account_evidence import AdminWatchedAccountEvidence  # noqa: PLC0415
        from ..models.admin_watched_account_recent_item import AdminWatchedAccountRecentItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        status = AdminWatchedAccountStatus(d.pop("status"))

        linked_org_id = UUID(d.pop("linked_org_id"))

        linked_org_name = d.pop("linked_org_name")

        ban_id = UUID(d.pop("ban_id"))

        ban_reason_code = d.pop("ban_reason_code")

        ban_reason = d.pop("ban_reason")

        evidence = AdminWatchedAccountEvidence.from_dict(d.pop("evidence"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        sites_scanned = d.pop("sites_scanned")

        hits = d.pop("hits")

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = AdminWatchedAccountRecentItem.from_dict(recent_item_data)

            recent.append(recent_item)

        end_reason = d.pop("end_reason")

        def _parse_banned_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                banned_at_type_0 = datetime.datetime.fromisoformat(data)

                return banned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        banned_at = _parse_banned_at(d.pop("banned_at", UNSET))

        def _parse_case_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                case_id_type_0 = UUID(data)

                return case_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        case_id = _parse_case_id(d.pop("case_id", UNSET))

        def _parse_last_scan_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_scan_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_scan_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_scan_at = _parse_last_scan_at(d.pop("last_scan_at", UNSET))

        def _parse_last_hit_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_hit_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_hit_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_hit_at = _parse_last_hit_at(d.pop("last_hit_at", UNSET))

        def _parse_ended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_at_type_0 = datetime.datetime.fromisoformat(data)

                return ended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ended_at = _parse_ended_at(d.pop("ended_at", UNSET))

        admin_watched_account = cls(
            id=id,
            org_id=org_id,
            org_name=org_name,
            status=status,
            linked_org_id=linked_org_id,
            linked_org_name=linked_org_name,
            ban_id=ban_id,
            ban_reason_code=ban_reason_code,
            ban_reason=ban_reason,
            evidence=evidence,
            created_at=created_at,
            updated_at=updated_at,
            sites_scanned=sites_scanned,
            hits=hits,
            recent=recent,
            end_reason=end_reason,
            banned_at=banned_at,
            case_id=case_id,
            last_scan_at=last_scan_at,
            last_hit_at=last_hit_at,
            ended_at=ended_at,
        )

        admin_watched_account.additional_properties = d
        return admin_watched_account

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
