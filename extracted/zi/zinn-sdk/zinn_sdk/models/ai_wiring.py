from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiWiring")


@_attrs_define
class AiWiring:
    """How the LLM layer is configured. Contains no credentials — only whether each one is present (CLAUDE.md 2.4).

    Attributes:
        configured (bool): A provider API key is present. False means nothing can be translated.
        via_gateway (bool): Calls route through the Cloudflare AI Gateway (ADR 0008). False means they go direct to the
            provider, losing caching, cost analytics and rate limiting.
        gateway_id (str): The named gateway, e.g. zinn-engine.
        gateway_authenticated (bool): A gateway token is configured (cf-aig-authorization).
        primary_model (str):
        escalation_model (str): Model a truncated or rejected translation is retried on.
        echo_fallback_allowed (bool): Development-only switch permitting the echo translator, which returns English for
            every locale. Must be false in any deployed environment.
    """

    configured: bool
    via_gateway: bool
    gateway_id: str
    gateway_authenticated: bool
    primary_model: str
    escalation_model: str
    echo_fallback_allowed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        via_gateway = self.via_gateway

        gateway_id = self.gateway_id

        gateway_authenticated = self.gateway_authenticated

        primary_model = self.primary_model

        escalation_model = self.escalation_model

        echo_fallback_allowed = self.echo_fallback_allowed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "via_gateway": via_gateway,
                "gateway_id": gateway_id,
                "gateway_authenticated": gateway_authenticated,
                "primary_model": primary_model,
                "escalation_model": escalation_model,
                "echo_fallback_allowed": echo_fallback_allowed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        configured = d.pop("configured")

        via_gateway = d.pop("via_gateway")

        gateway_id = d.pop("gateway_id")

        gateway_authenticated = d.pop("gateway_authenticated")

        primary_model = d.pop("primary_model")

        escalation_model = d.pop("escalation_model")

        echo_fallback_allowed = d.pop("echo_fallback_allowed")

        ai_wiring = cls(
            configured=configured,
            via_gateway=via_gateway,
            gateway_id=gateway_id,
            gateway_authenticated=gateway_authenticated,
            primary_model=primary_model,
            escalation_model=escalation_model,
            echo_fallback_allowed=echo_fallback_allowed,
        )

        ai_wiring.additional_properties = d
        return ai_wiring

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
