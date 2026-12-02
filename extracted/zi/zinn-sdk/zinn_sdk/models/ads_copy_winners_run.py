from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_copy_winner import AdsCopyWinner
    from ..models.ads_copy_winner_copy import AdsCopyWinnerCopy


T = TypeVar("T", bound="AdsCopyWinnersRun")


@_attrs_define
class AdsCopyWinnersRun:
    """
    Attributes:
        at (datetime.datetime):
        skipped (str): Empty when it ran; else why not (switchedOff, noFirstPartyProof, notInGoodStanding, ...).
        winners (int):
        proposed (int):
        applied (int): Copies approved at once (mode auto).
        waiting (int):
        covered (int): Targets that already have the group or a decided copy.
        other_site (int): Campaigns skipped because they advertise another website.
        winner_list (list[AdsCopyWinner]):
        copy_list (list[AdsCopyWinnerCopy]):
    """

    at: datetime.datetime
    skipped: str
    winners: int
    proposed: int
    applied: int
    waiting: int
    covered: int
    other_site: int
    winner_list: list[AdsCopyWinner]
    copy_list: list[AdsCopyWinnerCopy]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        skipped = self.skipped

        winners = self.winners

        proposed = self.proposed

        applied = self.applied

        waiting = self.waiting

        covered = self.covered

        other_site = self.other_site

        winner_list = []
        for winner_list_item_data in self.winner_list:
            winner_list_item = winner_list_item_data.to_dict()
            winner_list.append(winner_list_item)

        copy_list = []
        for copy_list_item_data in self.copy_list:
            copy_list_item = copy_list_item_data.to_dict()
            copy_list.append(copy_list_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "skipped": skipped,
                "winners": winners,
                "proposed": proposed,
                "applied": applied,
                "waiting": waiting,
                "covered": covered,
                "other_site": other_site,
                "winner_list": winner_list,
                "copy_list": copy_list,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_copy_winner import AdsCopyWinner  # noqa: PLC0415
        from ..models.ads_copy_winner_copy import AdsCopyWinnerCopy  # noqa: PLC0415

        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        skipped = d.pop("skipped")

        winners = d.pop("winners")

        proposed = d.pop("proposed")

        applied = d.pop("applied")

        waiting = d.pop("waiting")

        covered = d.pop("covered")

        other_site = d.pop("other_site")

        winner_list = []
        _winner_list = d.pop("winner_list")
        for winner_list_item_data in _winner_list:
            winner_list_item = AdsCopyWinner.from_dict(winner_list_item_data)

            winner_list.append(winner_list_item)

        copy_list = []
        _copy_list = d.pop("copy_list")
        for copy_list_item_data in _copy_list:
            copy_list_item = AdsCopyWinnerCopy.from_dict(copy_list_item_data)

            copy_list.append(copy_list_item)

        ads_copy_winners_run = cls(
            at=at,
            skipped=skipped,
            winners=winners,
            proposed=proposed,
            applied=applied,
            waiting=waiting,
            covered=covered,
            other_site=other_site,
            winner_list=winner_list,
            copy_list=copy_list,
        )

        ads_copy_winners_run.additional_properties = d
        return ads_copy_winners_run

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
