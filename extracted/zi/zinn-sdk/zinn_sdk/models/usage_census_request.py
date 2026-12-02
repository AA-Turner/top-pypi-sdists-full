from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.usage_census_request_capabilities_item import UsageCensusRequestCapabilitiesItem


T = TypeVar("T", bound="UsageCensusRequest")


@_attrs_define
class UsageCensusRequest:
    """The capability registry as the caller holds it - normally `scripts/build-truth/capabilities.json`. It travels in the
    request because it lives outside the engine image's build context, so a copy inside the image would be a second
    population that drifts from the first.

        Attributes:
            capabilities (list[UsageCensusRequestCapabilitiesItem]): One entry per capability. Only `id` and `usage` are
                read; every other field is ignored, so the same document serves the report generator and this call.
    """

    capabilities: list[UsageCensusRequestCapabilitiesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        capabilities = []
        for capabilities_item_data in self.capabilities:
            capabilities_item = capabilities_item_data.to_dict()
            capabilities.append(capabilities_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "capabilities": capabilities,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.usage_census_request_capabilities_item import UsageCensusRequestCapabilitiesItem  # noqa: PLC0415

        d = dict(src_dict)
        capabilities = []
        _capabilities = d.pop("capabilities")
        for capabilities_item_data in _capabilities:
            capabilities_item = UsageCensusRequestCapabilitiesItem.from_dict(capabilities_item_data)

            capabilities.append(capabilities_item)

        usage_census_request = cls(
            capabilities=capabilities,
        )

        usage_census_request.additional_properties = d
        return usage_census_request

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
