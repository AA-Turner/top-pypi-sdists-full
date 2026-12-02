from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_acquisition_quality_basis_item import AdsAcquisitionQualityBasisItem

if TYPE_CHECKING:
    from ..models.ads_acquisition_quality_row import AdsAcquisitionQualityRow
    from ..models.ads_acquisition_quality_rule import AdsAcquisitionQualityRule
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="AdsAcquisitionQuality")


@_attrs_define
class AdsAcquisitionQuality:
    """Customer quality by advert on one connection (za-215, docs/1006 §45).

    Attributes:
        as_of (datetime.datetime | None):
        total (int): Every term in the report, across all pages.
        page (PageMeta):
        basis (list[AdsAcquisitionQualityBasisItem]):
        paid (int): Paid customers an advert term acquired.
        bad (int):
        baseline_bp (int): The whole account's bad-customer rate, basis points.
        rule (AdsAcquisitionQualityRule):
        data (list[AdsAcquisitionQualityRow]):
    """

    as_of: datetime.datetime | None
    total: int
    page: PageMeta
    basis: list[AdsAcquisitionQualityBasisItem]
    paid: int
    bad: int
    baseline_bp: int
    rule: AdsAcquisitionQualityRule
    data: list[AdsAcquisitionQualityRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        as_of: None | str
        if isinstance(self.as_of, datetime.datetime):
            as_of = self.as_of.isoformat()
        else:
            as_of = self.as_of

        total = self.total

        page = self.page.to_dict()

        basis = []
        for basis_item_data in self.basis:
            basis_item = basis_item_data.value
            basis.append(basis_item)

        paid = self.paid

        bad = self.bad

        baseline_bp = self.baseline_bp

        rule = self.rule.to_dict()

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "as_of": as_of,
                "total": total,
                "page": page,
                "basis": basis,
                "paid": paid,
                "bad": bad,
                "baseline_bp": baseline_bp,
                "rule": rule,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_acquisition_quality_row import AdsAcquisitionQualityRow  # noqa: PLC0415
        from ..models.ads_acquisition_quality_rule import AdsAcquisitionQualityRule  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_as_of(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                as_of_type_0 = datetime.datetime.fromisoformat(data)

                return as_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        as_of = _parse_as_of(d.pop("as_of"))

        total = d.pop("total")

        page = PageMeta.from_dict(d.pop("page"))

        basis = []
        _basis = d.pop("basis")
        for basis_item_data in _basis:
            basis_item = AdsAcquisitionQualityBasisItem(basis_item_data)

            basis.append(basis_item)

        paid = d.pop("paid")

        bad = d.pop("bad")

        baseline_bp = d.pop("baseline_bp")

        rule = AdsAcquisitionQualityRule.from_dict(d.pop("rule"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsAcquisitionQualityRow.from_dict(data_item_data)

            data.append(data_item)

        ads_acquisition_quality = cls(
            as_of=as_of,
            total=total,
            page=page,
            basis=basis,
            paid=paid,
            bad=bad,
            baseline_bp=baseline_bp,
            rule=rule,
            data=data,
        )

        ads_acquisition_quality.additional_properties = d
        return ads_acquisition_quality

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
