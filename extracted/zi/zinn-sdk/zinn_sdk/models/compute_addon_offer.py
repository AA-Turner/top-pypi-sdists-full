from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_addon_offer_interval import ComputeAddonOfferInterval
from ..models.compute_addon_offer_kind import ComputeAddonOfferKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_addon_offer_constraints import ComputeAddonOfferConstraints


T = TypeVar("T", bound="ComputeAddonOffer")


@_attrs_define
class ComputeAddonOffer:
    """One paid option a machine can carry, at **our** price.

    ⛔ `amount_minor` is an integer of minor units and `currency` is ISO-4217. There is no formatted string anywhere in
    this object: a client rendering three currencies cannot use a pre-formatted figure, and a float loses a penny per
    sale (money is never a float).

    ⛔ The provider's cost to us is **absent** unless the caller is staff. It is an engine secret in the same class as a
    plan's cost, and a reseller's own margin screen shows what *they* pay us, never what we pay a vendor.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            kind (ComputeAddonOfferKind): What it is. The kind decides which provider operation buys it, not merely which
                icon to draw.
            label (str):
            interval (ComputeAddonOfferInterval):
            amount_minor (int): Our price, integer minor units of `currency`.
            currency (str):
            constraints (ComputeAddonOfferConstraints): Facts about what the option needs or gives — `min_ram_mb` for cPanel
                and Windows, `disk_gb` for a disk, `max_sites` for a cPanel tier, `vps_type` for a size-specific backup row.
                Read them to explain a choice, never to re-derive whether it is offered: this endpoint has already filtered on
                them.
            vendor_cost_minor (int | Unset): STAFF ONLY. What the provider charges us. Absent for a customer.
            margin_minor (int | Unset): STAFF ONLY. What we keep.
            markup_percent (float | None | Unset): STAFF ONLY. Our markup over cost. `null` — never `0` — when the provider
                charges us nothing, because "markup over zero" has no value and `0%` would read as "sold at cost", which is the
                opposite of the truth.
    """

    id: UUID
    kind: ComputeAddonOfferKind
    label: str
    interval: ComputeAddonOfferInterval
    amount_minor: int
    currency: str
    constraints: ComputeAddonOfferConstraints
    vendor_cost_minor: int | Unset = UNSET
    margin_minor: int | Unset = UNSET
    markup_percent: float | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        label = self.label

        interval = self.interval.value

        amount_minor = self.amount_minor

        currency = self.currency

        constraints = self.constraints.to_dict()

        vendor_cost_minor = self.vendor_cost_minor

        margin_minor = self.margin_minor

        markup_percent: float | None | Unset
        if isinstance(self.markup_percent, Unset):
            markup_percent = UNSET
        else:
            markup_percent = self.markup_percent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "label": label,
                "interval": interval,
                "amount_minor": amount_minor,
                "currency": currency,
                "constraints": constraints,
            }
        )
        if vendor_cost_minor is not UNSET:
            field_dict["vendor_cost_minor"] = vendor_cost_minor
        if margin_minor is not UNSET:
            field_dict["margin_minor"] = margin_minor
        if markup_percent is not UNSET:
            field_dict["markup_percent"] = markup_percent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_addon_offer_constraints import ComputeAddonOfferConstraints  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = ComputeAddonOfferKind(d.pop("kind"))

        label = d.pop("label")

        interval = ComputeAddonOfferInterval(d.pop("interval"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        constraints = ComputeAddonOfferConstraints.from_dict(d.pop("constraints"))

        vendor_cost_minor = d.pop("vendor_cost_minor", UNSET)

        margin_minor = d.pop("margin_minor", UNSET)

        def _parse_markup_percent(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        markup_percent = _parse_markup_percent(d.pop("markup_percent", UNSET))

        compute_addon_offer = cls(
            id=id,
            kind=kind,
            label=label,
            interval=interval,
            amount_minor=amount_minor,
            currency=currency,
            constraints=constraints,
            vendor_cost_minor=vendor_cost_minor,
            margin_minor=margin_minor,
            markup_percent=markup_percent,
        )

        return compute_addon_offer
