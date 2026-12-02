from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_create_engine import ManagedDatabaseCreateEngine
from ..types import UNSET, Unset

T = TypeVar("T", bound="ManagedDatabaseCreate")


@_attrs_define
class ManagedDatabaseCreate:
    """
    Attributes:
        label (str):
        size (str): A size code from `GET /v1/databases/catalogue`.
        engine (ManagedDatabaseCreateEngine | Unset): Optional. Omitted uses PostgreSQL. ⛔ Must match the engine the
            `size` code belongs to — a MySQL request carrying a `db_pg_*` size is refused, because it would run one engine
            and bill the other.
        engine_version (str | Unset): Optional engine version — `"18"`, `"8.4"`. Omitted uses the newest we offer for
            the chosen engine. ⛔ A version too close to end of life is refused **by name** rather than silently substituted:
            a customer who asked for one thing and received another finds out when their application breaks.
    """

    label: str
    size: str
    engine: ManagedDatabaseCreateEngine | Unset = UNSET
    engine_version: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        size = self.size

        engine: str | Unset = UNSET
        if not isinstance(self.engine, Unset):
            engine = self.engine.value

        engine_version = self.engine_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "size": size,
            }
        )
        if engine is not UNSET:
            field_dict["engine"] = engine
        if engine_version is not UNSET:
            field_dict["engine_version"] = engine_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        size = d.pop("size")

        _engine = d.pop("engine", UNSET)
        engine: ManagedDatabaseCreateEngine | Unset
        if isinstance(_engine, Unset):
            engine = UNSET
        else:
            engine = ManagedDatabaseCreateEngine(_engine)

        engine_version = d.pop("engine_version", UNSET)

        managed_database_create = cls(
            label=label,
            size=size,
            engine=engine,
            engine_version=engine_version,
        )

        managed_database_create.additional_properties = d
        return managed_database_create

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
