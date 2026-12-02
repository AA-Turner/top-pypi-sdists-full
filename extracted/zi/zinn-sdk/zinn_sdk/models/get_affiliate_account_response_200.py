from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.affiliate_account import AffiliateAccount
    from ..models.affiliate_commission_plan import AffiliateCommissionPlan
    from ..models.affiliate_totals import AffiliateTotals


T = TypeVar("T", bound="GetAffiliateAccountResponse200")


@_attrs_define
class GetAffiliateAccountResponse200:
    """
    Attributes:
        account (AffiliateAccount | None):
        totals (AffiliateTotals):
        plans (list[AffiliateCommissionPlan]):
    """

    account: AffiliateAccount | None
    totals: AffiliateTotals
    plans: list[AffiliateCommissionPlan]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.affiliate_account import AffiliateAccount  # noqa: PLC0415

        account: dict[str, Any] | None
        if isinstance(self.account, AffiliateAccount):
            account = self.account.to_dict()
        else:
            account = self.account

        totals = self.totals.to_dict()

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "account": account,
                "totals": totals,
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_account import AffiliateAccount  # noqa: PLC0415
        from ..models.affiliate_commission_plan import AffiliateCommissionPlan  # noqa: PLC0415
        from ..models.affiliate_totals import AffiliateTotals  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_account(data: object) -> AffiliateAccount | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                account_type_1 = AffiliateAccount.from_dict(data)

                return account_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AffiliateAccount | None, data)

        account = _parse_account(d.pop("account"))

        totals = AffiliateTotals.from_dict(d.pop("totals"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = AffiliateCommissionPlan.from_dict(plans_item_data)

            plans.append(plans_item)

        get_affiliate_account_response_200 = cls(
            account=account,
            totals=totals,
            plans=plans,
        )

        get_affiliate_account_response_200.additional_properties = d
        return get_affiliate_account_response_200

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
