from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_zaraz_drift import AdsZarazDrift
    from ..models.ads_zaraz_skipped import AdsZarazSkipped
    from ..models.ads_zaraz_version import AdsZarazVersion


T = TypeVar("T", bound="AdsZarazActionResult")


@_attrs_define
class AdsZarazActionResult:
    """
    Attributes:
        drift (AdsZarazDrift):
        version (AdsZarazVersion):
        skipped (list[AdsZarazSkipped] | Unset):
    """

    drift: AdsZarazDrift
    version: AdsZarazVersion
    skipped: list[AdsZarazSkipped] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        drift = self.drift.to_dict()

        version = self.version.to_dict()

        skipped: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.skipped, Unset):
            skipped = []
            for skipped_item_data in self.skipped:
                skipped_item = skipped_item_data.to_dict()
                skipped.append(skipped_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "drift": drift,
                "version": version,
            }
        )
        if skipped is not UNSET:
            field_dict["skipped"] = skipped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_zaraz_drift import AdsZarazDrift  # noqa: PLC0415
        from ..models.ads_zaraz_skipped import AdsZarazSkipped  # noqa: PLC0415
        from ..models.ads_zaraz_version import AdsZarazVersion  # noqa: PLC0415

        d = dict(src_dict)
        drift = AdsZarazDrift.from_dict(d.pop("drift"))

        version = AdsZarazVersion.from_dict(d.pop("version"))

        _skipped = d.pop("skipped", UNSET)
        skipped: list[AdsZarazSkipped] | Unset = UNSET
        if _skipped is not UNSET:
            skipped = []
            for skipped_item_data in _skipped:
                skipped_item = AdsZarazSkipped.from_dict(skipped_item_data)

                skipped.append(skipped_item)

        ads_zaraz_action_result = cls(
            drift=drift,
            version=version,
            skipped=skipped,
        )

        ads_zaraz_action_result.additional_properties = d
        return ads_zaraz_action_result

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
