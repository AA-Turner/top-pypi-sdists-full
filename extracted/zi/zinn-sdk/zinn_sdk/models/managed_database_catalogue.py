from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_catalogue_default_engine import ManagedDatabaseCatalogueDefaultEngine

if TYPE_CHECKING:
    from ..models.managed_database_engine_offer import ManagedDatabaseEngineOffer
    from ..models.managed_database_engine_version import ManagedDatabaseEngineVersion
    from ..models.managed_database_size import ManagedDatabaseSize


T = TypeVar("T", bound="ManagedDatabaseCatalogue")


@_attrs_define
class ManagedDatabaseCatalogue:
    """What may be bought right now, **per engine**. `engines` is the field to read; `sizes`, `engine_versions` and
    `default_engine_version` describe the default engine only and are retained so a browser holding a cached bundle
    keeps working across the release that added MySQL.

        Attributes:
            engines (list[ManagedDatabaseEngineOffer]):
            default_engine (ManagedDatabaseCatalogueDefaultEngine):
            sizes (list[ManagedDatabaseSize]): The default engine's ladder. Use `engines[].sizes`.
            engine_versions (list[ManagedDatabaseEngineVersion]): The default engine's versions. Use `engines[].versions`.
            default_engine_version (int):
    """

    engines: list[ManagedDatabaseEngineOffer]
    default_engine: ManagedDatabaseCatalogueDefaultEngine
    sizes: list[ManagedDatabaseSize]
    engine_versions: list[ManagedDatabaseEngineVersion]
    default_engine_version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        engines = []
        for engines_item_data in self.engines:
            engines_item = engines_item_data.to_dict()
            engines.append(engines_item)

        default_engine = self.default_engine.value

        sizes = []
        for sizes_item_data in self.sizes:
            sizes_item = sizes_item_data.to_dict()
            sizes.append(sizes_item)

        engine_versions = []
        for engine_versions_item_data in self.engine_versions:
            engine_versions_item = engine_versions_item_data.to_dict()
            engine_versions.append(engine_versions_item)

        default_engine_version = self.default_engine_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "engines": engines,
                "default_engine": default_engine,
                "sizes": sizes,
                "engine_versions": engine_versions,
                "default_engine_version": default_engine_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.managed_database_engine_offer import ManagedDatabaseEngineOffer  # noqa: PLC0415
        from ..models.managed_database_engine_version import ManagedDatabaseEngineVersion  # noqa: PLC0415
        from ..models.managed_database_size import ManagedDatabaseSize  # noqa: PLC0415

        d = dict(src_dict)
        engines = []
        _engines = d.pop("engines")
        for engines_item_data in _engines:
            engines_item = ManagedDatabaseEngineOffer.from_dict(engines_item_data)

            engines.append(engines_item)

        default_engine = ManagedDatabaseCatalogueDefaultEngine(d.pop("default_engine"))

        sizes = []
        _sizes = d.pop("sizes")
        for sizes_item_data in _sizes:
            sizes_item = ManagedDatabaseSize.from_dict(sizes_item_data)

            sizes.append(sizes_item)

        engine_versions = []
        _engine_versions = d.pop("engine_versions")
        for engine_versions_item_data in _engine_versions:
            engine_versions_item = ManagedDatabaseEngineVersion.from_dict(engine_versions_item_data)

            engine_versions.append(engine_versions_item)

        default_engine_version = d.pop("default_engine_version")

        managed_database_catalogue = cls(
            engines=engines,
            default_engine=default_engine,
            sizes=sizes,
            engine_versions=engine_versions,
            default_engine_version=default_engine_version,
        )

        managed_database_catalogue.additional_properties = d
        return managed_database_catalogue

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
