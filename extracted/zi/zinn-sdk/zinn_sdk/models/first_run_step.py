from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.first_run_step_key import FirstRunStepKey

T = TypeVar("T", bound="FirstRunStep")


@_attrs_define
class FirstRunStep:
    """
    Attributes:
        key (FirstRunStepKey): `plan` held; `site` created; `live` serving; `result` the product's first object. per
            product: Campaigns `sender`, `contacts` (a first contact), `list` (a first list) then `test_email` (an accepted
            test send); Cold Outreach `mailbox`; Live chat `widget` then `installed` (first conversation); Uptime `monitor`;
            Servers `server` (ordered) then `reachable` (built and running); Boards `board` then `first_card` (a first card
            on it); Zinn® Ads `ad_account` then `first_report` (the first account check read from it); Email
            `first_mailbox`. Every other product walks its own named steps the same way, 3 to 5 in all; a sign-up that holds
            nothing opens on `account` (done), a service on `details` then `work_done`, a per-site add-on on `site` then
            `attached`.
        done (bool):
        path (str): The dashboard path where the customer does this step.
    """

    key: FirstRunStepKey
    done: bool
    path: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        done = self.done

        path = self.path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "done": done,
                "path": path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = FirstRunStepKey(d.pop("key"))

        done = d.pop("done")

        path = d.pop("path")

        first_run_step = cls(
            key=key,
            done=done,
            path=path,
        )

        first_run_step.additional_properties = d
        return first_run_step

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
