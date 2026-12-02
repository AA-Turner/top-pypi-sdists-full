from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_merchant_feed_mode import AdsMerchantFeedMode

if TYPE_CHECKING:
    from ..models.ads_merchant_feed_result import AdsMerchantFeedResult


T = TypeVar("T", bound="AdsMerchantFeed")


@_attrs_define
class AdsMerchantFeed:
    """za-188 (docs/1006 §80): a connection's Shopping feed audit. `result` is the last daily audit (empty before the
    first): `counts` (whole, never capped), `threshold` (`recommended_micros`, `customer_micros`, `used_micros`,
    `source`), `issues`, `mismatches`, `out_of_stock`, `waste` (each at most 50 rows, most spend first),
    `stock_pause_link`, `disapprovals_reported` (false on Microsoft — its Content API reports no serving status),
    `merchant_api` (`off` · `read` · `refused` · `truncated`). Money in micros of the account's currency.

        Attributes:
            connection_id (UUID):
            platform (str):
            supported (bool):
            mode (AdsMerchantFeedMode):
            waste_threshold_micros (int | None):
            store_id (str):
            last_run_at (datetime.datetime | None):
            result (AdsMerchantFeedResult):
            currency (str):
            merchant_scope_asked (bool):
    """

    connection_id: UUID
    platform: str
    supported: bool
    mode: AdsMerchantFeedMode
    waste_threshold_micros: int | None
    store_id: str
    last_run_at: datetime.datetime | None
    result: AdsMerchantFeedResult
    currency: str
    merchant_scope_asked: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        platform = self.platform

        supported = self.supported

        mode = self.mode.value

        waste_threshold_micros: int | None
        waste_threshold_micros = self.waste_threshold_micros

        store_id = self.store_id

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        result = self.result.to_dict()

        currency = self.currency

        merchant_scope_asked = self.merchant_scope_asked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "supported": supported,
                "mode": mode,
                "waste_threshold_micros": waste_threshold_micros,
                "store_id": store_id,
                "last_run_at": last_run_at,
                "result": result,
                "currency": currency,
                "merchant_scope_asked": merchant_scope_asked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_merchant_feed_result import AdsMerchantFeedResult  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = d.pop("platform")

        supported = d.pop("supported")

        mode = AdsMerchantFeedMode(d.pop("mode"))

        def _parse_waste_threshold_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        waste_threshold_micros = _parse_waste_threshold_micros(d.pop("waste_threshold_micros"))

        store_id = d.pop("store_id")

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

        result = AdsMerchantFeedResult.from_dict(d.pop("result"))

        currency = d.pop("currency")

        merchant_scope_asked = d.pop("merchant_scope_asked")

        ads_merchant_feed = cls(
            connection_id=connection_id,
            platform=platform,
            supported=supported,
            mode=mode,
            waste_threshold_micros=waste_threshold_micros,
            store_id=store_id,
            last_run_at=last_run_at,
            result=result,
            currency=currency,
            merchant_scope_asked=merchant_scope_asked,
        )

        ads_merchant_feed.additional_properties = d
        return ads_merchant_feed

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
