from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminWordPressCompatPlugin")


@_attrs_define
class AdminWordPressCompatPlugin:
    """
    Attributes:
        plugin (str):  Example: zinn-cache.
        conclusion (str): The CI job's conclusion — `success` is the only passing value. Example: success.
        url (str): The job's log.
        tail (str | Unset): The last lines of a failing or unchecked plugin's test log (at most 40 lines, 6,000
            characters; secrets, long tokens and e-mail addresses scrubbed). Absent on a pass.
    """

    plugin: str
    conclusion: str
    url: str
    tail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plugin = self.plugin

        conclusion = self.conclusion

        url = self.url

        tail = self.tail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plugin": plugin,
                "conclusion": conclusion,
                "url": url,
            }
        )
        if tail is not UNSET:
            field_dict["tail"] = tail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plugin = d.pop("plugin")

        conclusion = d.pop("conclusion")

        url = d.pop("url")

        tail = d.pop("tail", UNSET)

        admin_word_press_compat_plugin = cls(
            plugin=plugin,
            conclusion=conclusion,
            url=url,
            tail=tail,
        )

        admin_word_press_compat_plugin.additional_properties = d
        return admin_word_press_compat_plugin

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
