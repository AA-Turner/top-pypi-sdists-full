from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.ads_saved_view_params_compare import AdsSavedViewParamsCompare
from ..models.ads_saved_view_params_grain import AdsSavedViewParamsGrain
from ..models.ads_saved_view_params_range import AdsSavedViewParamsRange
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsSavedViewParams")


@_attrs_define
class AdsSavedViewParams:
    """The `/ads/analytics` filters, exactly the analytics API's query parameters (only those set).

    Attributes:
        range_ (AdsSavedViewParamsRange | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        compare (AdsSavedViewParamsCompare | Unset):
        grain (AdsSavedViewParamsGrain | Unset):
        network (str | Unset):
        connection (str | Unset):
        campaign (str | Unset):
        country (str | Unset):
        device (str | Unset):
        offering (str | Unset):
        client (str | Unset):
        currency (str | Unset):
    """

    range_: AdsSavedViewParamsRange | Unset = UNSET
    from_: datetime.date | Unset = UNSET
    to: datetime.date | Unset = UNSET
    compare: AdsSavedViewParamsCompare | Unset = UNSET
    grain: AdsSavedViewParamsGrain | Unset = UNSET
    network: str | Unset = UNSET
    connection: str | Unset = UNSET
    campaign: str | Unset = UNSET
    country: str | Unset = UNSET
    device: str | Unset = UNSET
    offering: str | Unset = UNSET
    client: str | Unset = UNSET
    currency: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        range_: str | Unset = UNSET
        if not isinstance(self.range_, Unset):
            range_ = self.range_.value

        from_: str | Unset = UNSET
        if not isinstance(self.from_, Unset):
            from_ = self.from_.isoformat()

        to: str | Unset = UNSET
        if not isinstance(self.to, Unset):
            to = self.to.isoformat()

        compare: str | Unset = UNSET
        if not isinstance(self.compare, Unset):
            compare = self.compare.value

        grain: str | Unset = UNSET
        if not isinstance(self.grain, Unset):
            grain = self.grain.value

        network = self.network

        connection = self.connection

        campaign = self.campaign

        country = self.country

        device = self.device

        offering = self.offering

        client = self.client

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if range_ is not UNSET:
            field_dict["range"] = range_
        if from_ is not UNSET:
            field_dict["from"] = from_
        if to is not UNSET:
            field_dict["to"] = to
        if compare is not UNSET:
            field_dict["compare"] = compare
        if grain is not UNSET:
            field_dict["grain"] = grain
        if network is not UNSET:
            field_dict["network"] = network
        if connection is not UNSET:
            field_dict["connection"] = connection
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if country is not UNSET:
            field_dict["country"] = country
        if device is not UNSET:
            field_dict["device"] = device
        if offering is not UNSET:
            field_dict["offering"] = offering
        if client is not UNSET:
            field_dict["client"] = client
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _range_ = d.pop("range", UNSET)
        range_: AdsSavedViewParamsRange | Unset
        if isinstance(_range_, Unset):
            range_ = UNSET
        else:
            range_ = AdsSavedViewParamsRange(_range_)

        _from_ = d.pop("from", UNSET)
        from_: datetime.date | Unset
        if isinstance(_from_, Unset):
            from_ = UNSET
        else:
            from_ = datetime.date.fromisoformat(_from_)

        _to = d.pop("to", UNSET)
        to: datetime.date | Unset
        if isinstance(_to, Unset):
            to = UNSET
        else:
            to = datetime.date.fromisoformat(_to)

        _compare = d.pop("compare", UNSET)
        compare: AdsSavedViewParamsCompare | Unset
        if isinstance(_compare, Unset):
            compare = UNSET
        else:
            compare = AdsSavedViewParamsCompare(_compare)

        _grain = d.pop("grain", UNSET)
        grain: AdsSavedViewParamsGrain | Unset
        if isinstance(_grain, Unset):
            grain = UNSET
        else:
            grain = AdsSavedViewParamsGrain(_grain)

        network = d.pop("network", UNSET)

        connection = d.pop("connection", UNSET)

        campaign = d.pop("campaign", UNSET)

        country = d.pop("country", UNSET)

        device = d.pop("device", UNSET)

        offering = d.pop("offering", UNSET)

        client = d.pop("client", UNSET)

        currency = d.pop("currency", UNSET)

        ads_saved_view_params = cls(
            range_=range_,
            from_=from_,
            to=to,
            compare=compare,
            grain=grain,
            network=network,
            connection=connection,
            campaign=campaign,
            country=country,
            device=device,
            offering=offering,
            client=client,
            currency=currency,
        )

        return ads_saved_view_params
