from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_error_code import BulkErrorCode

T = TypeVar("T", bound="BulkJobPreviewSite")


@_attrs_define
class BulkJobPreviewSite:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        primary_domain (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-
            level domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        name (str):
        eligible (bool):
        reason (BulkErrorCode | None): Why this site cannot take the operation; `null` when it can.
        current (None | str): What this site has now, for an operation whose state is stored (`php_version`: a version
            such as `8.1`; `force_https`: `on` or `off`; `canonical_www`: `www` or `apex`; `country_lock`: `off`, or
            `allow:DE,GB` / `block:CN`, with a trailing `~` when verified search engines are NOT let through;
            `plugin_activate` / `plugin_deactivate`: `active` or `inactive`, read only from the installed-plugins listing
            fetched in the last two minutes, so a site with no recent listing or without the plugin is `null`). `null` for
            an ineligible site and for an operation with no stored state. Example: 8.1.
        will_be (None | str): What the job sets, in the same form as `current`; `null` when `current` is. Example: 8.3.
        already_set (bool): True when `current` already equals `will_be`, so the job changes nothing on this site.
    """

    site_id: UUID
    primary_domain: str
    name: str
    eligible: bool
    reason: BulkErrorCode | None
    current: None | str
    will_be: None | str
    already_set: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        name = self.name

        eligible = self.eligible

        reason: None | str
        if isinstance(self.reason, BulkErrorCode):
            reason = self.reason.value
        else:
            reason = self.reason

        current: None | str
        current = self.current

        will_be: None | str
        will_be = self.will_be

        already_set = self.already_set

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "name": name,
                "eligible": eligible,
                "reason": reason,
                "current": current,
                "will_be": will_be,
                "already_set": already_set,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        name = d.pop("name")

        eligible = d.pop("eligible")

        def _parse_reason(data: object) -> BulkErrorCode | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_0 = BulkErrorCode(data)

                return reason_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BulkErrorCode | None, data)

        reason = _parse_reason(d.pop("reason"))

        def _parse_current(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        current = _parse_current(d.pop("current"))

        def _parse_will_be(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        will_be = _parse_will_be(d.pop("will_be"))

        already_set = d.pop("already_set")

        bulk_job_preview_site = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            name=name,
            eligible=eligible,
            reason=reason,
            current=current,
            will_be=will_be,
            already_set=already_set,
        )

        bulk_job_preview_site.additional_properties = d
        return bulk_job_preview_site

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
