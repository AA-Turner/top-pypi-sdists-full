from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_audience_blocked_by_type_1 import AdsAudienceBlockedByType1
from ..models.ads_audience_blocked_by_type_2_type_1 import AdsAudienceBlockedByType2Type1
from ..models.ads_audience_blocked_by_type_3_type_1 import AdsAudienceBlockedByType3Type1
from ..models.ads_audience_last_status import AdsAudienceLastStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_audience_consent import AdsAudienceConsent
    from ..models.ads_audience_crm_feed import AdsAudienceCrmFeed
    from ..models.ads_audience_members import AdsAudienceMembers


T = TypeVar("T", bound="EmptyAdsAudienceResponse202")


@_attrs_define
class EmptyAdsAudienceResponse202:
    """
    Attributes:
        id (UUID):
        name (str):
        active (bool): False once emptied.
        consent (AdsAudienceConsent):
        members (AdsAudienceMembers):
        blocked_by (AdsAudienceBlockedByType1 | AdsAudienceBlockedByType2Type1 | AdsAudienceBlockedByType3Type1 | None):
            Why nothing is sent now. `noSourceConsent` (za-95) = the list is filled from a CRM source whose Customer Match
            consents (BOTH ad_user_data and ad_personalization) are not attested; the remedy is to attest both for that
            source on the list. A list that may not add people (`noConsent` / `noSourceConsent`) still has its removals
            sent: withdrawing consent or unlinking the CRM takes everyone off at the network.
        last_status (AdsAudienceLastStatus):
        created_at (datetime.datetime):
        description (str | Unset):
        last_reason (str | Unset):
        last_run_at (datetime.datetime | None | Unset):
        last_ok_at (datetime.datetime | None | Unset):
        added_last (int | Unset):
        removed_last (int | Unset):
        at_network_list (bool | Unset):
        crm_feed (AdsAudienceCrmFeed | None | Unset): za-95 — the CRM source filling this list automatically (null = an
            uploaded list).
        sync_started (bool | Unset):
    """

    id: UUID
    name: str
    active: bool
    consent: AdsAudienceConsent
    members: AdsAudienceMembers
    blocked_by: AdsAudienceBlockedByType1 | AdsAudienceBlockedByType2Type1 | AdsAudienceBlockedByType3Type1 | None
    last_status: AdsAudienceLastStatus
    created_at: datetime.datetime
    description: str | Unset = UNSET
    last_reason: str | Unset = UNSET
    last_run_at: datetime.datetime | None | Unset = UNSET
    last_ok_at: datetime.datetime | None | Unset = UNSET
    added_last: int | Unset = UNSET
    removed_last: int | Unset = UNSET
    at_network_list: bool | Unset = UNSET
    crm_feed: AdsAudienceCrmFeed | None | Unset = UNSET
    sync_started: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_audience_crm_feed import AdsAudienceCrmFeed  # noqa: PLC0415

        id = str(self.id)

        name = self.name

        active = self.active

        consent = self.consent.to_dict()

        members = self.members.to_dict()

        blocked_by: None | str
        if isinstance(self.blocked_by, AdsAudienceBlockedByType1):
            blocked_by = self.blocked_by.value
        elif isinstance(self.blocked_by, AdsAudienceBlockedByType2Type1):
            blocked_by = self.blocked_by.value
        elif isinstance(self.blocked_by, AdsAudienceBlockedByType3Type1):
            blocked_by = self.blocked_by.value
        else:
            blocked_by = self.blocked_by

        last_status = self.last_status.value

        created_at = self.created_at.isoformat()

        description = self.description

        last_reason = self.last_reason

        last_run_at: None | str | Unset
        if isinstance(self.last_run_at, Unset):
            last_run_at = UNSET
        elif isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        last_ok_at: None | str | Unset
        if isinstance(self.last_ok_at, Unset):
            last_ok_at = UNSET
        elif isinstance(self.last_ok_at, datetime.datetime):
            last_ok_at = self.last_ok_at.isoformat()
        else:
            last_ok_at = self.last_ok_at

        added_last = self.added_last

        removed_last = self.removed_last

        at_network_list = self.at_network_list

        crm_feed: dict[str, Any] | None | Unset
        if isinstance(self.crm_feed, Unset):
            crm_feed = UNSET
        elif isinstance(self.crm_feed, AdsAudienceCrmFeed):
            crm_feed = self.crm_feed.to_dict()
        else:
            crm_feed = self.crm_feed

        sync_started = self.sync_started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "active": active,
                "consent": consent,
                "members": members,
                "blocked_by": blocked_by,
                "last_status": last_status,
                "created_at": created_at,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if last_reason is not UNSET:
            field_dict["last_reason"] = last_reason
        if last_run_at is not UNSET:
            field_dict["last_run_at"] = last_run_at
        if last_ok_at is not UNSET:
            field_dict["last_ok_at"] = last_ok_at
        if added_last is not UNSET:
            field_dict["added_last"] = added_last
        if removed_last is not UNSET:
            field_dict["removed_last"] = removed_last
        if at_network_list is not UNSET:
            field_dict["at_network_list"] = at_network_list
        if crm_feed is not UNSET:
            field_dict["crm_feed"] = crm_feed
        if sync_started is not UNSET:
            field_dict["sync_started"] = sync_started

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_audience_consent import AdsAudienceConsent  # noqa: PLC0415
        from ..models.ads_audience_crm_feed import AdsAudienceCrmFeed  # noqa: PLC0415
        from ..models.ads_audience_members import AdsAudienceMembers  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        active = d.pop("active")

        consent = AdsAudienceConsent.from_dict(d.pop("consent"))

        members = AdsAudienceMembers.from_dict(d.pop("members"))

        def _parse_blocked_by(
            data: object,
        ) -> AdsAudienceBlockedByType1 | AdsAudienceBlockedByType2Type1 | AdsAudienceBlockedByType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_by_type_1 = AdsAudienceBlockedByType1(data)

                return blocked_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_by_type_2_type_1 = AdsAudienceBlockedByType2Type1(data)

                return blocked_by_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_by_type_3_type_1 = AdsAudienceBlockedByType3Type1(data)

                return blocked_by_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsAudienceBlockedByType1 | AdsAudienceBlockedByType2Type1 | AdsAudienceBlockedByType3Type1 | None, data
            )

        blocked_by = _parse_blocked_by(d.pop("blocked_by"))

        last_status = AdsAudienceLastStatus(d.pop("last_status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        description = d.pop("description", UNSET)

        last_reason = d.pop("last_reason", UNSET)

        def _parse_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at", UNSET))

        def _parse_last_ok_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_ok_at = _parse_last_ok_at(d.pop("last_ok_at", UNSET))

        added_last = d.pop("added_last", UNSET)

        removed_last = d.pop("removed_last", UNSET)

        at_network_list = d.pop("at_network_list", UNSET)

        def _parse_crm_feed(data: object) -> AdsAudienceCrmFeed | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                crm_feed_type_0 = AdsAudienceCrmFeed.from_dict(data)

                return crm_feed_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAudienceCrmFeed | None | Unset, data)

        crm_feed = _parse_crm_feed(d.pop("crm_feed", UNSET))

        sync_started = d.pop("sync_started", UNSET)

        empty_ads_audience_response_202 = cls(
            id=id,
            name=name,
            active=active,
            consent=consent,
            members=members,
            blocked_by=blocked_by,
            last_status=last_status,
            created_at=created_at,
            description=description,
            last_reason=last_reason,
            last_run_at=last_run_at,
            last_ok_at=last_ok_at,
            added_last=added_last,
            removed_last=removed_last,
            at_network_list=at_network_list,
            crm_feed=crm_feed,
            sync_started=sync_started,
        )

        empty_ads_audience_response_202.additional_properties = d
        return empty_ads_audience_response_202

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
