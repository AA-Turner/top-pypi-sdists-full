from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brief_blocked import AdsBriefBlocked

if TYPE_CHECKING:
    from ..models.ads_brief_brief_type_0 import AdsBriefBriefType0
    from ..models.ads_brief_last_apply_type_0 import AdsBriefLastApplyType0
    from ..models.ads_brief_split_item import AdsBriefSplitItem
    from ..models.ads_brief_versions_item import AdsBriefVersionsItem
    from ..models.ads_cross_budget_move import AdsCrossBudgetMove


T = TypeVar("T", bound="AdsBrief")


@_attrs_define
class AdsBrief:
    """
    Attributes:
        org_id (UUID):
        brief (AdsBriefBriefType0 | None):
        test_share_recommended (int):
        test_share_min (int):
        test_share_max (int):
        keep_days (int):
        measured_at (datetime.datetime | None):
        blocked (AdsBriefBlocked):
        split (list[AdsBriefSplitItem]):
        moves (list[AdsCrossBudgetMove]):
        last_apply (AdsBriefLastApplyType0 | None):
        can_undo_brief (bool):
        versions (list[AdsBriefVersionsItem]):
    """

    org_id: UUID
    brief: AdsBriefBriefType0 | None
    test_share_recommended: int
    test_share_min: int
    test_share_max: int
    keep_days: int
    measured_at: datetime.datetime | None
    blocked: AdsBriefBlocked
    split: list[AdsBriefSplitItem]
    moves: list[AdsCrossBudgetMove]
    last_apply: AdsBriefLastApplyType0 | None
    can_undo_brief: bool
    versions: list[AdsBriefVersionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_brief_brief_type_0 import AdsBriefBriefType0  # noqa: PLC0415
        from ..models.ads_brief_last_apply_type_0 import AdsBriefLastApplyType0  # noqa: PLC0415

        org_id = str(self.org_id)

        brief: dict[str, Any] | None
        if isinstance(self.brief, AdsBriefBriefType0):
            brief = self.brief.to_dict()
        else:
            brief = self.brief

        test_share_recommended = self.test_share_recommended

        test_share_min = self.test_share_min

        test_share_max = self.test_share_max

        keep_days = self.keep_days

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        blocked = self.blocked.value

        split = []
        for split_item_data in self.split:
            split_item = split_item_data.to_dict()
            split.append(split_item)

        moves = []
        for moves_item_data in self.moves:
            moves_item = moves_item_data.to_dict()
            moves.append(moves_item)

        last_apply: dict[str, Any] | None
        if isinstance(self.last_apply, AdsBriefLastApplyType0):
            last_apply = self.last_apply.to_dict()
        else:
            last_apply = self.last_apply

        can_undo_brief = self.can_undo_brief

        versions = []
        for versions_item_data in self.versions:
            versions_item = versions_item_data.to_dict()
            versions.append(versions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "brief": brief,
                "test_share_recommended": test_share_recommended,
                "test_share_min": test_share_min,
                "test_share_max": test_share_max,
                "keep_days": keep_days,
                "measured_at": measured_at,
                "blocked": blocked,
                "split": split,
                "moves": moves,
                "last_apply": last_apply,
                "can_undo_brief": can_undo_brief,
                "versions": versions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brief_brief_type_0 import AdsBriefBriefType0  # noqa: PLC0415
        from ..models.ads_brief_last_apply_type_0 import AdsBriefLastApplyType0  # noqa: PLC0415
        from ..models.ads_brief_split_item import AdsBriefSplitItem  # noqa: PLC0415
        from ..models.ads_brief_versions_item import AdsBriefVersionsItem  # noqa: PLC0415
        from ..models.ads_cross_budget_move import AdsCrossBudgetMove  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        def _parse_brief(data: object) -> AdsBriefBriefType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                brief_type_0 = AdsBriefBriefType0.from_dict(data)

                return brief_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsBriefBriefType0 | None, data)

        brief = _parse_brief(d.pop("brief"))

        test_share_recommended = d.pop("test_share_recommended")

        test_share_min = d.pop("test_share_min")

        test_share_max = d.pop("test_share_max")

        keep_days = d.pop("keep_days")

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        blocked = AdsBriefBlocked(d.pop("blocked"))

        split = []
        _split = d.pop("split")
        for split_item_data in _split:
            split_item = AdsBriefSplitItem.from_dict(split_item_data)

            split.append(split_item)

        moves = []
        _moves = d.pop("moves")
        for moves_item_data in _moves:
            moves_item = AdsCrossBudgetMove.from_dict(moves_item_data)

            moves.append(moves_item)

        def _parse_last_apply(data: object) -> AdsBriefLastApplyType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_apply_type_0 = AdsBriefLastApplyType0.from_dict(data)

                return last_apply_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsBriefLastApplyType0 | None, data)

        last_apply = _parse_last_apply(d.pop("last_apply"))

        can_undo_brief = d.pop("can_undo_brief")

        versions = []
        _versions = d.pop("versions")
        for versions_item_data in _versions:
            versions_item = AdsBriefVersionsItem.from_dict(versions_item_data)

            versions.append(versions_item)

        ads_brief = cls(
            org_id=org_id,
            brief=brief,
            test_share_recommended=test_share_recommended,
            test_share_min=test_share_min,
            test_share_max=test_share_max,
            keep_days=keep_days,
            measured_at=measured_at,
            blocked=blocked,
            split=split,
            moves=moves,
            last_apply=last_apply,
            can_undo_brief=can_undo_brief,
            versions=versions,
        )

        ads_brief.additional_properties = d
        return ads_brief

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
