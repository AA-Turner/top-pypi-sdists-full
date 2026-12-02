from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_product_trials_settings_products_item_trial_days_type_1 import (
    AdsProductTrialsSettingsProductsItemTrialDaysType1,
)
from ..models.ads_product_trials_settings_products_item_trial_days_type_2_type_1 import (
    AdsProductTrialsSettingsProductsItemTrialDaysType2Type1,
)
from ..models.ads_product_trials_settings_products_item_trial_days_type_3_type_1 import (
    AdsProductTrialsSettingsProductsItemTrialDaysType3Type1,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsProductTrialsSettingsProductsItem")


@_attrs_define
class AdsProductTrialsSettingsProductsItem:
    """
    Attributes:
        product_ref (str):
        trial_days (AdsProductTrialsSettingsProductsItemTrialDaysType1 |
            AdsProductTrialsSettingsProductsItemTrialDaysType2Type1 |
            AdsProductTrialsSettingsProductsItemTrialDaysType3Type1 | None): null = reset to recommended.
        label (str | Unset):
    """

    product_ref: str
    trial_days: (
        AdsProductTrialsSettingsProductsItemTrialDaysType1
        | AdsProductTrialsSettingsProductsItemTrialDaysType2Type1
        | AdsProductTrialsSettingsProductsItemTrialDaysType3Type1
        | None
    )
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_ref = self.product_ref

        trial_days: int | None
        if isinstance(self.trial_days, AdsProductTrialsSettingsProductsItemTrialDaysType1):
            trial_days = self.trial_days.value
        elif isinstance(self.trial_days, AdsProductTrialsSettingsProductsItemTrialDaysType2Type1):
            trial_days = self.trial_days.value
        elif isinstance(self.trial_days, AdsProductTrialsSettingsProductsItemTrialDaysType3Type1):
            trial_days = self.trial_days.value
        else:
            trial_days = self.trial_days

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_ref": product_ref,
                "trial_days": trial_days,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_ref = d.pop("product_ref")

        def _parse_trial_days(
            data: object,
        ) -> (
            AdsProductTrialsSettingsProductsItemTrialDaysType1
            | AdsProductTrialsSettingsProductsItemTrialDaysType2Type1
            | AdsProductTrialsSettingsProductsItemTrialDaysType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, int):
                    raise TypeError()
                trial_days_type_1 = AdsProductTrialsSettingsProductsItemTrialDaysType1(data)

                return trial_days_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, int):
                    raise TypeError()
                trial_days_type_2_type_1 = AdsProductTrialsSettingsProductsItemTrialDaysType2Type1(data)

                return trial_days_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, int):
                    raise TypeError()
                trial_days_type_3_type_1 = AdsProductTrialsSettingsProductsItemTrialDaysType3Type1(data)

                return trial_days_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsProductTrialsSettingsProductsItemTrialDaysType1
                | AdsProductTrialsSettingsProductsItemTrialDaysType2Type1
                | AdsProductTrialsSettingsProductsItemTrialDaysType3Type1
                | None,
                data,
            )

        trial_days = _parse_trial_days(d.pop("trial_days"))

        label = d.pop("label", UNSET)

        ads_product_trials_settings_products_item = cls(
            product_ref=product_ref,
            trial_days=trial_days,
            label=label,
        )

        ads_product_trials_settings_products_item.additional_properties = d
        return ads_product_trials_settings_products_item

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
