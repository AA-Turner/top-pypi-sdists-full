from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_engine import ManagedDatabaseEngine
from ..models.managed_database_server_ca import ManagedDatabaseServerCa
from ..models.managed_database_status import ManagedDatabaseStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.managed_database_billing_type_0 import ManagedDatabaseBillingType0


T = TypeVar("T", bound="ManagedDatabase")


@_attrs_define
class ManagedDatabase:
    """One standalone managed database. ⛔ Carries no password — the credential is fetched from `POST
    /v1/databases/{databaseId}/credentials` and is never a field here.

        Attributes:
            id (UUID):
            label (str): The customer's own name for it. Never sent to the infrastructure.
            engine (ManagedDatabaseEngine): Which engine this database runs (`docs/497`). Modelled as a field from the
                start, which is why MySQL was additive rather than a migration of every row.
            engine_version (str): The engine's **major** — `"18"`, `"8.4"`. The patch level is ours to keep current and is
                deliberately not customer-selectable: choosing your own patch level means choosing to run an unpatched database.
            size (str): A code from `GET /v1/databases/catalogue`.
            status (ManagedDatabaseStatus):
            port (int):
            database_name (str):
            username (str):
            high_availability (bool): Whether a standby replica is held with automatic failover. **The property customers
                actually choose on** — stated rather than inferred from the size, because an inference goes wrong the first time
                the ladder changes.
            tls_required (bool): Always true. TLS is a precondition of selling a publicly reachable database, not a feature
                that can be turned off.
            created_at (datetime.datetime):
            engine_label (str | Unset): The engine and version as a customer sees them — "PostgreSQL 18", "MySQL 8.4".
                Assembled by the API so three frontends cannot disagree about a product name.
            status_detail (str | Unset): Why a `failed` instance failed. Empty otherwise.
            host (str | Unset): Empty until the instance is `available`.
            vcpu (int | None | Unset):
            ram_gb (int | None | Unset):
            storage_gb (int | None | Unset):
            server_ca (ManagedDatabaseServerCa | Unset): Who signed the certificate the server presents. `platform`: the
                Zinn Digital® managed-database root CA from `GET /v1/databases/{databaseId}/ca-certificate`, naming `host`, so
                `sslmode=verify-full` (PostgreSQL) verifies the server. `operator`: encrypted with the engine operator's self-
                signed certificate, which cannot be verified yet; the server is being moved to the platform CA (docs/1355).
            last_backup_at (datetime.datetime | None | Unset): When a backup last **completed**. `null` means none has ever
                run.
            order_line_id (None | Unset | UUID): The paid basket line this database fulfils, or `null` for one that predates
                the purchase path or that staff tooling created. The subscription that bills it carries the same id.
            billing (ManagedDatabaseBillingType0 | None | Unset): The subscription paying for this database — what it costs,
                and when it next renews.

                ⛔ `null` means **no subscription pays for it**, which is a real state (a row created before databases were
                buyable, or by staff tooling) and is shown as such rather than rendered as a price of zero.
            restore_verified_at (datetime.datetime | None | Unset): When a backup of this database was last proved
                restorable **by restoring it and reading a row back over a client connection**. ⛔ Deliberately separate from
                `last_backup_at`: a backup job's success line proves bytes were written, not that they can be read back. `null`
                means we have never proved it, and is shown as such rather than hidden — a green "backed up nightly" that hides
                an untested chain is selling reassurance.
    """

    id: UUID
    label: str
    engine: ManagedDatabaseEngine
    engine_version: str
    size: str
    status: ManagedDatabaseStatus
    port: int
    database_name: str
    username: str
    high_availability: bool
    tls_required: bool
    created_at: datetime.datetime
    engine_label: str | Unset = UNSET
    status_detail: str | Unset = UNSET
    host: str | Unset = UNSET
    vcpu: int | None | Unset = UNSET
    ram_gb: int | None | Unset = UNSET
    storage_gb: int | None | Unset = UNSET
    server_ca: ManagedDatabaseServerCa | Unset = UNSET
    last_backup_at: datetime.datetime | None | Unset = UNSET
    order_line_id: None | Unset | UUID = UNSET
    billing: ManagedDatabaseBillingType0 | None | Unset = UNSET
    restore_verified_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.managed_database_billing_type_0 import ManagedDatabaseBillingType0  # noqa: PLC0415

        id = str(self.id)

        label = self.label

        engine = self.engine.value

        engine_version = self.engine_version

        size = self.size

        status = self.status.value

        port = self.port

        database_name = self.database_name

        username = self.username

        high_availability = self.high_availability

        tls_required = self.tls_required

        created_at = self.created_at.isoformat()

        engine_label = self.engine_label

        status_detail = self.status_detail

        host = self.host

        vcpu: int | None | Unset
        if isinstance(self.vcpu, Unset):
            vcpu = UNSET
        else:
            vcpu = self.vcpu

        ram_gb: int | None | Unset
        if isinstance(self.ram_gb, Unset):
            ram_gb = UNSET
        else:
            ram_gb = self.ram_gb

        storage_gb: int | None | Unset
        if isinstance(self.storage_gb, Unset):
            storage_gb = UNSET
        else:
            storage_gb = self.storage_gb

        server_ca: str | Unset = UNSET
        if not isinstance(self.server_ca, Unset):
            server_ca = self.server_ca.value

        last_backup_at: None | str | Unset
        if isinstance(self.last_backup_at, Unset):
            last_backup_at = UNSET
        elif isinstance(self.last_backup_at, datetime.datetime):
            last_backup_at = self.last_backup_at.isoformat()
        else:
            last_backup_at = self.last_backup_at

        order_line_id: None | str | Unset
        if isinstance(self.order_line_id, Unset):
            order_line_id = UNSET
        elif isinstance(self.order_line_id, UUID):
            order_line_id = str(self.order_line_id)
        else:
            order_line_id = self.order_line_id

        billing: dict[str, Any] | None | Unset
        if isinstance(self.billing, Unset):
            billing = UNSET
        elif isinstance(self.billing, ManagedDatabaseBillingType0):
            billing = self.billing.to_dict()
        else:
            billing = self.billing

        restore_verified_at: None | str | Unset
        if isinstance(self.restore_verified_at, Unset):
            restore_verified_at = UNSET
        elif isinstance(self.restore_verified_at, datetime.datetime):
            restore_verified_at = self.restore_verified_at.isoformat()
        else:
            restore_verified_at = self.restore_verified_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "engine": engine,
                "engine_version": engine_version,
                "size": size,
                "status": status,
                "port": port,
                "database_name": database_name,
                "username": username,
                "high_availability": high_availability,
                "tls_required": tls_required,
                "created_at": created_at,
            }
        )
        if engine_label is not UNSET:
            field_dict["engine_label"] = engine_label
        if status_detail is not UNSET:
            field_dict["status_detail"] = status_detail
        if host is not UNSET:
            field_dict["host"] = host
        if vcpu is not UNSET:
            field_dict["vcpu"] = vcpu
        if ram_gb is not UNSET:
            field_dict["ram_gb"] = ram_gb
        if storage_gb is not UNSET:
            field_dict["storage_gb"] = storage_gb
        if server_ca is not UNSET:
            field_dict["server_ca"] = server_ca
        if last_backup_at is not UNSET:
            field_dict["last_backup_at"] = last_backup_at
        if order_line_id is not UNSET:
            field_dict["order_line_id"] = order_line_id
        if billing is not UNSET:
            field_dict["billing"] = billing
        if restore_verified_at is not UNSET:
            field_dict["restore_verified_at"] = restore_verified_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.managed_database_billing_type_0 import ManagedDatabaseBillingType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        engine = ManagedDatabaseEngine(d.pop("engine"))

        engine_version = d.pop("engine_version")

        size = d.pop("size")

        status = ManagedDatabaseStatus(d.pop("status"))

        port = d.pop("port")

        database_name = d.pop("database_name")

        username = d.pop("username")

        high_availability = d.pop("high_availability")

        tls_required = d.pop("tls_required")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        engine_label = d.pop("engine_label", UNSET)

        status_detail = d.pop("status_detail", UNSET)

        host = d.pop("host", UNSET)

        def _parse_vcpu(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        vcpu = _parse_vcpu(d.pop("vcpu", UNSET))

        def _parse_ram_gb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        ram_gb = _parse_ram_gb(d.pop("ram_gb", UNSET))

        def _parse_storage_gb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        storage_gb = _parse_storage_gb(d.pop("storage_gb", UNSET))

        _server_ca = d.pop("server_ca", UNSET)
        server_ca: ManagedDatabaseServerCa | Unset
        if isinstance(_server_ca, Unset):
            server_ca = UNSET
        else:
            server_ca = ManagedDatabaseServerCa(_server_ca)

        def _parse_last_backup_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_backup_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_backup_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_backup_at = _parse_last_backup_at(d.pop("last_backup_at", UNSET))

        def _parse_order_line_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_line_id_type_0 = UUID(data)

                return order_line_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        order_line_id = _parse_order_line_id(d.pop("order_line_id", UNSET))

        def _parse_billing(data: object) -> ManagedDatabaseBillingType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_managed_database_billing_type_0 = ManagedDatabaseBillingType0.from_dict(data)

                return componentsschemas_managed_database_billing_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ManagedDatabaseBillingType0 | None | Unset, data)

        billing = _parse_billing(d.pop("billing", UNSET))

        def _parse_restore_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return restore_verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        restore_verified_at = _parse_restore_verified_at(d.pop("restore_verified_at", UNSET))

        managed_database = cls(
            id=id,
            label=label,
            engine=engine,
            engine_version=engine_version,
            size=size,
            status=status,
            port=port,
            database_name=database_name,
            username=username,
            high_availability=high_availability,
            tls_required=tls_required,
            created_at=created_at,
            engine_label=engine_label,
            status_detail=status_detail,
            host=host,
            vcpu=vcpu,
            ram_gb=ram_gb,
            storage_gb=storage_gb,
            server_ca=server_ca,
            last_backup_at=last_backup_at,
            order_line_id=order_line_id,
            billing=billing,
            restore_verified_at=restore_verified_at,
        )

        managed_database.additional_properties = d
        return managed_database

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
