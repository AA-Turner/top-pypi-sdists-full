from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_row_device import AdsAnalyticsRowDevice
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_analytics_figures import AdsAnalyticsFigures


T = TypeVar("T", bound="AdsAnalyticsRow")


@_attrs_define
class AdsAnalyticsRow:
    """
    Attributes:
        cost_micros (int):
        value_micros (int):
        conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
            biddable goal or not (Microsoft `AllConversions`, Google `metrics.all_conversions`; a day stored before that
            column read its biddable figure).
        clicks (int):
        impressions (int):
        roas_bp (int | None):
        cpa_micros (int | None):
        cpc_micros (int | None):
        ctr_bp (int | None):
        conv_rate_bp (int | None):
        key (str):
        label (str):
        previous (AdsAnalyticsFigures | None):
        currencies (list[str]):
        spark_cost_micros (list[int]):
        network (str | Unset):
        connection_id (UUID | Unset):
        org_id (UUID | Unset):
        campaign_id (str | Unset):
        account (str | Unset):
        country (str | Unset):
        device (AdsAnalyticsRowDevice | Unset): za-282: the device of a `by=device` row.
        offering_id (None | Unset | UUID):
        kind (str | Unset):
        assigned (bool | Unset):
        own (bool | Unset): za-287: a `by=client` row that is the agency's OWN accounts (not a client's).
    """

    cost_micros: int
    value_micros: int
    conversions_milli: int
    clicks: int
    impressions: int
    roas_bp: int | None
    cpa_micros: int | None
    cpc_micros: int | None
    ctr_bp: int | None
    conv_rate_bp: int | None
    key: str
    label: str
    previous: AdsAnalyticsFigures | None
    currencies: list[str]
    spark_cost_micros: list[int]
    network: str | Unset = UNSET
    connection_id: UUID | Unset = UNSET
    org_id: UUID | Unset = UNSET
    campaign_id: str | Unset = UNSET
    account: str | Unset = UNSET
    country: str | Unset = UNSET
    device: AdsAnalyticsRowDevice | Unset = UNSET
    offering_id: None | Unset | UUID = UNSET
    kind: str | Unset = UNSET
    assigned: bool | Unset = UNSET
    own: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_analytics_figures import AdsAnalyticsFigures  # noqa: PLC0415

        cost_micros = self.cost_micros

        value_micros = self.value_micros

        conversions_milli = self.conversions_milli

        clicks = self.clicks

        impressions = self.impressions

        roas_bp: int | None
        roas_bp = self.roas_bp

        cpa_micros: int | None
        cpa_micros = self.cpa_micros

        cpc_micros: int | None
        cpc_micros = self.cpc_micros

        ctr_bp: int | None
        ctr_bp = self.ctr_bp

        conv_rate_bp: int | None
        conv_rate_bp = self.conv_rate_bp

        key = self.key

        label = self.label

        previous: dict[str, Any] | None
        if isinstance(self.previous, AdsAnalyticsFigures):
            previous = self.previous.to_dict()
        else:
            previous = self.previous

        currencies = self.currencies

        spark_cost_micros = self.spark_cost_micros

        network = self.network

        connection_id: str | Unset = UNSET
        if not isinstance(self.connection_id, Unset):
            connection_id = str(self.connection_id)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        campaign_id = self.campaign_id

        account = self.account

        country = self.country

        device: str | Unset = UNSET
        if not isinstance(self.device, Unset):
            device = self.device.value

        offering_id: None | str | Unset
        if isinstance(self.offering_id, Unset):
            offering_id = UNSET
        elif isinstance(self.offering_id, UUID):
            offering_id = str(self.offering_id)
        else:
            offering_id = self.offering_id

        kind = self.kind

        assigned = self.assigned

        own = self.own

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cost_micros": cost_micros,
                "value_micros": value_micros,
                "conversions_milli": conversions_milli,
                "clicks": clicks,
                "impressions": impressions,
                "roas_bp": roas_bp,
                "cpa_micros": cpa_micros,
                "cpc_micros": cpc_micros,
                "ctr_bp": ctr_bp,
                "conv_rate_bp": conv_rate_bp,
                "key": key,
                "label": label,
                "previous": previous,
                "currencies": currencies,
                "spark_cost_micros": spark_cost_micros,
            }
        )
        if network is not UNSET:
            field_dict["network"] = network
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if campaign_id is not UNSET:
            field_dict["campaign_id"] = campaign_id
        if account is not UNSET:
            field_dict["account"] = account
        if country is not UNSET:
            field_dict["country"] = country
        if device is not UNSET:
            field_dict["device"] = device
        if offering_id is not UNSET:
            field_dict["offering_id"] = offering_id
        if kind is not UNSET:
            field_dict["kind"] = kind
        if assigned is not UNSET:
            field_dict["assigned"] = assigned
        if own is not UNSET:
            field_dict["own"] = own

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_figures import AdsAnalyticsFigures  # noqa: PLC0415

        d = dict(src_dict)
        cost_micros = d.pop("cost_micros")

        value_micros = d.pop("value_micros")

        conversions_milli = d.pop("conversions_milli")

        clicks = d.pop("clicks")

        impressions = d.pop("impressions")

        def _parse_roas_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        roas_bp = _parse_roas_bp(d.pop("roas_bp"))

        def _parse_cpa_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cpa_micros = _parse_cpa_micros(d.pop("cpa_micros"))

        def _parse_cpc_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cpc_micros = _parse_cpc_micros(d.pop("cpc_micros"))

        def _parse_ctr_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ctr_bp = _parse_ctr_bp(d.pop("ctr_bp"))

        def _parse_conv_rate_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        conv_rate_bp = _parse_conv_rate_bp(d.pop("conv_rate_bp"))

        key = d.pop("key")

        label = d.pop("label")

        def _parse_previous(data: object) -> AdsAnalyticsFigures | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                previous_type_1 = AdsAnalyticsFigures.from_dict(data)

                return previous_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAnalyticsFigures | None, data)

        previous = _parse_previous(d.pop("previous"))

        currencies = cast(list[str], d.pop("currencies"))

        spark_cost_micros = cast(list[int], d.pop("spark_cost_micros"))

        network = d.pop("network", UNSET)

        _connection_id = d.pop("connection_id", UNSET)
        connection_id: UUID | Unset
        if isinstance(_connection_id, Unset):
            connection_id = UNSET
        else:
            connection_id = UUID(_connection_id)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        campaign_id = d.pop("campaign_id", UNSET)

        account = d.pop("account", UNSET)

        country = d.pop("country", UNSET)

        _device = d.pop("device", UNSET)
        device: AdsAnalyticsRowDevice | Unset
        if isinstance(_device, Unset):
            device = UNSET
        else:
            device = AdsAnalyticsRowDevice(_device)

        def _parse_offering_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                offering_id_type_0 = UUID(data)

                return offering_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        offering_id = _parse_offering_id(d.pop("offering_id", UNSET))

        kind = d.pop("kind", UNSET)

        assigned = d.pop("assigned", UNSET)

        own = d.pop("own", UNSET)

        ads_analytics_row = cls(
            cost_micros=cost_micros,
            value_micros=value_micros,
            conversions_milli=conversions_milli,
            clicks=clicks,
            impressions=impressions,
            roas_bp=roas_bp,
            cpa_micros=cpa_micros,
            cpc_micros=cpc_micros,
            ctr_bp=ctr_bp,
            conv_rate_bp=conv_rate_bp,
            key=key,
            label=label,
            previous=previous,
            currencies=currencies,
            spark_cost_micros=spark_cost_micros,
            network=network,
            connection_id=connection_id,
            org_id=org_id,
            campaign_id=campaign_id,
            account=account,
            country=country,
            device=device,
            offering_id=offering_id,
            kind=kind,
            assigned=assigned,
            own=own,
        )

        ads_analytics_row.additional_properties = d
        return ads_analytics_row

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
