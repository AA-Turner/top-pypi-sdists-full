from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_host_provision_state import FleetHostProvisionState
from ..types import UNSET, Unset

T = TypeVar("T", bound="FleetHostProvision")


@_attrs_define
class FleetHostProvision:
    """One add-server request. ⛔ Carries the credential's public `credential_prefix` and the `vault_path` it was written
    to, and **never a secret** — the enrolment token goes from the minting activity straight to Vault and is
    unrecoverable.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            hostname (str):
            pool (str):
            capacity (int):
            state (FleetHostProvisionState): `awaiting_agent` is the box declared but not yet heard from. `rolled_back`
                asserts that nothing was left behind — the row, the credential, the Vault entry and the licence serial are all
                released — which is what distinguishes it from `failed`.
            ready (bool): Whether the server is ACTUALLY usable — healthy, accepting deploys and in the right pool. `state:
                active` only means it heartbeated once; placement sends real sites to whatever advertises capacity.
            detail (str): The first unmet readiness condition
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            region (str | Unset):
            server_type (str | Unset): The size requested. Blank means no size was chosen and Terraform's default applies —
                it is the absence of an opinion, never a claim that the box is small.
            driver (str | Unset):
            web_server (str | Unset):
            worker_id (None | Unset | UUID): The Worker row this created. Null before `declared` and after a rollback.
            credential_prefix (str | Unset): Public lookup half of the box's enrolment token. Never the secret.
            vault_path (str | Unset): Where the token was written. A path
            failure_reason (str | Unset):
            requested_by (str | Unset):
            automatic (bool | Unset): True when a scale-out trigger raised this rather than a human clicking the button.
    """

    id: UUID
    hostname: str
    pool: str
    capacity: int
    state: FleetHostProvisionState
    ready: bool
    detail: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    region: str | Unset = UNSET
    server_type: str | Unset = UNSET
    driver: str | Unset = UNSET
    web_server: str | Unset = UNSET
    worker_id: None | Unset | UUID = UNSET
    credential_prefix: str | Unset = UNSET
    vault_path: str | Unset = UNSET
    failure_reason: str | Unset = UNSET
    requested_by: str | Unset = UNSET
    automatic: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        hostname = self.hostname

        pool = self.pool

        capacity = self.capacity

        state = self.state.value

        ready = self.ready

        detail = self.detail

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        region = self.region

        server_type = self.server_type

        driver = self.driver

        web_server = self.web_server

        worker_id: None | str | Unset
        if isinstance(self.worker_id, Unset):
            worker_id = UNSET
        elif isinstance(self.worker_id, UUID):
            worker_id = str(self.worker_id)
        else:
            worker_id = self.worker_id

        credential_prefix = self.credential_prefix

        vault_path = self.vault_path

        failure_reason = self.failure_reason

        requested_by = self.requested_by

        automatic = self.automatic

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "hostname": hostname,
                "pool": pool,
                "capacity": capacity,
                "state": state,
                "ready": ready,
                "detail": detail,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if region is not UNSET:
            field_dict["region"] = region
        if server_type is not UNSET:
            field_dict["server_type"] = server_type
        if driver is not UNSET:
            field_dict["driver"] = driver
        if web_server is not UNSET:
            field_dict["web_server"] = web_server
        if worker_id is not UNSET:
            field_dict["worker_id"] = worker_id
        if credential_prefix is not UNSET:
            field_dict["credential_prefix"] = credential_prefix
        if vault_path is not UNSET:
            field_dict["vault_path"] = vault_path
        if failure_reason is not UNSET:
            field_dict["failure_reason"] = failure_reason
        if requested_by is not UNSET:
            field_dict["requested_by"] = requested_by
        if automatic is not UNSET:
            field_dict["automatic"] = automatic

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        hostname = d.pop("hostname")

        pool = d.pop("pool")

        capacity = d.pop("capacity")

        state = FleetHostProvisionState(d.pop("state"))

        ready = d.pop("ready")

        detail = d.pop("detail")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        region = d.pop("region", UNSET)

        server_type = d.pop("server_type", UNSET)

        driver = d.pop("driver", UNSET)

        web_server = d.pop("web_server", UNSET)

        def _parse_worker_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                worker_id_type_1 = UUID(data)

                return worker_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        worker_id = _parse_worker_id(d.pop("worker_id", UNSET))

        credential_prefix = d.pop("credential_prefix", UNSET)

        vault_path = d.pop("vault_path", UNSET)

        failure_reason = d.pop("failure_reason", UNSET)

        requested_by = d.pop("requested_by", UNSET)

        automatic = d.pop("automatic", UNSET)

        fleet_host_provision = cls(
            id=id,
            hostname=hostname,
            pool=pool,
            capacity=capacity,
            state=state,
            ready=ready,
            detail=detail,
            created_at=created_at,
            updated_at=updated_at,
            region=region,
            server_type=server_type,
            driver=driver,
            web_server=web_server,
            worker_id=worker_id,
            credential_prefix=credential_prefix,
            vault_path=vault_path,
            failure_reason=failure_reason,
            requested_by=requested_by,
            automatic=automatic,
        )

        fleet_host_provision.additional_properties = d
        return fleet_host_provision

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
