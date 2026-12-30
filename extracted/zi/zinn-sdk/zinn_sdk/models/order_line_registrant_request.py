from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.order_line_registrant_request_registry_data import OrderLineRegistrantRequestRegistryData
    from ..models.registrant import Registrant


T = TypeVar("T", bound="OrderLineRegistrantRequest")


@_attrs_define
class OrderLineRegistrantRequest:
    """
    Attributes:
        registrant (Registrant): Who a domain is registered to — the ICANN registrant. Validated as a registrar would:
            every field except `org_name` and `state` is required, `country` is ISO 3166-1 alpha-2, and `phone` must be
            international with its country code.
        registry_data (OrderLineRegistrantRequestRegistryData | Unset): The fields this domain's registry demands, as
            `getTldRequirements` lists them.
    """

    registrant: Registrant
    registry_data: OrderLineRegistrantRequestRegistryData | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        registrant = self.registrant.to_dict()

        registry_data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.registry_data, Unset):
            registry_data = self.registry_data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "registrant": registrant,
            }
        )
        if registry_data is not UNSET:
            field_dict["registry_data"] = registry_data

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.order_line_registrant_request_registry_data import OrderLineRegistrantRequestRegistryData  # noqa: PLC0415
        from ..models.registrant import Registrant  # noqa: PLC0415

        d = dict(src_dict)
        registrant = Registrant.from_dict(d.pop("registrant"))

        _registry_data = d.pop("registry_data", UNSET)
        registry_data: OrderLineRegistrantRequestRegistryData | Unset
        if isinstance(_registry_data, Unset):
            registry_data = UNSET
        else:
            registry_data = OrderLineRegistrantRequestRegistryData.from_dict(_registry_data)

        order_line_registrant_request = cls(
            registrant=registrant,
            registry_data=registry_data,
        )

        order_line_registrant_request.additional_properties = d
        return order_line_registrant_request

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
