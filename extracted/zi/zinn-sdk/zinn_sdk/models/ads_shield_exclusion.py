from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_shield_exclusion_criterion import AdsShieldExclusionCriterion
from ..models.ads_shield_exclusion_junk_class import AdsShieldExclusionJunkClass
from ..models.ads_shield_exclusion_kind import AdsShieldExclusionKind
from ..models.ads_shield_exclusion_level import AdsShieldExclusionLevel
from ..models.ads_shield_exclusion_platform import AdsShieldExclusionPlatform
from ..models.ads_shield_exclusion_reason import AdsShieldExclusionReason
from ..models.ads_shield_exclusion_status import AdsShieldExclusionStatus

T = TypeVar("T", bound="AdsShieldExclusion")


@_attrs_define
class AdsShieldExclusion:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        campaign_id (str): Empty for an account-level exclusion.
        kind (AdsShieldExclusionKind):
        value_masked (str): An IP exclusion as its network (/24 or /48) — never the whole address; a placement as its
            URL; an audience as its user list / interest resource name.
        level (AdsShieldExclusionLevel): `account` = an account-level placement exclusion (how Google takes one for
            Performance Max).
        last_cost_at (datetime.datetime | None): The newest suspected click from this source that cost money; within the
            connection's shield_stale_days it is never rotated out.
        applied_at (datetime.datetime | None):
        removed_at (datetime.datetime | None): When it was rotated out; a source that comes back is judged only on
            clicks after this.
        can_undo (bool): The network holds it and no removal is on its way — or it is `listed` (Meta: Undo only takes it
            off the list): the one-click Undo works.
        measured_cost_minor (int): What the source cost the campaign (estimated, integer minor units).
        currency (str):
        clicks (int):
        criterion (AdsShieldExclusionCriterion): Which criterion `value_masked` fills (za-N18): a website URL, an app
            id, a YouTube channel or video id, an audience; empty for an IP.
        display_name (str): The placement's name as Google shows it (an app's or a channel's title).
        reason (AdsShieldExclusionReason): Why a placement was proposed: it spent with no result (`waste`) or belongs to
            a junk class (`junk`).
        junk_class (AdsShieldExclusionJunkClass): `parked` = a parked / for-sale domain page; `mfa` = a made-for-ads
            site (two or more named signals; always approve-first).
        platform (AdsShieldExclusionPlatform): PLACEGUARD2: the connection's network. A Meta exclusion is only ever
            `listed`.
        status (AdsShieldExclusionStatus): `listed` (Meta) = on the connection's Zinn-held block list: nothing was sent,
            because Meta's API does not let us apply a block list (it needs app permissions our Meta app does not hold). The
            customer downloads it (`getAdsShieldMetaBlockList`).
        change_id (None | UUID): The ad-account change that adds it (approve / Undo there).
        remove_change_id (None | UUID): The change that rotates it out, when one is waiting or done.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    connection_id: UUID
    campaign_id: str
    kind: AdsShieldExclusionKind
    value_masked: str
    level: AdsShieldExclusionLevel
    last_cost_at: datetime.datetime | None
    applied_at: datetime.datetime | None
    removed_at: datetime.datetime | None
    can_undo: bool
    measured_cost_minor: int
    currency: str
    clicks: int
    criterion: AdsShieldExclusionCriterion
    display_name: str
    reason: AdsShieldExclusionReason
    junk_class: AdsShieldExclusionJunkClass
    platform: AdsShieldExclusionPlatform
    status: AdsShieldExclusionStatus
    change_id: None | UUID
    remove_change_id: None | UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        campaign_id = self.campaign_id

        kind = self.kind.value

        value_masked = self.value_masked

        level = self.level.value

        last_cost_at: None | str
        if isinstance(self.last_cost_at, datetime.datetime):
            last_cost_at = self.last_cost_at.isoformat()
        else:
            last_cost_at = self.last_cost_at

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        removed_at: None | str
        if isinstance(self.removed_at, datetime.datetime):
            removed_at = self.removed_at.isoformat()
        else:
            removed_at = self.removed_at

        can_undo = self.can_undo

        measured_cost_minor = self.measured_cost_minor

        currency = self.currency

        clicks = self.clicks

        criterion = self.criterion.value

        display_name = self.display_name

        reason = self.reason.value

        junk_class = self.junk_class.value

        platform = self.platform.value

        status = self.status.value

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        remove_change_id: None | str
        if isinstance(self.remove_change_id, UUID):
            remove_change_id = str(self.remove_change_id)
        else:
            remove_change_id = self.remove_change_id

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "campaign_id": campaign_id,
                "kind": kind,
                "value_masked": value_masked,
                "level": level,
                "last_cost_at": last_cost_at,
                "applied_at": applied_at,
                "removed_at": removed_at,
                "can_undo": can_undo,
                "measured_cost_minor": measured_cost_minor,
                "currency": currency,
                "clicks": clicks,
                "criterion": criterion,
                "display_name": display_name,
                "reason": reason,
                "junk_class": junk_class,
                "platform": platform,
                "status": status,
                "change_id": change_id,
                "remove_change_id": remove_change_id,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        campaign_id = d.pop("campaign_id")

        kind = AdsShieldExclusionKind(d.pop("kind"))

        value_masked = d.pop("value_masked")

        level = AdsShieldExclusionLevel(d.pop("level"))

        def _parse_last_cost_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_cost_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_cost_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_cost_at = _parse_last_cost_at(d.pop("last_cost_at"))

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        def _parse_removed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                removed_at_type_0 = datetime.datetime.fromisoformat(data)

                return removed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        removed_at = _parse_removed_at(d.pop("removed_at"))

        can_undo = d.pop("can_undo")

        measured_cost_minor = d.pop("measured_cost_minor")

        currency = d.pop("currency")

        clicks = d.pop("clicks")

        criterion = AdsShieldExclusionCriterion(d.pop("criterion"))

        display_name = d.pop("display_name")

        reason = AdsShieldExclusionReason(d.pop("reason"))

        junk_class = AdsShieldExclusionJunkClass(d.pop("junk_class"))

        platform = AdsShieldExclusionPlatform(d.pop("platform"))

        status = AdsShieldExclusionStatus(d.pop("status"))

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        def _parse_remove_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                remove_change_id_type_0 = UUID(data)

                return remove_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        remove_change_id = _parse_remove_change_id(d.pop("remove_change_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        ads_shield_exclusion = cls(
            id=id,
            connection_id=connection_id,
            campaign_id=campaign_id,
            kind=kind,
            value_masked=value_masked,
            level=level,
            last_cost_at=last_cost_at,
            applied_at=applied_at,
            removed_at=removed_at,
            can_undo=can_undo,
            measured_cost_minor=measured_cost_minor,
            currency=currency,
            clicks=clicks,
            criterion=criterion,
            display_name=display_name,
            reason=reason,
            junk_class=junk_class,
            platform=platform,
            status=status,
            change_id=change_id,
            remove_change_id=remove_change_id,
            created_at=created_at,
            updated_at=updated_at,
        )

        ads_shield_exclusion.additional_properties = d
        return ads_shield_exclusion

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
