from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_site_agent_allowance import AiSiteAgentAllowance


T = TypeVar("T", bound="AiSiteAgentGrant")


@_attrs_define
class AiSiteAgentGrant:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        checks (int):
        allowance (AiSiteAgentAllowance):
    """

    id: UUID
    org_id: UUID
    checks: int
    allowance: AiSiteAgentAllowance
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        checks = self.checks

        allowance = self.allowance.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "checks": checks,
                "allowance": allowance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_site_agent_allowance import AiSiteAgentAllowance  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        checks = d.pop("checks")

        allowance = AiSiteAgentAllowance.from_dict(d.pop("allowance"))

        ai_site_agent_grant = cls(
            id=id,
            org_id=org_id,
            checks=checks,
            allowance=allowance,
        )

        ai_site_agent_grant.additional_properties = d
        return ai_site_agent_grant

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
