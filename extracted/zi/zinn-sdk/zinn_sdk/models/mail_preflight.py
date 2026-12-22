from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_preflight_reason_code import MailPreflightReasonCode

T = TypeVar("T", bound="MailPreflight")


@_attrs_define
class MailPreflight:
    """What publishing our mail records into this domain's zone **would** find and remove.

    Computed by the same policy function the mutating call and the provisioning workflow use, so a preview and the
    action it previews cannot disagree. Nothing here names the mail backend: `reason` is authored copy, and the record
    strings are the customer's own zone contents.

        Attributes:
            domain (str): The domain that was checked, normalised.
            safe (bool): Whether an apply would proceed without the override flag. `false` means `POST /v1/mail/services`
                returns 409 unless the customer confirms.
            existing_apex_mx (list[str]): Every apex `MX` currently published, in the order DNS returned them.
            foreign_mx (list[str]): The apex `MX` targets that are not ours to replace — the reason for a refusal, and the
                list the customer must see before confirming an override.
            foreign_spf_includes (list[str]): `include:` mechanisms in the current SPF that the new record would drop.
            would_delete (list[str]): Records the apply would remove or replace, as `"NAME TYPE VALUE"`.
            zone_unreadable (bool): The zone could not be read at all — never `safe`. Distinct from "read it, found
                nothing", because the two need different copy: one is "we cannot see your DNS", the other is "your domain has no
                email today".
            reason (str): Customer-grade English describing what was found. English only: a client shows its own translated
                copy for `reason_code` and keeps this for logs and support.
            reason_code (MailPreflightReasonCode): What was found, as a stable code the client translates: `ready` (no mail
                anywhere else, safe), `already_ours` (already points here, safe), `foreign_mx` (live mail elsewhere would be
                replaced), `zone_unreadable` (the zone could not be read), `no_nameservers` (the domain has no public
                nameservers, so it receives no mail and cannot be set up yet), `has_mail_service` (the domain already has a live
                mail service in this organisation; one per domain, so open that one). `has_mail_service` wins over every zone
                code and refuses set-up even when `safe` is true; `safe` stays the zone's own answer.
            warnings (list[str]): Non-blocking observations about the zone.
    """

    domain: str
    safe: bool
    existing_apex_mx: list[str]
    foreign_mx: list[str]
    foreign_spf_includes: list[str]
    would_delete: list[str]
    zone_unreadable: bool
    reason: str
    reason_code: MailPreflightReasonCode
    warnings: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        safe = self.safe

        existing_apex_mx = self.existing_apex_mx

        foreign_mx = self.foreign_mx

        foreign_spf_includes = self.foreign_spf_includes

        would_delete = self.would_delete

        zone_unreadable = self.zone_unreadable

        reason = self.reason

        reason_code = self.reason_code.value

        warnings = self.warnings

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "safe": safe,
                "existing_apex_mx": existing_apex_mx,
                "foreign_mx": foreign_mx,
                "foreign_spf_includes": foreign_spf_includes,
                "would_delete": would_delete,
                "zone_unreadable": zone_unreadable,
                "reason": reason,
                "reason_code": reason_code,
                "warnings": warnings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        safe = d.pop("safe")

        existing_apex_mx = cast(list[str], d.pop("existing_apex_mx"))

        foreign_mx = cast(list[str], d.pop("foreign_mx"))

        foreign_spf_includes = cast(list[str], d.pop("foreign_spf_includes"))

        would_delete = cast(list[str], d.pop("would_delete"))

        zone_unreadable = d.pop("zone_unreadable")

        reason = d.pop("reason")

        reason_code = MailPreflightReasonCode(d.pop("reason_code"))

        warnings = cast(list[str], d.pop("warnings"))

        mail_preflight = cls(
            domain=domain,
            safe=safe,
            existing_apex_mx=existing_apex_mx,
            foreign_mx=foreign_mx,
            foreign_spf_includes=foreign_spf_includes,
            would_delete=would_delete,
            zone_unreadable=zone_unreadable,
            reason=reason,
            reason_code=reason_code,
            warnings=warnings,
        )

        mail_preflight.additional_properties = d
        return mail_preflight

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
