from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dac_7_filing import Dac7Filing
    from ..models.dac_7_seller import Dac7Seller


T = TypeVar("T", bound="Dac7Overview")


@_attrs_define
class Dac7Overview:
    """
    Attributes:
        year (int | None): The reporting year these figures cover, or null when the marketplace has had no third-party
            seller income at all. ⛔ Null is "no obligation exists", never "we could not look".
        years (list[int]): Every year with an obligation, newest first.
        filings (list[Dac7Filing]):
        sellers (list[Dac7Seller]):
        blocked_count (int): Sellers that cannot be reported until their data is complete. While this is non-zero the
            XML download refuses, because omitting them would be an under-report.
        excluded_internal (list[str]): Sellers deliberately WITHHELD from the return because their organisation is one
            of ours — a test or internal tenant (`docs/331`). ⛔ Named rather than counted: an empty `sellers` list caused by
            "no third party traded" and one caused by "every seller who traded was ours" are wildly different facts about a
            tax return, and only this field tells them apart.
        operator_configured (bool): Whether the HMRC platform operator ID and TIN are set. ⛔ Reported here rather than
            discovered as a 422 on download — without them there is no submittable file at all, and a screen that only says
            so when you press the button has wasted the press.
        operator_id_env (str | Unset):
        deadline_note (str | Unset):
    """

    year: int | None
    years: list[int]
    filings: list[Dac7Filing]
    sellers: list[Dac7Seller]
    blocked_count: int
    excluded_internal: list[str]
    operator_configured: bool
    operator_id_env: str | Unset = UNSET
    deadline_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        year: int | None
        year = self.year

        years = self.years

        filings = []
        for filings_item_data in self.filings:
            filings_item = filings_item_data.to_dict()
            filings.append(filings_item)

        sellers = []
        for sellers_item_data in self.sellers:
            sellers_item = sellers_item_data.to_dict()
            sellers.append(sellers_item)

        blocked_count = self.blocked_count

        excluded_internal = self.excluded_internal

        operator_configured = self.operator_configured

        operator_id_env = self.operator_id_env

        deadline_note = self.deadline_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "year": year,
                "years": years,
                "filings": filings,
                "sellers": sellers,
                "blocked_count": blocked_count,
                "excluded_internal": excluded_internal,
                "operator_configured": operator_configured,
            }
        )
        if operator_id_env is not UNSET:
            field_dict["operator_id_env"] = operator_id_env
        if deadline_note is not UNSET:
            field_dict["deadline_note"] = deadline_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dac_7_filing import Dac7Filing  # noqa: PLC0415
        from ..models.dac_7_seller import Dac7Seller  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_year(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        year = _parse_year(d.pop("year"))

        years = cast(list[int], d.pop("years"))

        filings = []
        _filings = d.pop("filings")
        for filings_item_data in _filings:
            filings_item = Dac7Filing.from_dict(filings_item_data)

            filings.append(filings_item)

        sellers = []
        _sellers = d.pop("sellers")
        for sellers_item_data in _sellers:
            sellers_item = Dac7Seller.from_dict(sellers_item_data)

            sellers.append(sellers_item)

        blocked_count = d.pop("blocked_count")

        excluded_internal = cast(list[str], d.pop("excluded_internal"))

        operator_configured = d.pop("operator_configured")

        operator_id_env = d.pop("operator_id_env", UNSET)

        deadline_note = d.pop("deadline_note", UNSET)

        dac_7_overview = cls(
            year=year,
            years=years,
            filings=filings,
            sellers=sellers,
            blocked_count=blocked_count,
            excluded_internal=excluded_internal,
            operator_configured=operator_configured,
            operator_id_env=operator_id_env,
            deadline_note=deadline_note,
        )

        dac_7_overview.additional_properties = d
        return dac_7_overview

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
