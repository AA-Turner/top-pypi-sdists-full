from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dns_preset_request_params import DnsPresetRequestParams


T = TypeVar("T", bound="DnsPresetRequest")


@_attrs_define
class DnsPresetRequest:
    """Exactly one of `preset` or `template_id`.

    Attributes:
        preset (str | Unset): A key from listDnsPresets.
        template_id (None | Unset | UUID):
        params (DnsPresetRequestParams | Unset): The preset's parameters, for example token for a verification preset.
        fingerprint (str | Unset): Required by applyDnsPreset; the fingerprint previewDnsPreset returned.
    """

    preset: str | Unset = UNSET
    template_id: None | Unset | UUID = UNSET
    params: DnsPresetRequestParams | Unset = UNSET
    fingerprint: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        preset = self.preset

        template_id: None | str | Unset
        if isinstance(self.template_id, Unset):
            template_id = UNSET
        elif isinstance(self.template_id, UUID):
            template_id = str(self.template_id)
        else:
            template_id = self.template_id

        params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.params, Unset):
            params = self.params.to_dict()

        fingerprint = self.fingerprint

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if preset is not UNSET:
            field_dict["preset"] = preset
        if template_id is not UNSET:
            field_dict["template_id"] = template_id
        if params is not UNSET:
            field_dict["params"] = params
        if fingerprint is not UNSET:
            field_dict["fingerprint"] = fingerprint

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_preset_request_params import DnsPresetRequestParams  # noqa: PLC0415

        d = dict(src_dict)
        preset = d.pop("preset", UNSET)

        def _parse_template_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                template_id_type_0 = UUID(data)

                return template_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        template_id = _parse_template_id(d.pop("template_id", UNSET))

        _params = d.pop("params", UNSET)
        params: DnsPresetRequestParams | Unset
        if isinstance(_params, Unset):
            params = UNSET
        else:
            params = DnsPresetRequestParams.from_dict(_params)

        fingerprint = d.pop("fingerprint", UNSET)

        dns_preset_request = cls(
            preset=preset,
            template_id=template_id,
            params=params,
            fingerprint=fingerprint,
        )

        dns_preset_request.additional_properties = d
        return dns_preset_request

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
