from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_ai_settings_update_digest_cadence import AgencyBoardAiSettingsUpdateDigestCadence
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardAiSettingsUpdate")


@_attrs_define
class AgencyBoardAiSettingsUpdate:
    """
    Attributes:
        auto_triage (bool | Unset):
        auto_triage_applies (bool | Unset):
        digest_cadence (AgencyBoardAiSettingsUpdateDigestCadence | Unset):
        digest_hour_utc (int | Unset):
        preferred_provider (str | Unset):
        preferred_model (str | Unset):
    """

    auto_triage: bool | Unset = UNSET
    auto_triage_applies: bool | Unset = UNSET
    digest_cadence: AgencyBoardAiSettingsUpdateDigestCadence | Unset = UNSET
    digest_hour_utc: int | Unset = UNSET
    preferred_provider: str | Unset = UNSET
    preferred_model: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto_triage = self.auto_triage

        auto_triage_applies = self.auto_triage_applies

        digest_cadence: str | Unset = UNSET
        if not isinstance(self.digest_cadence, Unset):
            digest_cadence = self.digest_cadence.value

        digest_hour_utc = self.digest_hour_utc

        preferred_provider = self.preferred_provider

        preferred_model = self.preferred_model

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if auto_triage is not UNSET:
            field_dict["auto_triage"] = auto_triage
        if auto_triage_applies is not UNSET:
            field_dict["auto_triage_applies"] = auto_triage_applies
        if digest_cadence is not UNSET:
            field_dict["digest_cadence"] = digest_cadence
        if digest_hour_utc is not UNSET:
            field_dict["digest_hour_utc"] = digest_hour_utc
        if preferred_provider is not UNSET:
            field_dict["preferred_provider"] = preferred_provider
        if preferred_model is not UNSET:
            field_dict["preferred_model"] = preferred_model

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_triage = d.pop("auto_triage", UNSET)

        auto_triage_applies = d.pop("auto_triage_applies", UNSET)

        _digest_cadence = d.pop("digest_cadence", UNSET)
        digest_cadence: AgencyBoardAiSettingsUpdateDigestCadence | Unset
        if isinstance(_digest_cadence, Unset):
            digest_cadence = UNSET
        else:
            digest_cadence = AgencyBoardAiSettingsUpdateDigestCadence(_digest_cadence)

        digest_hour_utc = d.pop("digest_hour_utc", UNSET)

        preferred_provider = d.pop("preferred_provider", UNSET)

        preferred_model = d.pop("preferred_model", UNSET)

        agency_board_ai_settings_update = cls(
            auto_triage=auto_triage,
            auto_triage_applies=auto_triage_applies,
            digest_cadence=digest_cadence,
            digest_hour_utc=digest_hour_utc,
            preferred_provider=preferred_provider,
            preferred_model=preferred_model,
        )

        agency_board_ai_settings_update.additional_properties = d
        return agency_board_ai_settings_update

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
