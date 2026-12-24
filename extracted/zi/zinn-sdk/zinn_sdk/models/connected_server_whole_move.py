from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.connected_server_whole_move_panel import ConnectedServerWholeMovePanel
from ..models.connected_server_whole_move_state import ConnectedServerWholeMoveState

if TYPE_CHECKING:
    from ..models.connected_server_whole_move_accounts_item import ConnectedServerWholeMoveAccountsItem
    from ..models.connected_server_whole_move_counts import ConnectedServerWholeMoveCounts


T = TypeVar("T", bound="ConnectedServerWholeMove")


@_attrs_define
class ConnectedServerWholeMove:
    """A whole-server move off a cPanel or Plesk box onto one of the organisation's own servers (P092).

    Attributes:
        id (UUID):
        state (ConnectedServerWholeMoveState):
        panel (ConnectedServerWholeMovePanel):
        target_server_id (UUID):
        include_mail (bool):
        reason (str):
        counts (ConnectedServerWholeMoveCounts):
        created_at (datetime.datetime):
        completed_at (datetime.datetime | None):
        accounts (list[ConnectedServerWholeMoveAccountsItem]):
    """

    id: UUID
    state: ConnectedServerWholeMoveState
    panel: ConnectedServerWholeMovePanel
    target_server_id: UUID
    include_mail: bool
    reason: str
    counts: ConnectedServerWholeMoveCounts
    created_at: datetime.datetime
    completed_at: datetime.datetime | None
    accounts: list[ConnectedServerWholeMoveAccountsItem]

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        panel = self.panel.value

        target_server_id = str(self.target_server_id)

        include_mail = self.include_mail

        reason = self.reason

        counts = self.counts.to_dict()

        created_at = self.created_at.isoformat()

        completed_at: None | str
        if isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "state": state,
                "panel": panel,
                "target_server_id": target_server_id,
                "include_mail": include_mail,
                "reason": reason,
                "counts": counts,
                "created_at": created_at,
                "completed_at": completed_at,
                "accounts": accounts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server_whole_move_accounts_item import ConnectedServerWholeMoveAccountsItem  # noqa: PLC0415
        from ..models.connected_server_whole_move_counts import ConnectedServerWholeMoveCounts  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = ConnectedServerWholeMoveState(d.pop("state"))

        panel = ConnectedServerWholeMovePanel(d.pop("panel"))

        target_server_id = UUID(d.pop("target_server_id"))

        include_mail = d.pop("include_mail")

        reason = d.pop("reason")

        counts = ConnectedServerWholeMoveCounts.from_dict(d.pop("counts"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_completed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        completed_at = _parse_completed_at(d.pop("completed_at"))

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = ConnectedServerWholeMoveAccountsItem.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        connected_server_whole_move = cls(
            id=id,
            state=state,
            panel=panel,
            target_server_id=target_server_id,
            include_mail=include_mail,
            reason=reason,
            counts=counts,
            created_at=created_at,
            completed_at=completed_at,
            accounts=accounts,
        )

        return connected_server_whole_move
