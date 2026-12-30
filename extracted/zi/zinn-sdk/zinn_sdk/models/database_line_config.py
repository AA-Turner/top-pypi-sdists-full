from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.database_line_config_engine import DatabaseLineConfigEngine
from ..types import UNSET, Unset

T = TypeVar("T", bound="DatabaseLineConfig")


@_attrs_define
class DatabaseLineConfig:
    """The managed database a `managed_database` cart line buys.

    The values are **not trusted from here**: the engine re-resolves the whole purchase through the same validator
    fulfilment will use, so a size that is not on sale, a version we do not run, an engine/size mismatch, a name the
    organisation already uses or an account out of good standing is a `422` at add-to-cart — while the customer can
    still fix it, and before any money moves.

    `label` and `size` are required for a new database.: a line with `read_copy_of` buys a READ COPY of that existing
    PostgreSQL or highly available MySQL database instead; it is priced at the copied database's own plan, takes its
    label and size from it, and is refused with a `422` for a single-node MySQL, Valkey, a database that is not
    available yet, or one already at the read-copy limit.

        Attributes:
            read_copy_of (UUID | Unset): The id of an existing PostgreSQL or highly available MySQL database to buy a read
                copy of. When set, `label`, `size`, `engine` and `engine_version` are ignored.
            label (str | Unset): What the customer calls the database. Theirs, shown back verbatim, and never sent to the
                infrastructure — the cluster is named from the row's own id.
            size (str | Unset): A size code from `GET /v1/databases/catalogue` (`db_pg_s`, `db_my_m`). It is also the
                catalogue plan code that carries the price, so the two can never disagree.
            engine (DatabaseLineConfigEngine | Unset): Omitted uses the default engine. Must match the engine the `size`
                belongs to.
            engine_version (str | Unset): The engine major (`"18"`, `"8.4"`). Omitted resolves to the newest we offer for
                that engine, excluding any past-end-of-life carve-out, and the resolved value is pinned onto the line so the
                invoice and the built cluster agree.
            attach_to_app (UUID | Unset): Optional. The id of a Zinn® Deploy app of the same organisation. When the database
                is ready, the platform connects the app to it by itself: it stores the address as a secret (`DATABASE_URL`,
                `REDIS_URL` for Redis, `MYSQL_URL` for a MySQL database when `DATABASE_URL` is taken) and starts a new release.
                A name the app already uses is never replaced, and a new PostgreSQL is not connected to an app that has a free
                database; connect it by hand then. The buyer needs the rights that `POST /v1/containers/{appId}/databases` asks
                for, else the answer is a `404`.
    """

    read_copy_of: UUID | Unset = UNSET
    label: str | Unset = UNSET
    size: str | Unset = UNSET
    engine: DatabaseLineConfigEngine | Unset = UNSET
    engine_version: str | Unset = UNSET
    attach_to_app: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        read_copy_of: str | Unset = UNSET
        if not isinstance(self.read_copy_of, Unset):
            read_copy_of = str(self.read_copy_of)

        label = self.label

        size = self.size

        engine: str | Unset = UNSET
        if not isinstance(self.engine, Unset):
            engine = self.engine.value

        engine_version = self.engine_version

        attach_to_app: str | Unset = UNSET
        if not isinstance(self.attach_to_app, Unset):
            attach_to_app = str(self.attach_to_app)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if read_copy_of is not UNSET:
            field_dict["read_copy_of"] = read_copy_of
        if label is not UNSET:
            field_dict["label"] = label
        if size is not UNSET:
            field_dict["size"] = size
        if engine is not UNSET:
            field_dict["engine"] = engine
        if engine_version is not UNSET:
            field_dict["engine_version"] = engine_version
        if attach_to_app is not UNSET:
            field_dict["attach_to_app"] = attach_to_app

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _read_copy_of = d.pop("read_copy_of", UNSET)
        read_copy_of: UUID | Unset
        if isinstance(_read_copy_of, Unset):
            read_copy_of = UNSET
        else:
            read_copy_of = UUID(_read_copy_of)

        label = d.pop("label", UNSET)

        size = d.pop("size", UNSET)

        _engine = d.pop("engine", UNSET)
        engine: DatabaseLineConfigEngine | Unset
        if isinstance(_engine, Unset):
            engine = UNSET
        else:
            engine = DatabaseLineConfigEngine(_engine)

        engine_version = d.pop("engine_version", UNSET)

        _attach_to_app = d.pop("attach_to_app", UNSET)
        attach_to_app: UUID | Unset
        if isinstance(_attach_to_app, Unset):
            attach_to_app = UNSET
        else:
            attach_to_app = UUID(_attach_to_app)

        database_line_config = cls(
            read_copy_of=read_copy_of,
            label=label,
            size=size,
            engine=engine,
            engine_version=engine_version,
            attach_to_app=attach_to_app,
        )

        database_line_config.additional_properties = d
        return database_line_config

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
