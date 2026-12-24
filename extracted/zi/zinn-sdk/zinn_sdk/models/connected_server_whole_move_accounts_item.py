from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.connected_server_whole_move_accounts_item_state import ConnectedServerWholeMoveAccountsItemState

T = TypeVar("T", bound="ConnectedServerWholeMoveAccountsItem")


@_attrs_define
class ConnectedServerWholeMoveAccountsItem:
    """
    Attributes:
        id (UUID):
        username (str):
        domain (str):
        state (ConnectedServerWholeMoveAccountsItemState):
        failure_class (str):
        site_id (None | UUID):
        migration_job_id (None | UUID):
    """

    id: UUID
    username: str
    domain: str
    state: ConnectedServerWholeMoveAccountsItemState
    failure_class: str
    site_id: None | UUID
    migration_job_id: None | UUID

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        username = self.username

        domain = self.domain

        state = self.state.value

        failure_class = self.failure_class

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        migration_job_id: None | str
        if isinstance(self.migration_job_id, UUID):
            migration_job_id = str(self.migration_job_id)
        else:
            migration_job_id = self.migration_job_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "username": username,
                "domain": domain,
                "state": state,
                "failure_class": failure_class,
                "site_id": site_id,
                "migration_job_id": migration_job_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        username = d.pop("username")

        domain = d.pop("domain")

        state = ConnectedServerWholeMoveAccountsItemState(d.pop("state"))

        failure_class = d.pop("failure_class")

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        def _parse_migration_job_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                migration_job_id_type_0 = UUID(data)

                return migration_job_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        migration_job_id = _parse_migration_job_id(d.pop("migration_job_id"))

        connected_server_whole_move_accounts_item = cls(
            id=id,
            username=username,
            domain=domain,
            state=state,
            failure_class=failure_class,
            site_id=site_id,
            migration_job_id=migration_job_id,
        )

        return connected_server_whole_move_accounts_item
