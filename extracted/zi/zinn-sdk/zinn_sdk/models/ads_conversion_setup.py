from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_conversion_setup_method import AdsConversionSetupMethod

if TYPE_CHECKING:
    from ..models.ads_conversion_setup_ga_4 import AdsConversionSetupGa4
    from ..models.ads_conversion_setup_server import AdsConversionSetupServer
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsConversionSetup")


@_attrs_define
class AdsConversionSetup:
    """One ad account's conversion setup (za-12, docs/1006 §80).

    Attributes:
        connection_id (UUID):
        platform (str):
        customer_id (str): The ad account id (digits) the customer links GA4 to.
        method (AdsConversionSetupMethod):
        quiet_days (int):
        recommended_quiet_days (int):
        quiet_days_min (int):
        quiet_days_max (int):
        ga4_property_id (str):
        ga4_key_events (list[str]):
        needs_reconnect (bool):
        failure (None | VendorFailure):
        ga4 (AdsConversionSetupGa4): Google only; empty on Microsoft.
        server (AdsConversionSetupServer):
    """

    connection_id: UUID
    platform: str
    customer_id: str
    method: AdsConversionSetupMethod
    quiet_days: int
    recommended_quiet_days: int
    quiet_days_min: int
    quiet_days_max: int
    ga4_property_id: str
    ga4_key_events: list[str]
    needs_reconnect: bool
    failure: None | VendorFailure
    ga4: AdsConversionSetupGa4
    server: AdsConversionSetupServer
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        connection_id = str(self.connection_id)

        platform = self.platform

        customer_id = self.customer_id

        method = self.method.value

        quiet_days = self.quiet_days

        recommended_quiet_days = self.recommended_quiet_days

        quiet_days_min = self.quiet_days_min

        quiet_days_max = self.quiet_days_max

        ga4_property_id = self.ga4_property_id

        ga4_key_events = self.ga4_key_events

        needs_reconnect = self.needs_reconnect

        failure: dict[str, Any] | None
        if isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        ga4 = self.ga4.to_dict()

        server = self.server.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "customer_id": customer_id,
                "method": method,
                "quiet_days": quiet_days,
                "recommended_quiet_days": recommended_quiet_days,
                "quiet_days_min": quiet_days_min,
                "quiet_days_max": quiet_days_max,
                "ga4_property_id": ga4_property_id,
                "ga4_key_events": ga4_key_events,
                "needs_reconnect": needs_reconnect,
                "failure": failure,
                "ga4": ga4,
                "server": server,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_conversion_setup_ga_4 import AdsConversionSetupGa4  # noqa: PLC0415
        from ..models.ads_conversion_setup_server import AdsConversionSetupServer  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = d.pop("platform")

        customer_id = d.pop("customer_id")

        method = AdsConversionSetupMethod(d.pop("method"))

        quiet_days = d.pop("quiet_days")

        recommended_quiet_days = d.pop("recommended_quiet_days")

        quiet_days_min = d.pop("quiet_days_min")

        quiet_days_max = d.pop("quiet_days_max")

        ga4_property_id = d.pop("ga4_property_id")

        ga4_key_events = cast(list[str], d.pop("ga4_key_events"))

        needs_reconnect = d.pop("needs_reconnect")

        def _parse_failure(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        failure = _parse_failure(d.pop("failure"))

        ga4 = AdsConversionSetupGa4.from_dict(d.pop("ga4"))

        server = AdsConversionSetupServer.from_dict(d.pop("server"))

        ads_conversion_setup = cls(
            connection_id=connection_id,
            platform=platform,
            customer_id=customer_id,
            method=method,
            quiet_days=quiet_days,
            recommended_quiet_days=recommended_quiet_days,
            quiet_days_min=quiet_days_min,
            quiet_days_max=quiet_days_max,
            ga4_property_id=ga4_property_id,
            ga4_key_events=ga4_key_events,
            needs_reconnect=needs_reconnect,
            failure=failure,
            ga4=ga4,
            server=server,
        )

        ads_conversion_setup.additional_properties = d
        return ads_conversion_setup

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
