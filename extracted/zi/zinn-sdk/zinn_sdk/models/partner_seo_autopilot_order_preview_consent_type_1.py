from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerSeoAutopilotOrderPreviewConsentType1")


@_attrs_define
class PartnerSeoAutopilotOrderPreviewConsentType1:
    """
    Attributes:
        site_changes (bool):
        text_version (None | str):
        consent_at (datetime.datetime | None):
    """

    site_changes: bool
    text_version: None | str
    consent_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_changes = self.site_changes

        text_version: None | str
        text_version = self.text_version

        consent_at: None | str
        if isinstance(self.consent_at, datetime.datetime):
            consent_at = self.consent_at.isoformat()
        else:
            consent_at = self.consent_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_changes": site_changes,
                "text_version": text_version,
                "consent_at": consent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_changes = d.pop("site_changes")

        def _parse_text_version(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        text_version = _parse_text_version(d.pop("text_version"))

        def _parse_consent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                consent_at_type_0 = datetime.datetime.fromisoformat(data)

                return consent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        consent_at = _parse_consent_at(d.pop("consent_at"))

        partner_seo_autopilot_order_preview_consent_type_1 = cls(
            site_changes=site_changes,
            text_version=text_version,
            consent_at=consent_at,
        )

        partner_seo_autopilot_order_preview_consent_type_1.additional_properties = d
        return partner_seo_autopilot_order_preview_consent_type_1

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
