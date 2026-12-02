from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.pro_discount_code_status import ProDiscountCodeStatus

T = TypeVar("T", bound="ProDiscountCode")


@_attrs_define
class ProDiscountCode:
    """One personal, single-use code. The code itself is a credential worth one purchase.

    Attributes:
        code (str):  Example: ZHK3M7Q2XW9PAB.
        checkout_url (str): The store's checkout with the code already applied.
        status (ProDiscountCodeStatus):
        percent (int):  Example: 50.
        issued_at (datetime.datetime | None):
        expires_at (datetime.datetime):
        redeemed_at (datetime.datetime | None):
    """

    code: str
    checkout_url: str
    status: ProDiscountCodeStatus
    percent: int
    issued_at: datetime.datetime | None
    expires_at: datetime.datetime
    redeemed_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        checkout_url = self.checkout_url

        status = self.status.value

        percent = self.percent

        issued_at: None | str
        if isinstance(self.issued_at, datetime.datetime):
            issued_at = self.issued_at.isoformat()
        else:
            issued_at = self.issued_at

        expires_at = self.expires_at.isoformat()

        redeemed_at: None | str
        if isinstance(self.redeemed_at, datetime.datetime):
            redeemed_at = self.redeemed_at.isoformat()
        else:
            redeemed_at = self.redeemed_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "checkout_url": checkout_url,
                "status": status,
                "percent": percent,
                "issued_at": issued_at,
                "expires_at": expires_at,
                "redeemed_at": redeemed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        checkout_url = d.pop("checkout_url")

        status = ProDiscountCodeStatus(d.pop("status"))

        percent = d.pop("percent")

        def _parse_issued_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                issued_at_type_0 = datetime.datetime.fromisoformat(data)

                return issued_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        issued_at = _parse_issued_at(d.pop("issued_at"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        def _parse_redeemed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                redeemed_at_type_0 = datetime.datetime.fromisoformat(data)

                return redeemed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        redeemed_at = _parse_redeemed_at(d.pop("redeemed_at"))

        pro_discount_code = cls(
            code=code,
            checkout_url=checkout_url,
            status=status,
            percent=percent,
            issued_at=issued_at,
            expires_at=expires_at,
            redeemed_at=redeemed_at,
        )

        return pro_discount_code
