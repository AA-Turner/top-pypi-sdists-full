from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_tld_price_change_operation import AdminTldPriceChangeOperation
from ..models.admin_tld_price_change_source import AdminTldPriceChangeSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTldPriceChange")


@_attrs_define
class AdminTldPriceChange:
    """One recorded movement of a TLD price. Append-only; written by the registrar refresh, the staff policy screen and the
    category margin sweep alike, because a history only some writers produce looks complete and silently omits whichever
    class nobody thought about.

        Attributes:
            id (UUID):
            tld (str): Stored on the row itself, not only via the offer, so the history survives the registrar dropping the
                extension. A record that disappears with its subject is not a record.
            operation (AdminTldPriceChangeOperation):
            currency (str):
            cost_minor_before (int): Registrar wholesale before.
            cost_minor_after (int): Registrar wholesale after.
            cost_delta_minor (int): Positive when the registrar put its price up.
            sell_minor_before (int): The EFFECTIVE price before — the staff override when one was set, not the derived
                cost+margin figure.
            sell_minor_after (int): The effective price after.
            sell_delta_minor (int): Positive when the customer's price went up.
            margin_bps_before (int):
            margin_bps_after (int):
            source (AdminTldPriceChangeSource): Why it moved. "The price changed" is not actionable; a registrar rise and a
                staff edit lead to completely different conversations.
            created_at (datetime.datetime):
            actor_user_id (None | Unset | UUID): The staff user who made a `staff_policy` change; null for machine sources.
    """

    id: UUID
    tld: str
    operation: AdminTldPriceChangeOperation
    currency: str
    cost_minor_before: int
    cost_minor_after: int
    cost_delta_minor: int
    sell_minor_before: int
    sell_minor_after: int
    sell_delta_minor: int
    margin_bps_before: int
    margin_bps_after: int
    source: AdminTldPriceChangeSource
    created_at: datetime.datetime
    actor_user_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        tld = self.tld

        operation = self.operation.value

        currency = self.currency

        cost_minor_before = self.cost_minor_before

        cost_minor_after = self.cost_minor_after

        cost_delta_minor = self.cost_delta_minor

        sell_minor_before = self.sell_minor_before

        sell_minor_after = self.sell_minor_after

        sell_delta_minor = self.sell_delta_minor

        margin_bps_before = self.margin_bps_before

        margin_bps_after = self.margin_bps_after

        source = self.source.value

        created_at = self.created_at.isoformat()

        actor_user_id: None | str | Unset
        if isinstance(self.actor_user_id, Unset):
            actor_user_id = UNSET
        elif isinstance(self.actor_user_id, UUID):
            actor_user_id = str(self.actor_user_id)
        else:
            actor_user_id = self.actor_user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "tld": tld,
                "operation": operation,
                "currency": currency,
                "cost_minor_before": cost_minor_before,
                "cost_minor_after": cost_minor_after,
                "cost_delta_minor": cost_delta_minor,
                "sell_minor_before": sell_minor_before,
                "sell_minor_after": sell_minor_after,
                "sell_delta_minor": sell_delta_minor,
                "margin_bps_before": margin_bps_before,
                "margin_bps_after": margin_bps_after,
                "source": source,
                "created_at": created_at,
            }
        )
        if actor_user_id is not UNSET:
            field_dict["actor_user_id"] = actor_user_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        tld = d.pop("tld")

        operation = AdminTldPriceChangeOperation(d.pop("operation"))

        currency = d.pop("currency")

        cost_minor_before = d.pop("cost_minor_before")

        cost_minor_after = d.pop("cost_minor_after")

        cost_delta_minor = d.pop("cost_delta_minor")

        sell_minor_before = d.pop("sell_minor_before")

        sell_minor_after = d.pop("sell_minor_after")

        sell_delta_minor = d.pop("sell_delta_minor")

        margin_bps_before = d.pop("margin_bps_before")

        margin_bps_after = d.pop("margin_bps_after")

        source = AdminTldPriceChangeSource(d.pop("source"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_actor_user_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                actor_user_id_type_0 = UUID(data)

                return actor_user_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        actor_user_id = _parse_actor_user_id(d.pop("actor_user_id", UNSET))

        admin_tld_price_change = cls(
            id=id,
            tld=tld,
            operation=operation,
            currency=currency,
            cost_minor_before=cost_minor_before,
            cost_minor_after=cost_minor_after,
            cost_delta_minor=cost_delta_minor,
            sell_minor_before=sell_minor_before,
            sell_minor_after=sell_minor_after,
            sell_delta_minor=sell_delta_minor,
            margin_bps_before=margin_bps_before,
            margin_bps_after=margin_bps_after,
            source=source,
            created_at=created_at,
            actor_user_id=actor_user_id,
        )

        admin_tld_price_change.additional_properties = d
        return admin_tld_price_change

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
