from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAutopilotLastRunType0")


@_attrs_define
class AdsAutopilotLastRunType0:
    """
    Attributes:
        id (UUID):
        finished_at (datetime.datetime | None):
        ok (bool):
        negatives_added (int):
        keywords_paused (int):
        keywords_added (int):
        changes_proposed (int): Changes kept for a person to approve (approve-first).
        assets_unlinked (int | Unset): za-77: disapproved assets unlinked from their campaigns on this account (each
            undoable from the change list; the asset itself is kept).
        keywords_collided (int | Unset): za-81: search terms the collision check kept from becoming keywords (each would
            take searches from another ad group of this account).
        keywords_held (int | Unset): za-81: new keywords not added because Google holds the whole account (za-80);
            retried once the hold lifts.
        goals_queued (int | Unset): za-78: conversion-goal changes (a recording sale or lead made primary, a page view
            or download made secondary) waiting for the customer's approval.
        goals_held (int | Unset): za-78: conversion-goal changes not proposed because Google holds the whole account
            (za-80); retried once the hold lifts.
        goals_refused (int | Unset): za-78: conversion-goal changes refused at the gate (`goalStarves`: no recording
            primary goal would be left; `goalUnreadable`: the account's conversion actions could not be read to check,
            proposed again by the next audit; or the account is not in good standing).
    """

    id: UUID
    finished_at: datetime.datetime | None
    ok: bool
    negatives_added: int
    keywords_paused: int
    keywords_added: int
    changes_proposed: int
    assets_unlinked: int | Unset = UNSET
    keywords_collided: int | Unset = UNSET
    keywords_held: int | Unset = UNSET
    goals_queued: int | Unset = UNSET
    goals_held: int | Unset = UNSET
    goals_refused: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        ok = self.ok

        negatives_added = self.negatives_added

        keywords_paused = self.keywords_paused

        keywords_added = self.keywords_added

        changes_proposed = self.changes_proposed

        assets_unlinked = self.assets_unlinked

        keywords_collided = self.keywords_collided

        keywords_held = self.keywords_held

        goals_queued = self.goals_queued

        goals_held = self.goals_held

        goals_refused = self.goals_refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "finished_at": finished_at,
                "ok": ok,
                "negatives_added": negatives_added,
                "keywords_paused": keywords_paused,
                "keywords_added": keywords_added,
                "changes_proposed": changes_proposed,
            }
        )
        if assets_unlinked is not UNSET:
            field_dict["assets_unlinked"] = assets_unlinked
        if keywords_collided is not UNSET:
            field_dict["keywords_collided"] = keywords_collided
        if keywords_held is not UNSET:
            field_dict["keywords_held"] = keywords_held
        if goals_queued is not UNSET:
            field_dict["goals_queued"] = goals_queued
        if goals_held is not UNSET:
            field_dict["goals_held"] = goals_held
        if goals_refused is not UNSET:
            field_dict["goals_refused"] = goals_refused

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        ok = d.pop("ok")

        negatives_added = d.pop("negatives_added")

        keywords_paused = d.pop("keywords_paused")

        keywords_added = d.pop("keywords_added")

        changes_proposed = d.pop("changes_proposed")

        assets_unlinked = d.pop("assets_unlinked", UNSET)

        keywords_collided = d.pop("keywords_collided", UNSET)

        keywords_held = d.pop("keywords_held", UNSET)

        goals_queued = d.pop("goals_queued", UNSET)

        goals_held = d.pop("goals_held", UNSET)

        goals_refused = d.pop("goals_refused", UNSET)

        ads_autopilot_last_run_type_0 = cls(
            id=id,
            finished_at=finished_at,
            ok=ok,
            negatives_added=negatives_added,
            keywords_paused=keywords_paused,
            keywords_added=keywords_added,
            changes_proposed=changes_proposed,
            assets_unlinked=assets_unlinked,
            keywords_collided=keywords_collided,
            keywords_held=keywords_held,
            goals_queued=goals_queued,
            goals_held=goals_held,
            goals_refused=goals_refused,
        )

        ads_autopilot_last_run_type_0.additional_properties = d
        return ads_autopilot_last_run_type_0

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
