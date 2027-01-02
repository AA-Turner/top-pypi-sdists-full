from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="PageAutoUpdateOutcome")



@_attrs_define
class PageAutoUpdateOutcome:
    """ What turning the `bots` page on found behind its base branch. All zero
    when nothing is.

        Attributes:
            asked (int): Pull requests asked to rebase, or updated, now.
            waiting (int): Pull requests asked already and not pushed yet.
            failed (int): Pull requests whose branch update failed and is not due to be tried again yet.
     """

    asked: int
    waiting: int
    failed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        asked = self.asked

        waiting = self.waiting

        failed = self.failed


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "asked": asked,
            "waiting": waiting,
            "failed": failed,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        asked = d.pop("asked")

        waiting = d.pop("waiting")

        failed = d.pop("failed")

        page_auto_update_outcome = cls(
            asked=asked,
            waiting=waiting,
            failed=failed,
        )


        page_auto_update_outcome.additional_properties = d
        return page_auto_update_outcome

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
