from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="PageAutoUpdate")



@_attrs_define
class PageAutoUpdate:
    """ Which pages keep every pull request up to date
    (PUT /api/v1/pull-requests/auto-update/pages).

        Attributes:
            pull_requests (bool):
            bots (bool):
     """

    pull_requests: bool
    bots: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        pull_requests = self.pull_requests

        bots = self.bots


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "pullRequests": pull_requests,
            "bots": bots,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pull_requests = d.pop("pullRequests")

        bots = d.pop("bots")

        page_auto_update = cls(
            pull_requests=pull_requests,
            bots=bots,
        )


        page_auto_update.additional_properties = d
        return page_auto_update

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
