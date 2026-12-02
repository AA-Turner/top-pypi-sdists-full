from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_visibility_source import AdminVisibilitySource
    from ..models.admin_visibility_view import AdminVisibilityView


T = TypeVar("T", bound="AdminVisibilityEnvelope")


@_attrs_define
class AdminVisibilityEnvelope:
    """Staff visibility of one customer (W37-BS). The three counts are **derived from `sources`**, never carried alongside
    them — a hand-maintained summary beside its own payload is the shape that agrees with itself while the payload is
    wrong.

        Attributes:
            org_id (str):
            org_name (str):
            sources (list[AdminVisibilitySource]):
            readable (int): Sources whose read succeeded.
            forbidden (int): Sources this principal may not read.
            unavailable (int): Sources whose read raised.
            recent_views (list[AdminVisibilityView]): The last privileged looks at this customer, newest first — so "who has
                been looking at this customer's credentials" is answered on the screen where the looking happens (§2.4).
    """

    org_id: str
    org_name: str
    sources: list[AdminVisibilitySource]
    readable: int
    forbidden: int
    unavailable: int
    recent_views: list[AdminVisibilityView]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = self.org_id

        org_name = self.org_name

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        readable = self.readable

        forbidden = self.forbidden

        unavailable = self.unavailable

        recent_views = []
        for recent_views_item_data in self.recent_views:
            recent_views_item = recent_views_item_data.to_dict()
            recent_views.append(recent_views_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "sources": sources,
                "readable": readable,
                "forbidden": forbidden,
                "unavailable": unavailable,
                "recent_views": recent_views,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_visibility_source import AdminVisibilitySource  # noqa: PLC0415
        from ..models.admin_visibility_view import AdminVisibilityView  # noqa: PLC0415

        d = dict(src_dict)
        org_id = d.pop("org_id")

        org_name = d.pop("org_name")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = AdminVisibilitySource.from_dict(sources_item_data)

            sources.append(sources_item)

        readable = d.pop("readable")

        forbidden = d.pop("forbidden")

        unavailable = d.pop("unavailable")

        recent_views = []
        _recent_views = d.pop("recent_views")
        for recent_views_item_data in _recent_views:
            recent_views_item = AdminVisibilityView.from_dict(recent_views_item_data)

            recent_views.append(recent_views_item)

        admin_visibility_envelope = cls(
            org_id=org_id,
            org_name=org_name,
            sources=sources,
            readable=readable,
            forbidden=forbidden,
            unavailable=unavailable,
            recent_views=recent_views,
        )

        admin_visibility_envelope.additional_properties = d
        return admin_visibility_envelope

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
