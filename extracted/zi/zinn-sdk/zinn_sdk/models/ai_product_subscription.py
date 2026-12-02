from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_product_subscription_status import AiProductSubscriptionStatus

T = TypeVar("T", bound="AiProductSubscription")


@_attrs_define
class AiProductSubscription:
    """
    Attributes:
        id (UUID):
        site_id (UUID):
        product (str): The AI product's `Extra.category` — `ai_webmaster` or `ai_update_guard`. The CATEGORY rather than
            the catalogue code, because the on-demand row and the monthly row share a category and only differ by price and
            interval. Example: ai_webmaster.
        status (AiProductSubscriptionStatus):
        cadence_days (int): Days between automatic runs, as sold to this customer. Stored per row rather than read from
            the product default, so changing the default never silently re-times somebody who is already paying against the
            number they were quoted. Example: 30.
        next_due_at (datetime.datetime): When the next automatic run falls due.
        last_run_at (datetime.datetime | None): When the last automatic run completed. Null means it has never run —
            which is not the same as having run and found nothing, and a client must not render the two identically.
    """

    id: UUID
    site_id: UUID
    product: str
    status: AiProductSubscriptionStatus
    cadence_days: int
    next_due_at: datetime.datetime
    last_run_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        product = self.product

        status = self.status.value

        cadence_days = self.cadence_days

        next_due_at = self.next_due_at.isoformat()

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "product": product,
                "status": status,
                "cadence_days": cadence_days,
                "next_due_at": next_due_at,
                "last_run_at": last_run_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        product = d.pop("product")

        status = AiProductSubscriptionStatus(d.pop("status"))

        cadence_days = d.pop("cadence_days")

        next_due_at = datetime.datetime.fromisoformat(d.pop("next_due_at"))

        def _parse_last_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at"))

        ai_product_subscription = cls(
            id=id,
            site_id=site_id,
            product=product,
            status=status,
            cadence_days=cadence_days,
            next_due_at=next_due_at,
            last_run_at=last_run_at,
        )

        ai_product_subscription.additional_properties = d
        return ai_product_subscription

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
