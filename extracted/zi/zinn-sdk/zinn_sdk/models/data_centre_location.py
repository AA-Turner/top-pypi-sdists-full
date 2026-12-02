from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DataCentreLocation")


@_attrs_define
class DataCentreLocation:
    """One data centre the platform has activated and can create sites in. Carries no display name on purpose: the
    customer-facing city and country are translated strings the client resolves from `code`, and a flag is decorative —
    never the accessible name (docs/62 §3.5).

        Attributes:
            code (str): The lowercase vendor location code, and the i18n key suffix. Example: lhr.
            country (str): ISO-3166 alpha-2, or empty when unknown. Empty is honest — the client renders no flag rather than
                a wrong one. Example: GB.
    """

    code: str
    country: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        country = self.country

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "country": country,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        country = d.pop("country")

        data_centre_location = cls(
            code=code,
            country=country,
        )

        return data_centre_location
