from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_cart_plan_domain_mode import PublicCartPlanDomainMode

T = TypeVar("T", bound="PublicCartPlanDomain")


@_attrs_define
class PublicCartPlanDomain:
    """Which domain a hosting plan is being bought for. ⚖️ The owner's complaint, twice: *"I still do not see when adding
    hosting there is an option to use a domain from us or another provider or to register a new domain for the service
    at the same time."*

    Two modes, because those are the two an ANONYMOUS visitor can give. The third branch — "use a domain we already hold
    for you" — needs an account to mean anything and is offered in the dashboard's site-create flow instead.

        Attributes:
            mode (PublicCartPlanDomainMode): `register` — the domain is being registered in THIS basket. The `fqdn` must
                match a `domain_register` item already in the cart; anything else is a `422`, so a plan line can never carry a
                claim the order does not deliver.

                `external` — the buyer already owns the name somewhere else. Recorded as stated: whether they can delegate it is
                settled by `POST /v1/domains/connect`, which returns the delegation to set. Asking an unauthenticated endpoint
                to prove ownership is both a rate-limit surface and the wrong question.
            fqdn (str): The full domain name, lower-cased and without a trailing dot.
    """

    mode: PublicCartPlanDomainMode
    fqdn: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        fqdn = self.fqdn

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "fqdn": fqdn,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = PublicCartPlanDomainMode(d.pop("mode"))

        fqdn = d.pop("fqdn")

        public_cart_plan_domain = cls(
            mode=mode,
            fqdn=fqdn,
        )

        public_cart_plan_domain.additional_properties = d
        return public_cart_plan_domain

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
