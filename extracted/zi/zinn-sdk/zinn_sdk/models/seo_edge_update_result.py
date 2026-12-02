from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_edge_update_result_ai_bots_type_0 import SeoEdgeUpdateResultAiBotsType0
    from ..models.seo_edge_update_result_purge_type_0 import SeoEdgeUpdateResultPurgeType0


T = TypeVar("T", bound="SeoEdgeUpdateResult")


@_attrs_define
class SeoEdgeUpdateResult:
    """
    Attributes:
        purge (None | SeoEdgeUpdateResultPurgeType0):
        ai_bots (None | SeoEdgeUpdateResultAiBotsType0):
    """

    purge: None | SeoEdgeUpdateResultPurgeType0
    ai_bots: None | SeoEdgeUpdateResultAiBotsType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_edge_update_result_ai_bots_type_0 import SeoEdgeUpdateResultAiBotsType0  # noqa: PLC0415
        from ..models.seo_edge_update_result_purge_type_0 import SeoEdgeUpdateResultPurgeType0  # noqa: PLC0415

        purge: dict[str, Any] | None
        if isinstance(self.purge, SeoEdgeUpdateResultPurgeType0):
            purge = self.purge.to_dict()
        else:
            purge = self.purge

        ai_bots: dict[str, Any] | None
        if isinstance(self.ai_bots, SeoEdgeUpdateResultAiBotsType0):
            ai_bots = self.ai_bots.to_dict()
        else:
            ai_bots = self.ai_bots

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purge": purge,
                "ai_bots": ai_bots,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_edge_update_result_ai_bots_type_0 import SeoEdgeUpdateResultAiBotsType0  # noqa: PLC0415
        from ..models.seo_edge_update_result_purge_type_0 import SeoEdgeUpdateResultPurgeType0  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_purge(data: object) -> None | SeoEdgeUpdateResultPurgeType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                purge_type_0 = SeoEdgeUpdateResultPurgeType0.from_dict(data)

                return purge_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoEdgeUpdateResultPurgeType0, data)

        purge = _parse_purge(d.pop("purge"))

        def _parse_ai_bots(data: object) -> None | SeoEdgeUpdateResultAiBotsType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ai_bots_type_0 = SeoEdgeUpdateResultAiBotsType0.from_dict(data)

                return ai_bots_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoEdgeUpdateResultAiBotsType0, data)

        ai_bots = _parse_ai_bots(d.pop("ai_bots"))

        seo_edge_update_result = cls(
            purge=purge,
            ai_bots=ai_bots,
        )

        seo_edge_update_result.additional_properties = d
        return seo_edge_update_result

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
