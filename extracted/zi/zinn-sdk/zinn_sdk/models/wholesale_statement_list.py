from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_arrears import ResellerArrears
    from ..models.reseller_trial_billing import ResellerTrialBilling
    from ..models.wholesale_statement import WholesaleStatement


T = TypeVar("T", bound="WholesaleStatementList")


@_attrs_define
class WholesaleStatementList:
    """
    Attributes:
        data (list[WholesaleStatement]):
        trial_billing (None | ResellerTrialBilling): Set while the reseller is on its free 14-day trial and holds no
            paid reseller plan: client lines are NOT billed during the trial (owner, 2026-11-20). No statement is invoiced,
            no payment reminder is sent and nothing is frozen for non-payment. Choosing a paid reseller plan starts billing
            from that day, never back-billing the trial. `null` when client lines are billed as usual.
        arrears (None | ResellerArrears): Set while a wholesale statement is unpaid or this reseller's client sites are
            held for one (P5-163). `reminding`: payment reminders are being sent and the client sites are suspended on
            `suspends_on` unless it is paid. `suspended`: `held_sites` client sites are suspended for non-payment; paying
            restores them all, nothing is deleted. `null` when nothing is owed.
    """

    data: list[WholesaleStatement]
    trial_billing: None | ResellerTrialBilling
    arrears: None | ResellerArrears
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.reseller_arrears import ResellerArrears  # noqa: PLC0415
        from ..models.reseller_trial_billing import ResellerTrialBilling  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        trial_billing: dict[str, Any] | None
        if isinstance(self.trial_billing, ResellerTrialBilling):
            trial_billing = self.trial_billing.to_dict()
        else:
            trial_billing = self.trial_billing

        arrears: dict[str, Any] | None
        if isinstance(self.arrears, ResellerArrears):
            arrears = self.arrears.to_dict()
        else:
            arrears = self.arrears

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "trial_billing": trial_billing,
                "arrears": arrears,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_arrears import ResellerArrears  # noqa: PLC0415
        from ..models.reseller_trial_billing import ResellerTrialBilling  # noqa: PLC0415
        from ..models.wholesale_statement import WholesaleStatement  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = WholesaleStatement.from_dict(data_item_data)

            data.append(data_item)

        def _parse_trial_billing(data: object) -> None | ResellerTrialBilling:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                trial_billing_type_1 = ResellerTrialBilling.from_dict(data)

                return trial_billing_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ResellerTrialBilling, data)

        trial_billing = _parse_trial_billing(d.pop("trial_billing"))

        def _parse_arrears(data: object) -> None | ResellerArrears:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                arrears_type_1 = ResellerArrears.from_dict(data)

                return arrears_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ResellerArrears, data)

        arrears = _parse_arrears(d.pop("arrears"))

        wholesale_statement_list = cls(
            data=data,
            trial_billing=trial_billing,
            arrears=arrears,
        )

        wholesale_statement_list.additional_properties = d
        return wholesale_statement_list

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
