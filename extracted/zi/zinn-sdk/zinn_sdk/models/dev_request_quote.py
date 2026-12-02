from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dev_request_quote_code_care_saving_type_0_item import DevRequestQuoteCodeCareSavingType0Item


T = TypeVar("T", bound="DevRequestQuote")


@_attrs_define
class DevRequestQuote:
    """
    Attributes:
        estimate_minutes (int | Unset):
        covered_minutes (int | Unset):
        extra_minutes (int | Unset):
        hourly_rate_minor (int | Unset):
        discount_bps (int | Unset):
        extra_amount_minor (int | Unset):
        currency (str | Unset):
        code_care_saving (list[DevRequestQuoteCodeCareSavingType0Item] | None | Unset): Without Code Care, what each
            tier would have saved on this job.
    """

    estimate_minutes: int | Unset = UNSET
    covered_minutes: int | Unset = UNSET
    extra_minutes: int | Unset = UNSET
    hourly_rate_minor: int | Unset = UNSET
    discount_bps: int | Unset = UNSET
    extra_amount_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    code_care_saving: list[DevRequestQuoteCodeCareSavingType0Item] | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        estimate_minutes = self.estimate_minutes

        covered_minutes = self.covered_minutes

        extra_minutes = self.extra_minutes

        hourly_rate_minor = self.hourly_rate_minor

        discount_bps = self.discount_bps

        extra_amount_minor = self.extra_amount_minor

        currency = self.currency

        code_care_saving: list[dict[str, Any]] | None | Unset
        if isinstance(self.code_care_saving, Unset):
            code_care_saving = UNSET
        elif isinstance(self.code_care_saving, list):
            code_care_saving = []
            for code_care_saving_type_0_item_data in self.code_care_saving:
                code_care_saving_type_0_item = code_care_saving_type_0_item_data.to_dict()
                code_care_saving.append(code_care_saving_type_0_item)

        else:
            code_care_saving = self.code_care_saving

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if estimate_minutes is not UNSET:
            field_dict["estimate_minutes"] = estimate_minutes
        if covered_minutes is not UNSET:
            field_dict["covered_minutes"] = covered_minutes
        if extra_minutes is not UNSET:
            field_dict["extra_minutes"] = extra_minutes
        if hourly_rate_minor is not UNSET:
            field_dict["hourly_rate_minor"] = hourly_rate_minor
        if discount_bps is not UNSET:
            field_dict["discount_bps"] = discount_bps
        if extra_amount_minor is not UNSET:
            field_dict["extra_amount_minor"] = extra_amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if code_care_saving is not UNSET:
            field_dict["code_care_saving"] = code_care_saving

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dev_request_quote_code_care_saving_type_0_item import DevRequestQuoteCodeCareSavingType0Item  # noqa: PLC0415

        d = dict(src_dict)
        estimate_minutes = d.pop("estimate_minutes", UNSET)

        covered_minutes = d.pop("covered_minutes", UNSET)

        extra_minutes = d.pop("extra_minutes", UNSET)

        hourly_rate_minor = d.pop("hourly_rate_minor", UNSET)

        discount_bps = d.pop("discount_bps", UNSET)

        extra_amount_minor = d.pop("extra_amount_minor", UNSET)

        currency = d.pop("currency", UNSET)

        def _parse_code_care_saving(data: object) -> list[DevRequestQuoteCodeCareSavingType0Item] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                code_care_saving_type_0 = []
                _code_care_saving_type_0 = data
                for code_care_saving_type_0_item_data in _code_care_saving_type_0:
                    code_care_saving_type_0_item = DevRequestQuoteCodeCareSavingType0Item.from_dict(
                        code_care_saving_type_0_item_data
                    )

                    code_care_saving_type_0.append(code_care_saving_type_0_item)

                return code_care_saving_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[DevRequestQuoteCodeCareSavingType0Item] | None | Unset, data)

        code_care_saving = _parse_code_care_saving(d.pop("code_care_saving", UNSET))

        dev_request_quote = cls(
            estimate_minutes=estimate_minutes,
            covered_minutes=covered_minutes,
            extra_minutes=extra_minutes,
            hourly_rate_minor=hourly_rate_minor,
            discount_bps=discount_bps,
            extra_amount_minor=extra_amount_minor,
            currency=currency,
            code_care_saving=code_care_saving,
        )

        dev_request_quote.additional_properties = d
        return dev_request_quote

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
