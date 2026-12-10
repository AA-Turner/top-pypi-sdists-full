from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_shop_checkout_check_state import SiteShopCheckoutCheckState

T = TypeVar("T", bound="SiteShopCheckoutCheck")


@_attrs_define
class SiteShopCheckoutCheck:
    """
    Attributes:
        site_id (UUID):
        applicable (bool):
        shop_kind (None | str): woocommerce, prestashop, opencart ... or null when the site is not a shop
        state (SiteShopCheckoutCheckState):
        reason (str): not_answering, error_page, no_evidence or empty
        http_status (int | None):
        last_checked_at (datetime.datetime | None):
        last_ok_at (datetime.datetime | None):
        failing_since (datetime.datetime | None):
    """

    site_id: UUID
    applicable: bool
    shop_kind: None | str
    state: SiteShopCheckoutCheckState
    reason: str
    http_status: int | None
    last_checked_at: datetime.datetime | None
    last_ok_at: datetime.datetime | None
    failing_since: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        applicable = self.applicable

        shop_kind: None | str
        shop_kind = self.shop_kind

        state = self.state.value

        reason = self.reason

        http_status: int | None
        http_status = self.http_status

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_ok_at: None | str
        if isinstance(self.last_ok_at, datetime.datetime):
            last_ok_at = self.last_ok_at.isoformat()
        else:
            last_ok_at = self.last_ok_at

        failing_since: None | str
        if isinstance(self.failing_since, datetime.datetime):
            failing_since = self.failing_since.isoformat()
        else:
            failing_since = self.failing_since

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "applicable": applicable,
                "shop_kind": shop_kind,
                "state": state,
                "reason": reason,
                "http_status": http_status,
                "last_checked_at": last_checked_at,
                "last_ok_at": last_ok_at,
                "failing_since": failing_since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        applicable = d.pop("applicable")

        def _parse_shop_kind(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        shop_kind = _parse_shop_kind(d.pop("shop_kind"))

        state = SiteShopCheckoutCheckState(d.pop("state"))

        reason = d.pop("reason")

        def _parse_http_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        http_status = _parse_http_status(d.pop("http_status"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        def _parse_last_ok_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_ok_at = _parse_last_ok_at(d.pop("last_ok_at"))

        def _parse_failing_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failing_since_type_0 = datetime.datetime.fromisoformat(data)

                return failing_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        failing_since = _parse_failing_since(d.pop("failing_since"))

        site_shop_checkout_check = cls(
            site_id=site_id,
            applicable=applicable,
            shop_kind=shop_kind,
            state=state,
            reason=reason,
            http_status=http_status,
            last_checked_at=last_checked_at,
            last_ok_at=last_ok_at,
            failing_since=failing_since,
        )

        site_shop_checkout_check.additional_properties = d
        return site_shop_checkout_check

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
