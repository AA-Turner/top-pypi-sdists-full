from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_audience import AdsAudience


T = TypeVar("T", bound="SyncAdsAudienceResponse202")


@_attrs_define
class SyncAdsAudienceResponse202:
    """
    Attributes:
        sync_started (bool):
        audience (AdsAudience): A customer's own Customer Match list (docs/1006 §72). Counts only, never an identifier.
    """

    sync_started: bool
    audience: AdsAudience
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sync_started = self.sync_started

        audience = self.audience.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sync_started": sync_started,
                "audience": audience,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_audience import AdsAudience  # noqa: PLC0415

        d = dict(src_dict)
        sync_started = d.pop("sync_started")

        audience = AdsAudience.from_dict(d.pop("audience"))

        sync_ads_audience_response_202 = cls(
            sync_started=sync_started,
            audience=audience,
        )

        sync_ads_audience_response_202.additional_properties = d
        return sync_ads_audience_response_202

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
