from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteBuilderTrial")


@_attrs_define
class SiteBuilderTrial:
    """The **one-time** free allowance for the AI site builder. One grant per organization, for ever — not monthly, and not
    per site.

    `granted` is true because the credit was actually posted to the ledger, not because a flag was set: it is enforced
    by a `UNIQUE(org_id, reference)` constraint on the credit table rather than by application code, so it cannot drift
    from the balance it describes. A client may therefore treat it as the authority on whether to offer the trial.

    Published on the AI summary rather than on a builder-specific endpoint so an organization-level surface (the
    dashboard Overview) can decide whether to show the offer from the one call it already makes, never one call per
    site.

        Attributes:
            granted (bool): Whether this organization has already received its free allowance.
            amount_micros (int): What the allowance is worth, USD micros (1 USD = 1,000,000). The grant lands on the
                ordinary AI credit balance and is spendable on any AI surface — there is one meter, and a ring-fenced trial
                balance would be a second meter wearing its name.
            builds (int): How many builds this organization has **published**. ⛔ Published, not drafted: "they tried it and
                shipped" and "they tried it and abandoned it" are different facts, and counting drafts reports the second as the
                first.
    """

    granted: bool
    amount_micros: int
    builds: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        granted = self.granted

        amount_micros = self.amount_micros

        builds = self.builds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "granted": granted,
                "amount_micros": amount_micros,
                "builds": builds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        granted = d.pop("granted")

        amount_micros = d.pop("amount_micros")

        builds = d.pop("builds")

        site_builder_trial = cls(
            granted=granted,
            amount_micros=amount_micros,
            builds=builds,
        )

        site_builder_trial.additional_properties = d
        return site_builder_trial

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
