from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReceiveAdsTelnyxVoiceResponse200")


@_attrs_define
class ReceiveAdsTelnyxVoiceResponse200:
    """
    Attributes:
        ok (bool):
        handled (str):
        refusal (str | Unset):
        talk_seconds (int | Unset):
        stored (int | Unset):
    """

    ok: bool
    handled: str
    refusal: str | Unset = UNSET
    talk_seconds: int | Unset = UNSET
    stored: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        handled = self.handled

        refusal = self.refusal

        talk_seconds = self.talk_seconds

        stored = self.stored

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "handled": handled,
            }
        )
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if talk_seconds is not UNSET:
            field_dict["talk_seconds"] = talk_seconds
        if stored is not UNSET:
            field_dict["stored"] = stored

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        handled = d.pop("handled")

        refusal = d.pop("refusal", UNSET)

        talk_seconds = d.pop("talk_seconds", UNSET)

        stored = d.pop("stored", UNSET)

        receive_ads_telnyx_voice_response_200 = cls(
            ok=ok,
            handled=handled,
            refusal=refusal,
            talk_seconds=talk_seconds,
            stored=stored,
        )

        receive_ads_telnyx_voice_response_200.additional_properties = d
        return receive_ads_telnyx_voice_response_200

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
