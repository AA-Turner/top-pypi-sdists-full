from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.analytics_cart_row_status import AnalyticsCartRowStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AnalyticsCartRow")


@_attrs_define
class AnalyticsCartRow:
    """One basket, joined through to the org, the owner and the reseller.

    Attributes:
        cart_id (UUID):
        status (AnalyticsCartRowStatus):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        org_id (UUID):
        currency (str | Unset):
        product_line (str | Unset):
        item_count (int | Unset):
        value_minor (int | Unset): What the basket said when the customer last saw it — the captured line snapshot,
            deliberately not re-priced against today's catalogue.
        org_name (str | Unset):
        org_status (str | Unset):
        owner_email (str | Unset):
        reseller_org_id (None | Unset | UUID): The reseller above this org, when its parent IS one.
        reseller_name (str | Unset):
        nudges_sent (int | Unset):
        last_nudge_at (datetime.datetime | None | Unset):
        clicked_at (datetime.datetime | None | Unset): When this basket's recovery link was FIRST pressed. Null if it
            never was.
        recovered (bool | Unset): Whether this basket counts towards `totals.recovered` — it converted inside the
            attribution window. Computed by the engine so the list and the headline above it cannot disagree.
        converted_order_id (None | Unset | UUID): The order this basket became. Null until it converts.
        order_ref (str | Unset):
        order_total_minor (int | None | Unset):
    """

    cart_id: UUID
    status: AnalyticsCartRowStatus
    created_at: datetime.datetime
    updated_at: datetime.datetime
    org_id: UUID
    currency: str | Unset = UNSET
    product_line: str | Unset = UNSET
    item_count: int | Unset = UNSET
    value_minor: int | Unset = UNSET
    org_name: str | Unset = UNSET
    org_status: str | Unset = UNSET
    owner_email: str | Unset = UNSET
    reseller_org_id: None | Unset | UUID = UNSET
    reseller_name: str | Unset = UNSET
    nudges_sent: int | Unset = UNSET
    last_nudge_at: datetime.datetime | None | Unset = UNSET
    clicked_at: datetime.datetime | None | Unset = UNSET
    recovered: bool | Unset = UNSET
    converted_order_id: None | Unset | UUID = UNSET
    order_ref: str | Unset = UNSET
    order_total_minor: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cart_id = str(self.cart_id)

        status = self.status.value

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        org_id = str(self.org_id)

        currency = self.currency

        product_line = self.product_line

        item_count = self.item_count

        value_minor = self.value_minor

        org_name = self.org_name

        org_status = self.org_status

        owner_email = self.owner_email

        reseller_org_id: None | str | Unset
        if isinstance(self.reseller_org_id, Unset):
            reseller_org_id = UNSET
        elif isinstance(self.reseller_org_id, UUID):
            reseller_org_id = str(self.reseller_org_id)
        else:
            reseller_org_id = self.reseller_org_id

        reseller_name = self.reseller_name

        nudges_sent = self.nudges_sent

        last_nudge_at: None | str | Unset
        if isinstance(self.last_nudge_at, Unset):
            last_nudge_at = UNSET
        elif isinstance(self.last_nudge_at, datetime.datetime):
            last_nudge_at = self.last_nudge_at.isoformat()
        else:
            last_nudge_at = self.last_nudge_at

        clicked_at: None | str | Unset
        if isinstance(self.clicked_at, Unset):
            clicked_at = UNSET
        elif isinstance(self.clicked_at, datetime.datetime):
            clicked_at = self.clicked_at.isoformat()
        else:
            clicked_at = self.clicked_at

        recovered = self.recovered

        converted_order_id: None | str | Unset
        if isinstance(self.converted_order_id, Unset):
            converted_order_id = UNSET
        elif isinstance(self.converted_order_id, UUID):
            converted_order_id = str(self.converted_order_id)
        else:
            converted_order_id = self.converted_order_id

        order_ref = self.order_ref

        order_total_minor: int | None | Unset
        if isinstance(self.order_total_minor, Unset):
            order_total_minor = UNSET
        else:
            order_total_minor = self.order_total_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cart_id": cart_id,
                "status": status,
                "created_at": created_at,
                "updated_at": updated_at,
                "org_id": org_id,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if item_count is not UNSET:
            field_dict["item_count"] = item_count
        if value_minor is not UNSET:
            field_dict["value_minor"] = value_minor
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if org_status is not UNSET:
            field_dict["org_status"] = org_status
        if owner_email is not UNSET:
            field_dict["owner_email"] = owner_email
        if reseller_org_id is not UNSET:
            field_dict["reseller_org_id"] = reseller_org_id
        if reseller_name is not UNSET:
            field_dict["reseller_name"] = reseller_name
        if nudges_sent is not UNSET:
            field_dict["nudges_sent"] = nudges_sent
        if last_nudge_at is not UNSET:
            field_dict["last_nudge_at"] = last_nudge_at
        if clicked_at is not UNSET:
            field_dict["clicked_at"] = clicked_at
        if recovered is not UNSET:
            field_dict["recovered"] = recovered
        if converted_order_id is not UNSET:
            field_dict["converted_order_id"] = converted_order_id
        if order_ref is not UNSET:
            field_dict["order_ref"] = order_ref
        if order_total_minor is not UNSET:
            field_dict["order_total_minor"] = order_total_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cart_id = UUID(d.pop("cart_id"))

        status = AnalyticsCartRowStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        org_id = UUID(d.pop("org_id"))

        currency = d.pop("currency", UNSET)

        product_line = d.pop("product_line", UNSET)

        item_count = d.pop("item_count", UNSET)

        value_minor = d.pop("value_minor", UNSET)

        org_name = d.pop("org_name", UNSET)

        org_status = d.pop("org_status", UNSET)

        owner_email = d.pop("owner_email", UNSET)

        def _parse_reseller_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reseller_org_id_type_0 = UUID(data)

                return reseller_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        reseller_org_id = _parse_reseller_org_id(d.pop("reseller_org_id", UNSET))

        reseller_name = d.pop("reseller_name", UNSET)

        nudges_sent = d.pop("nudges_sent", UNSET)

        def _parse_last_nudge_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_nudge_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_nudge_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_nudge_at = _parse_last_nudge_at(d.pop("last_nudge_at", UNSET))

        def _parse_clicked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                clicked_at_type_0 = datetime.datetime.fromisoformat(data)

                return clicked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        clicked_at = _parse_clicked_at(d.pop("clicked_at", UNSET))

        recovered = d.pop("recovered", UNSET)

        def _parse_converted_order_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                converted_order_id_type_0 = UUID(data)

                return converted_order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        converted_order_id = _parse_converted_order_id(d.pop("converted_order_id", UNSET))

        order_ref = d.pop("order_ref", UNSET)

        def _parse_order_total_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        order_total_minor = _parse_order_total_minor(d.pop("order_total_minor", UNSET))

        analytics_cart_row = cls(
            cart_id=cart_id,
            status=status,
            created_at=created_at,
            updated_at=updated_at,
            org_id=org_id,
            currency=currency,
            product_line=product_line,
            item_count=item_count,
            value_minor=value_minor,
            org_name=org_name,
            org_status=org_status,
            owner_email=owner_email,
            reseller_org_id=reseller_org_id,
            reseller_name=reseller_name,
            nudges_sent=nudges_sent,
            last_nudge_at=last_nudge_at,
            clicked_at=clicked_at,
            recovered=recovered,
            converted_order_id=converted_order_id,
            order_ref=order_ref,
            order_total_minor=order_total_minor,
        )

        analytics_cart_row.additional_properties = d
        return analytics_cart_row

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
