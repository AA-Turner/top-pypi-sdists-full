from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_truth_check import AdsAnalyticsTruthCheck


T = TypeVar("T", bound="AdsAnalyticsTruthAccount")


@_attrs_define
class AdsAnalyticsTruthAccount:
    """
    Attributes:
        connection_id (UUID):
        label (str):
        network (str):
        network_conversions_milli (int): BIDDABLE: this account's conversions on the goals that count for bidding; a
            sale on any other goal is recorded by the network but not counted here.
        measured_conversions (int):
        gap_bp (int | None): (measured - network) / measured in basis points; negative = the network counts more than
            happened; `null` with nothing measured.
        check (AdsAnalyticsTruthCheck | None):
    """

    connection_id: UUID
    label: str
    network: str
    network_conversions_milli: int
    measured_conversions: int
    gap_bp: int | None
    check: AdsAnalyticsTruthCheck | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_analytics_truth_check import AdsAnalyticsTruthCheck  # noqa: PLC0415

        connection_id = str(self.connection_id)

        label = self.label

        network = self.network

        network_conversions_milli = self.network_conversions_milli

        measured_conversions = self.measured_conversions

        gap_bp: int | None
        gap_bp = self.gap_bp

        check: dict[str, Any] | None
        if isinstance(self.check, AdsAnalyticsTruthCheck):
            check = self.check.to_dict()
        else:
            check = self.check

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "label": label,
                "network": network,
                "network_conversions_milli": network_conversions_milli,
                "measured_conversions": measured_conversions,
                "gap_bp": gap_bp,
                "check": check,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_truth_check import AdsAnalyticsTruthCheck  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        label = d.pop("label")

        network = d.pop("network")

        network_conversions_milli = d.pop("network_conversions_milli")

        measured_conversions = d.pop("measured_conversions")

        def _parse_gap_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gap_bp = _parse_gap_bp(d.pop("gap_bp"))

        def _parse_check(data: object) -> AdsAnalyticsTruthCheck | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                check_type_1 = AdsAnalyticsTruthCheck.from_dict(data)

                return check_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAnalyticsTruthCheck | None, data)

        check = _parse_check(d.pop("check"))

        ads_analytics_truth_account = cls(
            connection_id=connection_id,
            label=label,
            network=network,
            network_conversions_milli=network_conversions_milli,
            measured_conversions=measured_conversions,
            gap_bp=gap_bp,
            check=check,
        )

        ads_analytics_truth_account.additional_properties = d
        return ads_analytics_truth_account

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
