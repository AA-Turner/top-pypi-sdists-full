from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerLiteSpeedTrialNotice")


@_attrs_define
class ComputeServerLiteSpeedTrialNotice:
    """
    Attributes:
        key (str): The notice's catalogue key (`compute.lswsTrial.notice`).
        sites (int): How many sites on this server the switch moves.
    """

    key: str
    sites: int

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        sites = self.sites

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        sites = d.pop("sites")

        compute_server_lite_speed_trial_notice = cls(
            key=key,
            sites=sites,
        )

        return compute_server_lite_speed_trial_notice
