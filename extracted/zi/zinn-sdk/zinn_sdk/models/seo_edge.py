from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_edge_ai_bots_type_0 import SeoEdgeAiBotsType0


T = TypeVar("T", bound="SeoEdge")


@_attrs_define
class SeoEdge:
    """
    Attributes:
        hosted (bool): The connected site is on Zinn® hosting in this org.
        cdn (str): The CDN tier serving it (`free`, `premium`, `byo`), or `none`.
        can_purge (bool):
        ai_bots (None | SeoEdgeAiBotsType0):
        site_id (UUID | Unset):
        domain (str | Unset):
    """

    hosted: bool
    cdn: str
    can_purge: bool
    ai_bots: None | SeoEdgeAiBotsType0
    site_id: UUID | Unset = UNSET
    domain: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_edge_ai_bots_type_0 import SeoEdgeAiBotsType0  # noqa: PLC0415

        hosted = self.hosted

        cdn = self.cdn

        can_purge = self.can_purge

        ai_bots: dict[str, Any] | None
        if isinstance(self.ai_bots, SeoEdgeAiBotsType0):
            ai_bots = self.ai_bots.to_dict()
        else:
            ai_bots = self.ai_bots

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        domain = self.domain

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hosted": hosted,
                "cdn": cdn,
                "can_purge": can_purge,
                "ai_bots": ai_bots,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if domain is not UNSET:
            field_dict["domain"] = domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_edge_ai_bots_type_0 import SeoEdgeAiBotsType0  # noqa: PLC0415

        d = dict(src_dict)
        hosted = d.pop("hosted")

        cdn = d.pop("cdn")

        can_purge = d.pop("can_purge")

        def _parse_ai_bots(data: object) -> None | SeoEdgeAiBotsType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ai_bots_type_0 = SeoEdgeAiBotsType0.from_dict(data)

                return ai_bots_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoEdgeAiBotsType0, data)

        ai_bots = _parse_ai_bots(d.pop("ai_bots"))

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        domain = d.pop("domain", UNSET)

        seo_edge = cls(
            hosted=hosted,
            cdn=cdn,
            can_purge=can_purge,
            ai_bots=ai_bots,
            site_id=site_id,
            domain=domain,
        )

        seo_edge.additional_properties = d
        return seo_edge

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
