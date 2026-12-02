from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_email_routing_address import DomainEmailRoutingAddress
    from ..models.domain_email_routing_dns_record import DomainEmailRoutingDnsRecord
    from ..models.domain_email_routing_impact import DomainEmailRoutingImpact
    from ..models.domain_email_routing_rule import DomainEmailRoutingRule


T = TypeVar("T", bound="DomainEmailRouting")


@_attrs_define
class DomainEmailRouting:
    """
    Attributes:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str):  Example: example.com.
        supported (bool):  Example: True.
        enabled (bool):  Example: False.
        status (str): The provider's own word for the zone's state. Displayed, never branched on. Example: unconfigured.
        dns_ready (bool): Whether the provider reports the required DNS actually live. Distinct from `enabled` — a zone
            can be switched on with its `MX` not yet resolving. Example: False.
        plan (list[DomainEmailRoutingDnsRecord]):
        rules (list[DomainEmailRoutingRule]):
        catch_all (DomainEmailRoutingRule | None):
        addresses (list[DomainEmailRoutingAddress]):
        addresses_readable (bool): `false` when the credential could not list destination addresses — a scope a
            customer's own token may legitimately lack. Separate from an empty `addresses` list, because an empty list means
            both and only one of them is actionable. Example: True.
        rules_readable (bool): `false` when the credential could not list the forwarding rules. `Zone → Email Routing
            Rules` is a **separate** Cloudflare permission from the one that reads the zone's routing status and its DNS
            plan, so a token can legitimately answer this endpoint with a complete `status`, a complete `plan` and no
            `rules` at all.

            ⛔ Separate from an empty `rules` array for the same reason `addresses_readable` is, and it matters more here:
            "this domain forwards no mail" is exactly what a customer would conclude before switching routing off. When this
            is `false` the `rules` and `catch_all` fields carry no information and must not be rendered as an empty rule
            set. Example: True.
        status_readable (bool): `false` when the credential could not read the zone's routing **settings** — the half
            that supplies `enabled`, `status`, `dns_ready` and `plan`. On Cloudflare this is a different permission from the
            one that lists forwarding rules, measured 2026-08-31: a token holding only the rules group reads the rule list
            on every attempt and the settings endpoint on none.

            ⛔ When this is `false`, `enabled` is `false` because it is **unknown**, not because routing is off, and `plan`
            is empty because it could not be read rather than because nothing would change. A client must render "we could
            not read this" and must not offer the enable action as safe — `impact` is `unreadable` in this state for exactly
            that reason, so enabling still requires the typed confirmation. Example: True.
        impact (DomainEmailRoutingImpact): What turning routing on would replace, measured against the zone's live
            records.
    """

    domain_id: UUID
    fqdn: str
    supported: bool
    enabled: bool
    status: str
    dns_ready: bool
    plan: list[DomainEmailRoutingDnsRecord]
    rules: list[DomainEmailRoutingRule]
    catch_all: DomainEmailRoutingRule | None
    addresses: list[DomainEmailRoutingAddress]
    addresses_readable: bool
    rules_readable: bool
    status_readable: bool
    impact: DomainEmailRoutingImpact
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.domain_email_routing_rule import DomainEmailRoutingRule  # noqa: PLC0415

        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        supported = self.supported

        enabled = self.enabled

        status = self.status

        dns_ready = self.dns_ready

        plan = []
        for plan_item_data in self.plan:
            plan_item = plan_item_data.to_dict()
            plan.append(plan_item)

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        catch_all: dict[str, Any] | None
        if isinstance(self.catch_all, DomainEmailRoutingRule):
            catch_all = self.catch_all.to_dict()
        else:
            catch_all = self.catch_all

        addresses = []
        for addresses_item_data in self.addresses:
            addresses_item = addresses_item_data.to_dict()
            addresses.append(addresses_item)

        addresses_readable = self.addresses_readable

        rules_readable = self.rules_readable

        status_readable = self.status_readable

        impact = self.impact.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "fqdn": fqdn,
                "supported": supported,
                "enabled": enabled,
                "status": status,
                "dns_ready": dns_ready,
                "plan": plan,
                "rules": rules,
                "catch_all": catch_all,
                "addresses": addresses,
                "addresses_readable": addresses_readable,
                "rules_readable": rules_readable,
                "status_readable": status_readable,
                "impact": impact,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_email_routing_address import DomainEmailRoutingAddress  # noqa: PLC0415
        from ..models.domain_email_routing_dns_record import DomainEmailRoutingDnsRecord  # noqa: PLC0415
        from ..models.domain_email_routing_impact import DomainEmailRoutingImpact  # noqa: PLC0415
        from ..models.domain_email_routing_rule import DomainEmailRoutingRule  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        supported = d.pop("supported")

        enabled = d.pop("enabled")

        status = d.pop("status")

        dns_ready = d.pop("dns_ready")

        plan = []
        _plan = d.pop("plan")
        for plan_item_data in _plan:
            plan_item = DomainEmailRoutingDnsRecord.from_dict(plan_item_data)

            plan.append(plan_item)

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = DomainEmailRoutingRule.from_dict(rules_item_data)

            rules.append(rules_item)

        def _parse_catch_all(data: object) -> DomainEmailRoutingRule | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                catch_all_type_1 = DomainEmailRoutingRule.from_dict(data)

                return catch_all_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DomainEmailRoutingRule | None, data)

        catch_all = _parse_catch_all(d.pop("catch_all"))

        addresses = []
        _addresses = d.pop("addresses")
        for addresses_item_data in _addresses:
            addresses_item = DomainEmailRoutingAddress.from_dict(addresses_item_data)

            addresses.append(addresses_item)

        addresses_readable = d.pop("addresses_readable")

        rules_readable = d.pop("rules_readable")

        status_readable = d.pop("status_readable")

        impact = DomainEmailRoutingImpact.from_dict(d.pop("impact"))

        domain_email_routing = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            supported=supported,
            enabled=enabled,
            status=status,
            dns_ready=dns_ready,
            plan=plan,
            rules=rules,
            catch_all=catch_all,
            addresses=addresses,
            addresses_readable=addresses_readable,
            rules_readable=rules_readable,
            status_readable=status_readable,
            impact=impact,
        )

        domain_email_routing.additional_properties = d
        return domain_email_routing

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
