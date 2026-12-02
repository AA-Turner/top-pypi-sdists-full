from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_history_seed_key import AdsHistorySeedKey
from ..models.ads_history_seed_kind import AdsHistorySeedKind
from ..models.ads_history_seed_status import AdsHistorySeedStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_history_seed_evidence import AdsHistorySeedEvidence
    from ..models.ads_history_seed_value import AdsHistorySeedValue


T = TypeVar("T", bound="AdsHistorySeed")


@_attrs_define
class AdsHistorySeed:
    """One seeded starting value with its evidence (za-159).

    Attributes:
        key (AdsHistorySeedKey):
        kind (AdsHistorySeedKind): `account` = pending changes in the approval queue; `setting` = a Zinn® Ads setting a
            person accepts.
        value (AdsHistorySeedValue):
        evidence (AdsHistorySeedEvidence):
        status (AdsHistorySeedStatus | Unset):
        change_ids (list[UUID] | Unset):
        accepted_at (datetime.datetime | Unset):
        accepted_by (str | Unset):
        added (list[str] | Unset): `start_countries`, once accepted: the countries added to the markets.
        dropped (list[str] | Unset): `start_countries`, once accepted: the markets the person ticked to remove.
    """

    key: AdsHistorySeedKey
    kind: AdsHistorySeedKind
    value: AdsHistorySeedValue
    evidence: AdsHistorySeedEvidence
    status: AdsHistorySeedStatus | Unset = UNSET
    change_ids: list[UUID] | Unset = UNSET
    accepted_at: datetime.datetime | Unset = UNSET
    accepted_by: str | Unset = UNSET
    added: list[str] | Unset = UNSET
    dropped: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        kind = self.kind.value

        value = self.value.to_dict()

        evidence = self.evidence.to_dict()

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        change_ids: list[str] | Unset = UNSET
        if not isinstance(self.change_ids, Unset):
            change_ids = []
            for change_ids_item_data in self.change_ids:
                change_ids_item = str(change_ids_item_data)
                change_ids.append(change_ids_item)

        accepted_at: str | Unset = UNSET
        if not isinstance(self.accepted_at, Unset):
            accepted_at = self.accepted_at.isoformat()

        accepted_by = self.accepted_by

        added: list[str] | Unset = UNSET
        if not isinstance(self.added, Unset):
            added = self.added

        dropped: list[str] | Unset = UNSET
        if not isinstance(self.dropped, Unset):
            dropped = self.dropped

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "kind": kind,
                "value": value,
                "evidence": evidence,
            }
        )
        if status is not UNSET:
            field_dict["status"] = status
        if change_ids is not UNSET:
            field_dict["change_ids"] = change_ids
        if accepted_at is not UNSET:
            field_dict["accepted_at"] = accepted_at
        if accepted_by is not UNSET:
            field_dict["accepted_by"] = accepted_by
        if added is not UNSET:
            field_dict["added"] = added
        if dropped is not UNSET:
            field_dict["dropped"] = dropped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_history_seed_evidence import AdsHistorySeedEvidence  # noqa: PLC0415
        from ..models.ads_history_seed_value import AdsHistorySeedValue  # noqa: PLC0415

        d = dict(src_dict)
        key = AdsHistorySeedKey(d.pop("key"))

        kind = AdsHistorySeedKind(d.pop("kind"))

        value = AdsHistorySeedValue.from_dict(d.pop("value"))

        evidence = AdsHistorySeedEvidence.from_dict(d.pop("evidence"))

        _status = d.pop("status", UNSET)
        status: AdsHistorySeedStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = AdsHistorySeedStatus(_status)

        _change_ids = d.pop("change_ids", UNSET)
        change_ids: list[UUID] | Unset = UNSET
        if _change_ids is not UNSET:
            change_ids = []
            for change_ids_item_data in _change_ids:
                change_ids_item = UUID(change_ids_item_data)

                change_ids.append(change_ids_item)

        _accepted_at = d.pop("accepted_at", UNSET)
        accepted_at: datetime.datetime | Unset
        if isinstance(_accepted_at, Unset):
            accepted_at = UNSET
        else:
            accepted_at = datetime.datetime.fromisoformat(_accepted_at)

        accepted_by = d.pop("accepted_by", UNSET)

        added = cast(list[str], d.pop("added", UNSET))

        dropped = cast(list[str], d.pop("dropped", UNSET))

        ads_history_seed = cls(
            key=key,
            kind=kind,
            value=value,
            evidence=evidence,
            status=status,
            change_ids=change_ids,
            accepted_at=accepted_at,
            accepted_by=accepted_by,
            added=added,
            dropped=dropped,
        )

        ads_history_seed.additional_properties = d
        return ads_history_seed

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
