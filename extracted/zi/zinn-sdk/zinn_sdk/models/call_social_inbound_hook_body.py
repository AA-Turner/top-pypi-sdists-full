from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.call_social_inbound_hook_body_source import CallSocialInboundHookBodySource
from ..types import UNSET, Unset

T = TypeVar("T", bound="CallSocialInboundHookBody")


@_attrs_define
class CallSocialInboundHookBody:
    """
    Attributes:
        text (str):
        link (str | Unset): An https URL, or empty.
        source (CallSocialInboundHookBodySource | Unset):  Default: CallSocialInboundHookBodySource.API.
        source_ref (str | Unset): Your own reference (a post id).
    """

    text: str
    link: str | Unset = UNSET
    source: CallSocialInboundHookBodySource | Unset = CallSocialInboundHookBodySource.API
    source_ref: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        link = self.link

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        source_ref = self.source_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
            }
        )
        if link is not UNSET:
            field_dict["link"] = link
        if source is not UNSET:
            field_dict["source"] = source
        if source_ref is not UNSET:
            field_dict["source_ref"] = source_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        link = d.pop("link", UNSET)

        _source = d.pop("source", UNSET)
        source: CallSocialInboundHookBodySource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = CallSocialInboundHookBodySource(_source)

        source_ref = d.pop("source_ref", UNSET)

        call_social_inbound_hook_body = cls(
            text=text,
            link=link,
            source=source,
            source_ref=source_ref,
        )

        call_social_inbound_hook_body.additional_properties = d
        return call_social_inbound_hook_body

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
