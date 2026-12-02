from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PanelAccess")


@_attrs_define
class PanelAccess:
    """Who may reach the server ops panels. Identity-first — at least one email or group must remain; the CIDR list is an
    optional extra network restriction on top.

        Attributes:
            allowed_emails (list[str]):
            allowed_groups (list[str]): Either an identity-provider group **path** as returned by `listPanelAccessGroups`
                (`/staff/billing-finance` — the form Cloudflare Access matches on when Keycloak is its OIDC provider) or a bare
                Cloudflare Access group name (`Zinn® Ops`). Anything else is a `422`.
            allowed_cidrs (list[str]):
    """

    allowed_emails: list[str]
    allowed_groups: list[str]
    allowed_cidrs: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed_emails = self.allowed_emails

        allowed_groups = self.allowed_groups

        allowed_cidrs = self.allowed_cidrs

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed_emails": allowed_emails,
                "allowed_groups": allowed_groups,
                "allowed_cidrs": allowed_cidrs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowed_emails = cast(list[str], d.pop("allowed_emails"))

        allowed_groups = cast(list[str], d.pop("allowed_groups"))

        allowed_cidrs = cast(list[str], d.pop("allowed_cidrs"))

        panel_access = cls(
            allowed_emails=allowed_emails,
            allowed_groups=allowed_groups,
            allowed_cidrs=allowed_cidrs,
        )

        panel_access.additional_properties = d
        return panel_access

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
