from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_allowance_source import MailAllowanceSource
from ..models.mail_provider import MailProvider

T = TypeVar("T", bound="MailAllowance")


@_attrs_define
class MailAllowance:
    """What the governing plan grants for mailboxes. `included: false` is a real answer, not an error — the organization
    has a plan and the plan does not cover email.

        Attributes:
            offered_providers (list[MailProvider]): The providers this organization may set a domain up on, in picker order
                — **the one producer of the white-label rule** (W40-MAIL). `zinn` is absent, not disabled, for an organization
                under a `white_label` entitlement or beneath a reseller that holds one: mailboxes on our product carry our
                hostnames, and the card that names it on a reseller's client panel is itself the leak. The create and switch
                endpoints refuse from the same function, so the picker and the API cannot disagree.
            included (bool): Whether the plan includes mailboxes at an operable size.
            box_quota_mb (int): Per-mailbox size in MB. `0` means no per-mailbox cap.
            mailbox_limit (int): Mailboxes allowed per domain; `-1` is uncapped. The **smaller** of the plan's `mailboxes`
                grant and the platform abuse ceiling: a plan may lower it, and a generous plan can never raise it.
            source (MailAllowanceSource): Where the allowance came from. `domain` means **the domain itself grants it** — it
                is registered with us or was transferred in, so its mailboxes are free whatever the organization's hosting plan
                says (owner ruling 2026-08-16). That value can only appear when the request supplied `fqdn`, because it is a
                fact about one hostname rather than about the organization.

                `free` is the **last** answer, reached only when the plan and the domain have both declined: mailboxes on our
                own relay cost storage rather than a per-seat licence, so they are given rather than sold. It is deliberately
                last — a free tier that won would silently shrink a large paid mailbox to the free quota, invisibly, because
                mail would go on working. It appears only where our own relay actually serves the mail; where an upstream
                platform bills us per account there is nothing free to give, and the organization resolves to no allowance at
                all.

                `staff_arranged` is a staff grant on a custom plan. `own_server` means the domain's site is on **the customer's
                own managed server** and its mail runs ON that server: included, no mailbox ceiling (`mailbox_limit` -1) and no
                per-mailbox cap, never billed (owner ruling 2026-11-22). It is checked first and needs `fqdn`.
    """

    offered_providers: list[MailProvider]
    included: bool
    box_quota_mb: int
    mailbox_limit: int
    source: MailAllowanceSource
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offered_providers = []
        for offered_providers_item_data in self.offered_providers:
            offered_providers_item = offered_providers_item_data.value
            offered_providers.append(offered_providers_item)

        included = self.included

        box_quota_mb = self.box_quota_mb

        mailbox_limit = self.mailbox_limit

        source = self.source.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offered_providers": offered_providers,
                "included": included,
                "box_quota_mb": box_quota_mb,
                "mailbox_limit": mailbox_limit,
                "source": source,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        offered_providers = []
        _offered_providers = d.pop("offered_providers")
        for offered_providers_item_data in _offered_providers:
            offered_providers_item = MailProvider(offered_providers_item_data)

            offered_providers.append(offered_providers_item)

        included = d.pop("included")

        box_quota_mb = d.pop("box_quota_mb")

        mailbox_limit = d.pop("mailbox_limit")

        source = MailAllowanceSource(d.pop("source"))

        mail_allowance = cls(
            offered_providers=offered_providers,
            included=included,
            box_quota_mb=box_quota_mb,
            mailbox_limit=mailbox_limit,
            source=source,
        )

        mail_allowance.additional_properties = d
        return mail_allowance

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
