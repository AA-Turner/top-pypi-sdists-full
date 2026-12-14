from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_autopilot_anchor_profile_mix_type_1 import SeoAutopilotAnchorProfileMixType1
    from ..models.seo_autopilot_anchor_profile_top_item import SeoAutopilotAnchorProfileTopItem


T = TypeVar("T", bound="SeoAutopilotAnchorProfile")


@_attrs_define
class SeoAutopilotAnchorProfile:
    """
    Attributes:
        counted (bool): False when the read failed; then `mix` is null and `error` says why.
        mix (None | SeoAutopilotAnchorProfileMixType1): Shares of referring domains in whole percent (sum 100): branded
            (brand name or naked URL), keyword (exact or partial match of the brand's phrases), other (generic and image
            links). Null when no anchor was measured.
        top (list[SeoAutopilotAnchorProfileTopItem]): The top anchors by referring domains (up to 5).
        error (str | Unset):
        total (int | None | Unset): How many distinct anchors link to the site (the vendor's count).
    """

    counted: bool
    mix: None | SeoAutopilotAnchorProfileMixType1
    top: list[SeoAutopilotAnchorProfileTopItem]
    error: str | Unset = UNSET
    total: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_anchor_profile_mix_type_1 import SeoAutopilotAnchorProfileMixType1  # noqa: PLC0415

        counted = self.counted

        mix: dict[str, Any] | None
        if isinstance(self.mix, SeoAutopilotAnchorProfileMixType1):
            mix = self.mix.to_dict()
        else:
            mix = self.mix

        top = []
        for top_item_data in self.top:
            top_item = top_item_data.to_dict()
            top.append(top_item)

        error = self.error

        total: int | None | Unset
        if isinstance(self.total, Unset):
            total = UNSET
        else:
            total = self.total

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "counted": counted,
                "mix": mix,
                "top": top,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error
        if total is not UNSET:
            field_dict["total"] = total

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_anchor_profile_mix_type_1 import SeoAutopilotAnchorProfileMixType1  # noqa: PLC0415
        from ..models.seo_autopilot_anchor_profile_top_item import SeoAutopilotAnchorProfileTopItem  # noqa: PLC0415

        d = dict(src_dict)
        counted = d.pop("counted")

        def _parse_mix(data: object) -> None | SeoAutopilotAnchorProfileMixType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                mix_type_1 = SeoAutopilotAnchorProfileMixType1.from_dict(data)

                return mix_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotAnchorProfileMixType1, data)

        mix = _parse_mix(d.pop("mix"))

        top = []
        _top = d.pop("top")
        for top_item_data in _top:
            top_item = SeoAutopilotAnchorProfileTopItem.from_dict(top_item_data)

            top.append(top_item)

        error = d.pop("error", UNSET)

        def _parse_total(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total = _parse_total(d.pop("total", UNSET))

        seo_autopilot_anchor_profile = cls(
            counted=counted,
            mix=mix,
            top=top,
            error=error,
            total=total,
        )

        seo_autopilot_anchor_profile.additional_properties = d
        return seo_autopilot_anchor_profile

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
