from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAiImageModelPrice")


@_attrs_define
class AdminAiImageModelPrice:
    """One AI **image** model and what it costs per image. A separate shape from the text row because the unit differs —
    per image against per million tokens — and one column meaning two units is not a table, it is a trap.

        Attributes:
            model_id (str):
            provider (str):
            display_name (str):
            status (str): `active` is selectable, `untested` is about to be once the nightly prompt test passes, `legacy`
                still generates. `retired` rows are not listed at all.
            is_default (bool):
            price_usd_micros (None | str): USD micros per image, as a string — exact money, and JSON has one number type.
            is_stale (bool): Past the freshness window, **or undated**. An undated price reads as stale rather than fresh:
                we do not know when it was last true.
            captured_on (datetime.date | None | Unset): The day the figure was last checked. **Null** for a row priced
                before this column existed — never backfilled to today, because stamping a historical figure as freshly verified
                is the reassuring direction.
            age_days (int | None | Unset): How old the figure is, or **null** when nothing ever recorded a date. Not zero:
                "never checked" and "checked today" must not be the same value.
    """

    model_id: str
    provider: str
    display_name: str
    status: str
    is_default: bool
    price_usd_micros: None | str
    is_stale: bool
    captured_on: datetime.date | None | Unset = UNSET
    age_days: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        model_id = self.model_id

        provider = self.provider

        display_name = self.display_name

        status = self.status

        is_default = self.is_default

        price_usd_micros: None | str
        price_usd_micros = self.price_usd_micros

        is_stale = self.is_stale

        captured_on: None | str | Unset
        if isinstance(self.captured_on, Unset):
            captured_on = UNSET
        elif isinstance(self.captured_on, datetime.date):
            captured_on = self.captured_on.isoformat()
        else:
            captured_on = self.captured_on

        age_days: int | None | Unset
        if isinstance(self.age_days, Unset):
            age_days = UNSET
        else:
            age_days = self.age_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "model_id": model_id,
                "provider": provider,
                "display_name": display_name,
                "status": status,
                "is_default": is_default,
                "price_usd_micros": price_usd_micros,
                "is_stale": is_stale,
            }
        )
        if captured_on is not UNSET:
            field_dict["captured_on"] = captured_on
        if age_days is not UNSET:
            field_dict["age_days"] = age_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        model_id = d.pop("model_id")

        provider = d.pop("provider")

        display_name = d.pop("display_name")

        status = d.pop("status")

        is_default = d.pop("is_default")

        def _parse_price_usd_micros(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        price_usd_micros = _parse_price_usd_micros(d.pop("price_usd_micros"))

        is_stale = d.pop("is_stale")

        def _parse_captured_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                captured_on_type_0 = datetime.date.fromisoformat(data)

                return captured_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        captured_on = _parse_captured_on(d.pop("captured_on", UNSET))

        def _parse_age_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        age_days = _parse_age_days(d.pop("age_days", UNSET))

        admin_ai_image_model_price = cls(
            model_id=model_id,
            provider=provider,
            display_name=display_name,
            status=status,
            is_default=is_default,
            price_usd_micros=price_usd_micros,
            is_stale=is_stale,
            captured_on=captured_on,
            age_days=age_days,
        )

        admin_ai_image_model_price.additional_properties = d
        return admin_ai_image_model_price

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
