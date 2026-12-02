from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount
    from ..models.site_mysql_database import SiteMysqlDatabase
    from ..models.site_mysql_database_slot import SiteMysqlDatabaseSlot
    from ..models.vendor_allowance import VendorAllowance


T = TypeVar("T", bound="SiteMysqlDatabaseList")


@_attrs_define
class SiteMysqlDatabaseList:
    """
    Attributes:
        data (list[SiteMysqlDatabase]): The site's own database first, then its extras by name.
        limit (VendorAllowance): The **effective** ceiling on one site service, after the vendor package's allowance and
            the quantity the customer actually bought have been reconciled: the lower of the two, with either side being
            unlimited yielding to the other. Distinct from `HostingAllowance`, which reports what the package advertises —
            this reports what the customer may use, and the two differ whenever a plan sells less than the package template
            happens to permit.
        included (VendorAllowance): The **effective** ceiling on one site service, after the vendor package's allowance
            and the quantity the customer actually bought have been reconciled: the lower of the two, with either side being
            unlimited yielding to the other. Distinct from `HostingAllowance`, which reports what the package advertises —
            this reports what the customer may use, and the two differ whenever a plan sells less than the package template
            happens to permit.
        paid (int): Extra-database add-ons for this site that are paid up today.
        permitted (bool):
        can_create (bool):
        can_buy (bool):
        extra_price (MoneyAmount | None): The monthly price of one more database, in the caller's currency.
        paid_slots (list[SiteMysqlDatabaseSlot]): The extra-database slots bought for this site that are paid up today,
            oldest first, so the customer can stop one renewing (`stopSiteDatabaseSlot`).
    """

    data: list[SiteMysqlDatabase]
    limit: VendorAllowance
    included: VendorAllowance
    paid: int
    permitted: bool
    can_create: bool
    can_buy: bool
    extra_price: MoneyAmount | None
    paid_slots: list[SiteMysqlDatabaseSlot]

    def to_dict(self) -> dict[str, Any]:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        limit = self.limit.to_dict()

        included = self.included.to_dict()

        paid = self.paid

        permitted = self.permitted

        can_create = self.can_create

        can_buy = self.can_buy

        extra_price: dict[str, Any] | None
        if isinstance(self.extra_price, MoneyAmount):
            extra_price = self.extra_price.to_dict()
        else:
            extra_price = self.extra_price

        paid_slots = []
        for paid_slots_item_data in self.paid_slots:
            paid_slots_item = paid_slots_item_data.to_dict()
            paid_slots.append(paid_slots_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "limit": limit,
                "included": included,
                "paid": paid,
                "permitted": permitted,
                "can_create": can_create,
                "can_buy": can_buy,
                "extra_price": extra_price,
                "paid_slots": paid_slots,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.site_mysql_database import SiteMysqlDatabase  # noqa: PLC0415
        from ..models.site_mysql_database_slot import SiteMysqlDatabaseSlot  # noqa: PLC0415
        from ..models.vendor_allowance import VendorAllowance  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteMysqlDatabase.from_dict(data_item_data)

            data.append(data_item)

        limit = VendorAllowance.from_dict(d.pop("limit"))

        included = VendorAllowance.from_dict(d.pop("included"))

        paid = d.pop("paid")

        permitted = d.pop("permitted")

        can_create = d.pop("can_create")

        can_buy = d.pop("can_buy")

        def _parse_extra_price(data: object) -> MoneyAmount | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                extra_price_type_1 = MoneyAmount.from_dict(data)

                return extra_price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None, data)

        extra_price = _parse_extra_price(d.pop("extra_price"))

        paid_slots = []
        _paid_slots = d.pop("paid_slots")
        for paid_slots_item_data in _paid_slots:
            paid_slots_item = SiteMysqlDatabaseSlot.from_dict(paid_slots_item_data)

            paid_slots.append(paid_slots_item)

        site_mysql_database_list = cls(
            data=data,
            limit=limit,
            included=included,
            paid=paid,
            permitted=permitted,
            can_create=can_create,
            can_buy=can_buy,
            extra_price=extra_price,
            paid_slots=paid_slots,
        )

        return site_mysql_database_list
