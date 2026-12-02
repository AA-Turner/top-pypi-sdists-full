from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.line_kind import LineKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.order_line_hold import OrderLineHold
    from ..models.order_line_metadata import OrderLineMetadata


T = TypeVar("T", bound="AdminOrderLine")


@_attrs_define
class AdminOrderLine:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (LineKind): What a cart/order line buys.
        description (str):
        unit_amount_minor (int):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        fulfilment_state (None | str): This line's state in the latest fulfilment run, or null when no run has started.
        fulfilment_error (str): Why the line failed
        held (bool): HELD for delivery (owner 2026-11-10): it failed, nothing was refunded, dev was alerted and it
            retries itself. Staff may press Retry (`retryAdminHeldOrderLine`) or refund it to credit
            (`refundAdminHeldOrderLine`).
        held_at (None | str): When the line was first held; null when not held.
        hold_retries (int | None): Automatic retries so far; null when not held.
        tax_amount_minor (int | Unset):
        discount_minor (int | Unset):
        period_years (int | None | Unset):
        listing_package_id (None | Unset | UUID): The marketplace package a `marketplace_package` line was bought
            against, carried across from the cart at capture.
        interval (str | Unset): The billing interval this line was **sold at** — empty on a one-off. Part of the
            receipt: it is the cadence the customer agreed to be charged on, and an invoice that omits it is ambiguous.
        result_kind (None | str | Unset): The kind of resource this line produced once fulfilled — one of
            `subscription`, `domain`, `marketplace_sale`, `compute_server`, `managed_database`, `extra_purchase`, `trial`,
            `aged_domain` (an aged-domain order, s1014) or `none`. (This list previously contradicted itself across two
            sentences, naming `marketplace_sale` in one and `compute_server` in the other and omitting both from the other.)

            A `compute_server` line produces a Subscription **and** a machine, and `result_id` points at the **machine**: it
            is what the customer bought, what support is asked about, and the half that can fail to build. The subscription
            is reachable from the machine either way.

            A `managed_database` line is the compute shape exactly: a Subscription **and** a database instance, with
            `result_id` pointing at the **instance**.

            A `trial` line produces a **Trial and no subscription at all**: the Trial row is the entitlement grant, and the
            subscription is what conversion later produces. `result_id` points at the Trial, so a staff surface can see that
            the line is on a clock rather than on a plan.
        result_id (None | Unset | UUID):
        hold (None | OrderLineHold | Unset): DAY-0006: why a held line is held, with the registrar's exact refusal;
            `null` when the line is not held. `accepts_new_code` offers `sendOrderLineTransferAuthCode`.
        metadata (OrderLineMetadata | Unset):
    """

    id: UUID
    kind: LineKind
    description: str
    unit_amount_minor: int
    currency: str
    fulfilment_state: None | str
    fulfilment_error: str
    held: bool
    held_at: None | str
    hold_retries: int | None
    tax_amount_minor: int | Unset = UNSET
    discount_minor: int | Unset = UNSET
    period_years: int | None | Unset = UNSET
    listing_package_id: None | Unset | UUID = UNSET
    interval: str | Unset = UNSET
    result_kind: None | str | Unset = UNSET
    result_id: None | Unset | UUID = UNSET
    hold: None | OrderLineHold | Unset = UNSET
    metadata: OrderLineMetadata | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.order_line_hold import OrderLineHold  # noqa: PLC0415

        id = str(self.id)

        kind = self.kind.value

        description = self.description

        unit_amount_minor = self.unit_amount_minor

        currency = self.currency

        fulfilment_state: None | str
        fulfilment_state = self.fulfilment_state

        fulfilment_error = self.fulfilment_error

        held = self.held

        held_at: None | str
        held_at = self.held_at

        hold_retries: int | None
        hold_retries = self.hold_retries

        tax_amount_minor = self.tax_amount_minor

        discount_minor = self.discount_minor

        period_years: int | None | Unset
        if isinstance(self.period_years, Unset):
            period_years = UNSET
        else:
            period_years = self.period_years

        listing_package_id: None | str | Unset
        if isinstance(self.listing_package_id, Unset):
            listing_package_id = UNSET
        elif isinstance(self.listing_package_id, UUID):
            listing_package_id = str(self.listing_package_id)
        else:
            listing_package_id = self.listing_package_id

        interval = self.interval

        result_kind: None | str | Unset
        if isinstance(self.result_kind, Unset):
            result_kind = UNSET
        else:
            result_kind = self.result_kind

        result_id: None | str | Unset
        if isinstance(self.result_id, Unset):
            result_id = UNSET
        elif isinstance(self.result_id, UUID):
            result_id = str(self.result_id)
        else:
            result_id = self.result_id

        hold: dict[str, Any] | None | Unset
        if isinstance(self.hold, Unset):
            hold = UNSET
        elif isinstance(self.hold, OrderLineHold):
            hold = self.hold.to_dict()
        else:
            hold = self.hold

        metadata: dict[str, Any] | Unset = UNSET
        if not isinstance(self.metadata, Unset):
            metadata = self.metadata.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "description": description,
                "unit_amount_minor": unit_amount_minor,
                "currency": currency,
                "fulfilment_state": fulfilment_state,
                "fulfilment_error": fulfilment_error,
                "held": held,
                "held_at": held_at,
                "hold_retries": hold_retries,
            }
        )
        if tax_amount_minor is not UNSET:
            field_dict["tax_amount_minor"] = tax_amount_minor
        if discount_minor is not UNSET:
            field_dict["discount_minor"] = discount_minor
        if period_years is not UNSET:
            field_dict["period_years"] = period_years
        if listing_package_id is not UNSET:
            field_dict["listing_package_id"] = listing_package_id
        if interval is not UNSET:
            field_dict["interval"] = interval
        if result_kind is not UNSET:
            field_dict["result_kind"] = result_kind
        if result_id is not UNSET:
            field_dict["result_id"] = result_id
        if hold is not UNSET:
            field_dict["hold"] = hold
        if metadata is not UNSET:
            field_dict["metadata"] = metadata

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.order_line_hold import OrderLineHold  # noqa: PLC0415
        from ..models.order_line_metadata import OrderLineMetadata  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = LineKind(d.pop("kind"))

        description = d.pop("description")

        unit_amount_minor = d.pop("unit_amount_minor")

        currency = d.pop("currency")

        def _parse_fulfilment_state(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        fulfilment_state = _parse_fulfilment_state(d.pop("fulfilment_state"))

        fulfilment_error = d.pop("fulfilment_error")

        held = d.pop("held")

        def _parse_held_at(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        held_at = _parse_held_at(d.pop("held_at"))

        def _parse_hold_retries(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        hold_retries = _parse_hold_retries(d.pop("hold_retries"))

        tax_amount_minor = d.pop("tax_amount_minor", UNSET)

        discount_minor = d.pop("discount_minor", UNSET)

        def _parse_period_years(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        period_years = _parse_period_years(d.pop("period_years", UNSET))

        def _parse_listing_package_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_package_id_type_0 = UUID(data)

                return listing_package_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        listing_package_id = _parse_listing_package_id(d.pop("listing_package_id", UNSET))

        interval = d.pop("interval", UNSET)

        def _parse_result_kind(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        result_kind = _parse_result_kind(d.pop("result_kind", UNSET))

        def _parse_result_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                result_id_type_0 = UUID(data)

                return result_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        result_id = _parse_result_id(d.pop("result_id", UNSET))

        def _parse_hold(data: object) -> None | OrderLineHold | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                hold_type_0 = OrderLineHold.from_dict(data)

                return hold_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrderLineHold | Unset, data)

        hold = _parse_hold(d.pop("hold", UNSET))

        _metadata = d.pop("metadata", UNSET)
        metadata: OrderLineMetadata | Unset
        if isinstance(_metadata, Unset):
            metadata = UNSET
        else:
            metadata = OrderLineMetadata.from_dict(_metadata)

        admin_order_line = cls(
            id=id,
            kind=kind,
            description=description,
            unit_amount_minor=unit_amount_minor,
            currency=currency,
            fulfilment_state=fulfilment_state,
            fulfilment_error=fulfilment_error,
            held=held,
            held_at=held_at,
            hold_retries=hold_retries,
            tax_amount_minor=tax_amount_minor,
            discount_minor=discount_minor,
            period_years=period_years,
            listing_package_id=listing_package_id,
            interval=interval,
            result_kind=result_kind,
            result_id=result_id,
            hold=hold,
            metadata=metadata,
        )

        admin_order_line.additional_properties = d
        return admin_order_line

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
