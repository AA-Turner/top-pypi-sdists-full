from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_report_account import AdsReportAccount
    from ..models.ads_report_client import AdsReportClient
    from ..models.ads_report_detail_type_0 import AdsReportDetailType0


T = TypeVar("T", bound="AdsReport")


@_attrs_define
class AdsReport:
    """
    Attributes:
        window_days (int):
        first_day (datetime.date):
        last_day (datetime.date):
        clients (list[AdsReportClient]):
        accounts (list[AdsReportAccount]):
        detail (AdsReportDetailType0 | None):
    """

    window_days: int
    first_day: datetime.date
    last_day: datetime.date
    clients: list[AdsReportClient]
    accounts: list[AdsReportAccount]
    detail: AdsReportDetailType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_report_detail_type_0 import AdsReportDetailType0  # noqa: PLC0415

        window_days = self.window_days

        first_day = self.first_day.isoformat()

        last_day = self.last_day.isoformat()

        clients = []
        for clients_item_data in self.clients:
            clients_item = clients_item_data.to_dict()
            clients.append(clients_item)

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        detail: dict[str, Any] | None
        if isinstance(self.detail, AdsReportDetailType0):
            detail = self.detail.to_dict()
        else:
            detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_days": window_days,
                "first_day": first_day,
                "last_day": last_day,
                "clients": clients,
                "accounts": accounts,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_report_account import AdsReportAccount  # noqa: PLC0415
        from ..models.ads_report_client import AdsReportClient  # noqa: PLC0415
        from ..models.ads_report_detail_type_0 import AdsReportDetailType0  # noqa: PLC0415

        d = dict(src_dict)
        window_days = d.pop("window_days")

        first_day = datetime.date.fromisoformat(d.pop("first_day"))

        last_day = datetime.date.fromisoformat(d.pop("last_day"))

        clients = []
        _clients = d.pop("clients")
        for clients_item_data in _clients:
            clients_item = AdsReportClient.from_dict(clients_item_data)

            clients.append(clients_item)

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = AdsReportAccount.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        def _parse_detail(data: object) -> AdsReportDetailType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                detail_type_0 = AdsReportDetailType0.from_dict(data)

                return detail_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsReportDetailType0 | None, data)

        detail = _parse_detail(d.pop("detail"))

        ads_report = cls(
            window_days=window_days,
            first_day=first_day,
            last_day=last_day,
            clients=clients,
            accounts=accounts,
            detail=detail,
        )

        ads_report.additional_properties = d
        return ads_report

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
