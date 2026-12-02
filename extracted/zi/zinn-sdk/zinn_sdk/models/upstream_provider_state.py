from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.upstream_provider_state_feed import UpstreamProviderStateFeed
from ..models.upstream_provider_state_state import UpstreamProviderStateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpstreamProviderState")


@_attrs_define
class UpstreamProviderState:
    """One upstream supplier's last self-reported health, for STAFF (W29-A, 2026-08-26).

    ⭐ Three states matter here, not two: the supplier is fine, we could not read it, and **the supplier publishes
    nothing machine-readable at all**. Three of the fourteen registered suppliers are the third kind — measured
    2026-08-26, with the probe recorded in `feed_note` — and they sit at `unknown` for ever by design. An operator has a
    different action for each of the three, so they are three states.

        Attributes:
            provider (str): The stable registry key a consumer addresses this supplier by.

                ⛔⛔ **The examples that used to be here named two suppliers the owner ruled must never be disclosed, and `brand-
                gate.py` caught it — in the OpenAPI spec, which is a PUBLISHED customer-facing document.** That is this very
                schema's own subject committed by the lane that added it, one field above `vendor`, while writing the paragraph
                forbidding it (§2.24 — the repair is drawn from the same well as the defect, and the moment of repair is when
                you are least able to see it). Do not re-add illustrative keys here: some of them are the forbidden strings.
            vendor (str): ⛔ **STAFF-ONLY.** The real company. It is here so an operator knows whose support desk to open a
                ticket with; rendering it to a customer breaks §2.6 and the owner's 2026-08-26 ruling.
            disclosable (bool): Whether `public_label` may be published. ⭐ Defaults to **false** in the model, so a supplier
                nobody has classified is anonymous rather than named.
            component (str): The public board row this supplier's health rolls up onto, or `""` for one that is tracked for
                staff and deliberately colours no public row (the registrar publishes nothing, so a row for it could only ever
                read `unknown` for ever).
            state (UpstreamProviderStateState): ⛔ `unknown` is **never** a synonym for healthy. It means never polled, poll
                failed, reading stale, or a word this version does not recognise.
            feed (UpstreamProviderStateFeed): How this supplier publishes. ⛔ `none` is a MEASUREMENT, not a gap — see
                `feed_note`.
            first_party (bool): Whether WE call this supplier. Only first-party suppliers colour their component row and
                only they can auto-raise an incident — a supplier only BYO-key customers use being down is not an outage of our
                product, though its holder is still owed the name.
            public_label (str | Unset): What a CUSTOMER is shown, or `""` when this supplier may not be named at all. ⚠️ Not
                necessarily the company: the SEO data supplier's public label is **"SEO Data API"** — a name for the capability
                — by owner ruling.
            headline (str | Unset): ⛔ **STAFF-ONLY.** The supplier's own wording. Never published — the public row gets a
                colour and, where permitted, a name.
            feed_note (str | Unset): When `feed` is `none`, what was probed and what came back. ⛔ Without it, "no feed" is
                indistinguishable from "nobody looked".
            unhealthy_since (datetime.datetime | None | Unset): When this supplier stopped being operational, or `null`
                while it is fine. ⭐ The dwell clock the auto-raised incident publishes from, so what an operator sees is what
                the publisher decided from.
            checked_at (datetime.datetime | None | Unset): ⛔ `null` means **we have never once polled this supplier** — a
                different fact from a stale timestamp, and one that wants a different action.
    """

    provider: str
    vendor: str
    disclosable: bool
    component: str
    state: UpstreamProviderStateState
    feed: UpstreamProviderStateFeed
    first_party: bool
    public_label: str | Unset = UNSET
    headline: str | Unset = UNSET
    feed_note: str | Unset = UNSET
    unhealthy_since: datetime.datetime | None | Unset = UNSET
    checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        vendor = self.vendor

        disclosable = self.disclosable

        component = self.component

        state = self.state.value

        feed = self.feed.value

        first_party = self.first_party

        public_label = self.public_label

        headline = self.headline

        feed_note = self.feed_note

        unhealthy_since: None | str | Unset
        if isinstance(self.unhealthy_since, Unset):
            unhealthy_since = UNSET
        elif isinstance(self.unhealthy_since, datetime.datetime):
            unhealthy_since = self.unhealthy_since.isoformat()
        else:
            unhealthy_since = self.unhealthy_since

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "vendor": vendor,
                "disclosable": disclosable,
                "component": component,
                "state": state,
                "feed": feed,
                "first_party": first_party,
            }
        )
        if public_label is not UNSET:
            field_dict["public_label"] = public_label
        if headline is not UNSET:
            field_dict["headline"] = headline
        if feed_note is not UNSET:
            field_dict["feed_note"] = feed_note
        if unhealthy_since is not UNSET:
            field_dict["unhealthy_since"] = unhealthy_since
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        vendor = d.pop("vendor")

        disclosable = d.pop("disclosable")

        component = d.pop("component")

        state = UpstreamProviderStateState(d.pop("state"))

        feed = UpstreamProviderStateFeed(d.pop("feed"))

        first_party = d.pop("first_party")

        public_label = d.pop("public_label", UNSET)

        headline = d.pop("headline", UNSET)

        feed_note = d.pop("feed_note", UNSET)

        def _parse_unhealthy_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unhealthy_since_type_0 = datetime.datetime.fromisoformat(data)

                return unhealthy_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        unhealthy_since = _parse_unhealthy_since(d.pop("unhealthy_since", UNSET))

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        upstream_provider_state = cls(
            provider=provider,
            vendor=vendor,
            disclosable=disclosable,
            component=component,
            state=state,
            feed=feed,
            first_party=first_party,
            public_label=public_label,
            headline=headline,
            feed_note=feed_note,
            unhealthy_since=unhealthy_since,
            checked_at=checked_at,
        )

        upstream_provider_state.additional_properties = d
        return upstream_provider_state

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
