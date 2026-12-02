from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_settings_kinds_item import AdsTrackingSettingsKindsItem
from ..models.ads_tracking_settings_recovery_mode import AdsTrackingSettingsRecoveryMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_tracking_settings_upload_actions import AdsTrackingSettingsUploadActions


T = TypeVar("T", bound="AdsTrackingSettings")


@_attrs_define
class AdsTrackingSettings:
    """One ad account's tracking-truth settings (docs/1006 §21).

    Attributes:
        compare_actions (list[str] | Unset): Network actions that stand for these outcomes; empty = every PRIMARY one.
        upload_actions (AdsTrackingSettingsUploadActions | Unset): {kind: action} — where a missed outcome of that kind
            is uploaded.
        recovery_mode (AdsTrackingSettingsRecoveryMode | Unset):
        site_url (str | Unset):
        kinds (list[AdsTrackingSettingsKindsItem] | Unset): Outcome kinds the tracking-truth check compares (empty =
            every kind but activation, which is uploaded and never tagged — za-154 — and free_listing, which goes to a
            secondary action outside the Conversions column).
    """

    compare_actions: list[str] | Unset = UNSET
    upload_actions: AdsTrackingSettingsUploadActions | Unset = UNSET
    recovery_mode: AdsTrackingSettingsRecoveryMode | Unset = UNSET
    site_url: str | Unset = UNSET
    kinds: list[AdsTrackingSettingsKindsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        compare_actions: list[str] | Unset = UNSET
        if not isinstance(self.compare_actions, Unset):
            compare_actions = self.compare_actions

        upload_actions: dict[str, Any] | Unset = UNSET
        if not isinstance(self.upload_actions, Unset):
            upload_actions = self.upload_actions.to_dict()

        recovery_mode: str | Unset = UNSET
        if not isinstance(self.recovery_mode, Unset):
            recovery_mode = self.recovery_mode.value

        site_url = self.site_url

        kinds: list[str] | Unset = UNSET
        if not isinstance(self.kinds, Unset):
            kinds = []
            for kinds_item_data in self.kinds:
                kinds_item = kinds_item_data.value
                kinds.append(kinds_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if compare_actions is not UNSET:
            field_dict["compare_actions"] = compare_actions
        if upload_actions is not UNSET:
            field_dict["upload_actions"] = upload_actions
        if recovery_mode is not UNSET:
            field_dict["recovery_mode"] = recovery_mode
        if site_url is not UNSET:
            field_dict["site_url"] = site_url
        if kinds is not UNSET:
            field_dict["kinds"] = kinds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_settings_upload_actions import AdsTrackingSettingsUploadActions  # noqa: PLC0415

        d = dict(src_dict)
        compare_actions = cast(list[str], d.pop("compare_actions", UNSET))

        _upload_actions = d.pop("upload_actions", UNSET)
        upload_actions: AdsTrackingSettingsUploadActions | Unset
        if isinstance(_upload_actions, Unset):
            upload_actions = UNSET
        else:
            upload_actions = AdsTrackingSettingsUploadActions.from_dict(_upload_actions)

        _recovery_mode = d.pop("recovery_mode", UNSET)
        recovery_mode: AdsTrackingSettingsRecoveryMode | Unset
        if isinstance(_recovery_mode, Unset):
            recovery_mode = UNSET
        else:
            recovery_mode = AdsTrackingSettingsRecoveryMode(_recovery_mode)

        site_url = d.pop("site_url", UNSET)

        _kinds = d.pop("kinds", UNSET)
        kinds: list[AdsTrackingSettingsKindsItem] | Unset = UNSET
        if _kinds is not UNSET:
            kinds = []
            for kinds_item_data in _kinds:
                kinds_item = AdsTrackingSettingsKindsItem(kinds_item_data)

                kinds.append(kinds_item)

        ads_tracking_settings = cls(
            compare_actions=compare_actions,
            upload_actions=upload_actions,
            recovery_mode=recovery_mode,
            site_url=site_url,
            kinds=kinds,
        )

        ads_tracking_settings.additional_properties = d
        return ads_tracking_settings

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
