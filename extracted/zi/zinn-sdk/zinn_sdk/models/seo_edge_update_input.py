from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_edge_update_input_ai_bots_type_1 import SeoEdgeUpdateInputAiBotsType1
from ..models.seo_edge_update_input_ai_bots_type_2_type_1 import SeoEdgeUpdateInputAiBotsType2Type1
from ..models.seo_edge_update_input_ai_bots_type_3_type_1 import SeoEdgeUpdateInputAiBotsType3Type1
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoEdgeUpdateInput")


@_attrs_define
class SeoEdgeUpdateInput:
    """
    Attributes:
        purge_urls (list[str] | Unset): Pages of this site to purge at the edge (at most 30 after de-duplication).
        purge_everything (bool | Unset):  Default: False.
        ai_bots (None | SeoEdgeUpdateInputAiBotsType1 | SeoEdgeUpdateInputAiBotsType2Type1 |
            SeoEdgeUpdateInputAiBotsType3Type1 | Unset):
    """

    purge_urls: list[str] | Unset = UNSET
    purge_everything: bool | Unset = False
    ai_bots: (
        None
        | SeoEdgeUpdateInputAiBotsType1
        | SeoEdgeUpdateInputAiBotsType2Type1
        | SeoEdgeUpdateInputAiBotsType3Type1
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purge_urls: list[str] | Unset = UNSET
        if not isinstance(self.purge_urls, Unset):
            purge_urls = self.purge_urls

        purge_everything = self.purge_everything

        ai_bots: None | str | Unset
        if isinstance(self.ai_bots, Unset):
            ai_bots = UNSET
        elif isinstance(self.ai_bots, SeoEdgeUpdateInputAiBotsType1):
            ai_bots = self.ai_bots.value
        elif isinstance(self.ai_bots, SeoEdgeUpdateInputAiBotsType2Type1):
            ai_bots = self.ai_bots.value
        elif isinstance(self.ai_bots, SeoEdgeUpdateInputAiBotsType3Type1):
            ai_bots = self.ai_bots.value
        else:
            ai_bots = self.ai_bots

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if purge_urls is not UNSET:
            field_dict["purge_urls"] = purge_urls
        if purge_everything is not UNSET:
            field_dict["purge_everything"] = purge_everything
        if ai_bots is not UNSET:
            field_dict["ai_bots"] = ai_bots

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purge_urls = cast(list[str], d.pop("purge_urls", UNSET))

        purge_everything = d.pop("purge_everything", UNSET)

        def _parse_ai_bots(
            data: object,
        ) -> (
            None
            | SeoEdgeUpdateInputAiBotsType1
            | SeoEdgeUpdateInputAiBotsType2Type1
            | SeoEdgeUpdateInputAiBotsType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ai_bots_type_1 = SeoEdgeUpdateInputAiBotsType1(data)

                return ai_bots_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ai_bots_type_2_type_1 = SeoEdgeUpdateInputAiBotsType2Type1(data)

                return ai_bots_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ai_bots_type_3_type_1 = SeoEdgeUpdateInputAiBotsType3Type1(data)

                return ai_bots_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SeoEdgeUpdateInputAiBotsType1
                | SeoEdgeUpdateInputAiBotsType2Type1
                | SeoEdgeUpdateInputAiBotsType3Type1
                | Unset,
                data,
            )

        ai_bots = _parse_ai_bots(d.pop("ai_bots", UNSET))

        seo_edge_update_input = cls(
            purge_urls=purge_urls,
            purge_everything=purge_everything,
            ai_bots=ai_bots,
        )

        seo_edge_update_input.additional_properties = d
        return seo_edge_update_input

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
