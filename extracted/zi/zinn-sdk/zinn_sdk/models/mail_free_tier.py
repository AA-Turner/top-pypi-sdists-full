from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_free_tier_unavailable_cause import MailFreeTierUnavailableCause

T = TypeVar("T", bound="MailFreeTier")


@_attrs_define
class MailFreeTier:
    """The free mailbox tier's policy and the arithmetic behind it. Every figure below the first two is **derived** from
    them and from the measured relay capacity.

        Attributes:
            available (bool): Whether free mailboxes are actually on offer. **Two measured legs, not a switch.** The first
                is *"does mail land on our own relay"* — true exactly when every mail hostname we publish sits under the relay's
                zone, because a mailbox served by an upstream platform is an account somebody bills us per seat for. The second
                is *"is there room for one more"*.

                ⛔ The second leg exists because the first alone lets an **operational** action make a **commercial** commitment
                silently: whoever repoints the MX is thinking about deliverability, not mailbox economics, and would otherwise
                switch on an unbounded free tier estate-wide as a side effect.

                ⛔ It gates the OFFER of a new free mailbox and **never an existing one**. Nothing here revokes, shrinks or stops
                delivering to a mailbox that already exists, and an organization that already holds mail keeps its allowance
                when the relay fills.
            unavailable_cause (MailFreeTierUnavailableCause): Which leg refused, so that two situations sharing one symptom
                stay distinguishable. `relay` means the mail hostnames are not ours — a routing decision. `headroom` means the
                relay is full — a capacity problem somebody must act on by adding a node or lowering the quota. Empty when free
                mailboxes are on offer. `relay` is reported first when both fail: there is no point buying storage for a tier
                the MX will not let you offer.
            reserve_percent (int): How much of the relay is held back from the free tier for the mail somebody is paying
                for. Free and paid mailboxes share one disk, and the failure this prevents is a paying customer's message
                bouncing off a relay filled by free accounts.
            offerable_bytes (int): Usable storage less the reserve — what the free tier may draw on.
            committed_bytes (int): Storage already promised to mailboxes on the relay — **every** mailbox, not only free
                ones, because a paid mailbox occupies the same disk.
            headroom_bytes (int): Offerable storage still unpromised. Negative when the relay is oversubscribed.
            unavailable_reason (str): Why free mailboxes are not on offer, in a sentence an operator can act on. Empty when
                `available` is true. Names our own configuration rather than any supplier.
            relay_zone (str): The apex of our own mail relay — the name `available` compares against.
            quota_mb (int): Per-mailbox size of a free mailbox, in MB.
            per_org_ceiling (int): How many free mailboxes one organization may hold. A ceiling rather than a target, and
                the only term a customer can move — which is what stops the offer running away.
            usable_bytes (int): Mail-available storage on one relay node, measured rather than assumed.
            node_monthly_eur (int): What one relay node costs per month.
            mailboxes_per_node (int): How many fully-used free mailboxes one node holds.
            orgs_per_node (int): How many organizations one node holds if every one fills its ceiling.
            worst_case_cost_per_mailbox_eur (float): What a free mailbox costs per month, fully used. **Worst case
                deliberately**: a figure computed from average fill is a claim about customer behaviour dressed as a cost, and
                it is wrong in the direction that fills a disk.
    """

    available: bool
    unavailable_cause: MailFreeTierUnavailableCause
    reserve_percent: int
    offerable_bytes: int
    committed_bytes: int
    headroom_bytes: int
    unavailable_reason: str
    relay_zone: str
    quota_mb: int
    per_org_ceiling: int
    usable_bytes: int
    node_monthly_eur: int
    mailboxes_per_node: int
    orgs_per_node: int
    worst_case_cost_per_mailbox_eur: float
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        unavailable_cause = self.unavailable_cause.value

        reserve_percent = self.reserve_percent

        offerable_bytes = self.offerable_bytes

        committed_bytes = self.committed_bytes

        headroom_bytes = self.headroom_bytes

        unavailable_reason = self.unavailable_reason

        relay_zone = self.relay_zone

        quota_mb = self.quota_mb

        per_org_ceiling = self.per_org_ceiling

        usable_bytes = self.usable_bytes

        node_monthly_eur = self.node_monthly_eur

        mailboxes_per_node = self.mailboxes_per_node

        orgs_per_node = self.orgs_per_node

        worst_case_cost_per_mailbox_eur = self.worst_case_cost_per_mailbox_eur

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "unavailable_cause": unavailable_cause,
                "reserve_percent": reserve_percent,
                "offerable_bytes": offerable_bytes,
                "committed_bytes": committed_bytes,
                "headroom_bytes": headroom_bytes,
                "unavailable_reason": unavailable_reason,
                "relay_zone": relay_zone,
                "quota_mb": quota_mb,
                "per_org_ceiling": per_org_ceiling,
                "usable_bytes": usable_bytes,
                "node_monthly_eur": node_monthly_eur,
                "mailboxes_per_node": mailboxes_per_node,
                "orgs_per_node": orgs_per_node,
                "worst_case_cost_per_mailbox_eur": worst_case_cost_per_mailbox_eur,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        unavailable_cause = MailFreeTierUnavailableCause(d.pop("unavailable_cause"))

        reserve_percent = d.pop("reserve_percent")

        offerable_bytes = d.pop("offerable_bytes")

        committed_bytes = d.pop("committed_bytes")

        headroom_bytes = d.pop("headroom_bytes")

        unavailable_reason = d.pop("unavailable_reason")

        relay_zone = d.pop("relay_zone")

        quota_mb = d.pop("quota_mb")

        per_org_ceiling = d.pop("per_org_ceiling")

        usable_bytes = d.pop("usable_bytes")

        node_monthly_eur = d.pop("node_monthly_eur")

        mailboxes_per_node = d.pop("mailboxes_per_node")

        orgs_per_node = d.pop("orgs_per_node")

        worst_case_cost_per_mailbox_eur = d.pop("worst_case_cost_per_mailbox_eur")

        mail_free_tier = cls(
            available=available,
            unavailable_cause=unavailable_cause,
            reserve_percent=reserve_percent,
            offerable_bytes=offerable_bytes,
            committed_bytes=committed_bytes,
            headroom_bytes=headroom_bytes,
            unavailable_reason=unavailable_reason,
            relay_zone=relay_zone,
            quota_mb=quota_mb,
            per_org_ceiling=per_org_ceiling,
            usable_bytes=usable_bytes,
            node_monthly_eur=node_monthly_eur,
            mailboxes_per_node=mailboxes_per_node,
            orgs_per_node=orgs_per_node,
            worst_case_cost_per_mailbox_eur=worst_case_cost_per_mailbox_eur,
        )

        mail_free_tier.additional_properties = d
        return mail_free_tier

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
