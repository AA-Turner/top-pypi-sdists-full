from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_edge_ai_bots_type_0_mode_type_1 import SeoEdgeAiBotsType0ModeType1
from ..models.seo_edge_ai_bots_type_0_mode_type_2_type_1 import SeoEdgeAiBotsType0ModeType2Type1
from ..models.seo_edge_ai_bots_type_0_mode_type_3_type_1 import SeoEdgeAiBotsType0ModeType3Type1
from ..models.seo_edge_ai_bots_type_0_why_not import SeoEdgeAiBotsType0WhyNot
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoEdgeAiBotsType0")


@_attrs_define
class SeoEdgeAiBotsType0:
    """
    Attributes:
        supported (bool | Unset):
        mode (None | SeoEdgeAiBotsType0ModeType1 | SeoEdgeAiBotsType0ModeType2Type1 | SeoEdgeAiBotsType0ModeType3Type1 |
            Unset):
        why_not (SeoEdgeAiBotsType0WhyNot | Unset):
    """

    supported: bool | Unset = UNSET
    mode: (
        None | SeoEdgeAiBotsType0ModeType1 | SeoEdgeAiBotsType0ModeType2Type1 | SeoEdgeAiBotsType0ModeType3Type1 | Unset
    ) = UNSET
    why_not: SeoEdgeAiBotsType0WhyNot | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        mode: None | str | Unset
        if isinstance(self.mode, Unset):
            mode = UNSET
        elif isinstance(self.mode, SeoEdgeAiBotsType0ModeType1):
            mode = self.mode.value
        elif isinstance(self.mode, SeoEdgeAiBotsType0ModeType2Type1):
            mode = self.mode.value
        elif isinstance(self.mode, SeoEdgeAiBotsType0ModeType3Type1):
            mode = self.mode.value
        else:
            mode = self.mode

        why_not: str | Unset = UNSET
        if not isinstance(self.why_not, Unset):
            why_not = self.why_not.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if supported is not UNSET:
            field_dict["supported"] = supported
        if mode is not UNSET:
            field_dict["mode"] = mode
        if why_not is not UNSET:
            field_dict["why_not"] = why_not

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        supported = d.pop("supported", UNSET)

        def _parse_mode(
            data: object,
        ) -> (
            None
            | SeoEdgeAiBotsType0ModeType1
            | SeoEdgeAiBotsType0ModeType2Type1
            | SeoEdgeAiBotsType0ModeType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mode_type_1 = SeoEdgeAiBotsType0ModeType1(data)

                return mode_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mode_type_2_type_1 = SeoEdgeAiBotsType0ModeType2Type1(data)

                return mode_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mode_type_3_type_1 = SeoEdgeAiBotsType0ModeType3Type1(data)

                return mode_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SeoEdgeAiBotsType0ModeType1
                | SeoEdgeAiBotsType0ModeType2Type1
                | SeoEdgeAiBotsType0ModeType3Type1
                | Unset,
                data,
            )

        mode = _parse_mode(d.pop("mode", UNSET))

        _why_not = d.pop("why_not", UNSET)
        why_not: SeoEdgeAiBotsType0WhyNot | Unset
        if isinstance(_why_not, Unset):
            why_not = UNSET
        else:
            why_not = SeoEdgeAiBotsType0WhyNot(_why_not)

        seo_edge_ai_bots_type_0 = cls(
            supported=supported,
            mode=mode,
            why_not=why_not,
        )

        seo_edge_ai_bots_type_0.additional_properties = d
        return seo_edge_ai_bots_type_0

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
