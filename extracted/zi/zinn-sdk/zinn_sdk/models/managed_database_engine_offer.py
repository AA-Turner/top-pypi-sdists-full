from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_engine_offer_engine import ManagedDatabaseEngineOfferEngine

if TYPE_CHECKING:
    from ..models.managed_database_offered_version import ManagedDatabaseOfferedVersion
    from ..models.managed_database_size import ManagedDatabaseSize


T = TypeVar("T", bound="ManagedDatabaseEngineOffer")


@_attrs_define
class ManagedDatabaseEngineOffer:
    """One engine and everything on sale for it. ⛔ Sizes are **per engine** and are not interchangeable: a highly-available
    MySQL runs three members and two router pods where the PostgreSQL row of the same shape runs two pods, so the two
    ladders are the same capacity at different prices.

        Attributes:
            engine (ManagedDatabaseEngineOfferEngine):
            label (str): PostgreSQL / MySQL, as a customer sees it.
            default_port (int):
            sizes (list[ManagedDatabaseSize]):
            versions (list[ManagedDatabaseOfferedVersion]):
            default_version (str): The version a customer gets if they express no preference. ⛔ Never a version offered only
                under a carve-out — see `past_upstream_eol`.
    """

    engine: ManagedDatabaseEngineOfferEngine
    label: str
    default_port: int
    sizes: list[ManagedDatabaseSize]
    versions: list[ManagedDatabaseOfferedVersion]
    default_version: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        engine = self.engine.value

        label = self.label

        default_port = self.default_port

        sizes = []
        for sizes_item_data in self.sizes:
            sizes_item = sizes_item_data.to_dict()
            sizes.append(sizes_item)

        versions = []
        for versions_item_data in self.versions:
            versions_item = versions_item_data.to_dict()
            versions.append(versions_item)

        default_version = self.default_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "engine": engine,
                "label": label,
                "default_port": default_port,
                "sizes": sizes,
                "versions": versions,
                "default_version": default_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.managed_database_offered_version import ManagedDatabaseOfferedVersion  # noqa: PLC0415
        from ..models.managed_database_size import ManagedDatabaseSize  # noqa: PLC0415

        d = dict(src_dict)
        engine = ManagedDatabaseEngineOfferEngine(d.pop("engine"))

        label = d.pop("label")

        default_port = d.pop("default_port")

        sizes = []
        _sizes = d.pop("sizes")
        for sizes_item_data in _sizes:
            sizes_item = ManagedDatabaseSize.from_dict(sizes_item_data)

            sizes.append(sizes_item)

        versions = []
        _versions = d.pop("versions")
        for versions_item_data in _versions:
            versions_item = ManagedDatabaseOfferedVersion.from_dict(versions_item_data)

            versions.append(versions_item)

        default_version = d.pop("default_version")

        managed_database_engine_offer = cls(
            engine=engine,
            label=label,
            default_port=default_port,
            sizes=sizes,
            versions=versions,
            default_version=default_version,
        )

        managed_database_engine_offer.additional_properties = d
        return managed_database_engine_offer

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
