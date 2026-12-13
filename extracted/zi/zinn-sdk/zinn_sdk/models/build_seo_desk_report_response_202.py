from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.build_seo_desk_report_response_202_status import BuildSeoDeskReportResponse202Status

if TYPE_CHECKING:
    from ..models.seo_desk_price import SeoDeskPrice


T = TypeVar("T", bound="BuildSeoDeskReportResponse202")


@_attrs_define
class BuildSeoDeskReportResponse202:
    """
    Attributes:
        id (UUID):
        status (BuildSeoDeskReportResponse202Status):
        price (SeoDeskPrice): What rank checks cost you, in micros of USD Zinn® credit, from the `rank_check` price row.
            `null` when no price is set (no report is started then). `included_with_plan` is true when your active hosting
            plan (hosting, agency or reseller/white-label, in good standing) includes the desk: a report's rank checks then
            cost 0 (`report_rank_checks_micros` is 0) and `rank_check_micros` shows the list price.
    """

    id: UUID
    status: BuildSeoDeskReportResponse202Status
    price: SeoDeskPrice
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        price = self.price.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "price": price,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_desk_price import SeoDeskPrice  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = BuildSeoDeskReportResponse202Status(d.pop("status"))

        price = SeoDeskPrice.from_dict(d.pop("price"))

        build_seo_desk_report_response_202 = cls(
            id=id,
            status=status,
            price=price,
        )

        build_seo_desk_report_response_202.additional_properties = d
        return build_seo_desk_report_response_202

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
