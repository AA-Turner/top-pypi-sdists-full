from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_notice_delivery import GitHubNoticeDelivery
from ..models.git_hub_sync_direction import GitHubSyncDirection
from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectLinkUpdate")


@_attrs_define
class GitHubProjectLinkUpdate:
    """
    Attributes:
        direction (GitHubSyncDirection | Unset): `both` is the default (owner ruling, 2026-09-03: a new connection is
            read-write immediately). `pull` is the honest remedy when a push keeps being refused.
        notice_delivery (GitHubNoticeDelivery | Unset): Where a connection's overdue / gone-quiet / over-WIP notices are
            allowed to go. Both values raise the same notices and both render them on the board — the difference is
            delivery, never detection. `in_app` is the default: connecting a project must not mail anybody, because a busy
            project linked on a Monday can be a fortnight behind on twenty items, and twenty e-mails on the strength of *"I
            linked a board"* is how a customer turns notifications off altogether.
        board_id (None | Unset | UUID):
    """

    direction: GitHubSyncDirection | Unset = UNSET
    notice_delivery: GitHubNoticeDelivery | Unset = UNSET
    board_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        direction: str | Unset = UNSET
        if not isinstance(self.direction, Unset):
            direction = self.direction.value

        notice_delivery: str | Unset = UNSET
        if not isinstance(self.notice_delivery, Unset):
            notice_delivery = self.notice_delivery.value

        board_id: None | str | Unset
        if isinstance(self.board_id, Unset):
            board_id = UNSET
        elif isinstance(self.board_id, UUID):
            board_id = str(self.board_id)
        else:
            board_id = self.board_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if direction is not UNSET:
            field_dict["direction"] = direction
        if notice_delivery is not UNSET:
            field_dict["notice_delivery"] = notice_delivery
        if board_id is not UNSET:
            field_dict["board_id"] = board_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _direction = d.pop("direction", UNSET)
        direction: GitHubSyncDirection | Unset
        if isinstance(_direction, Unset):
            direction = UNSET
        else:
            direction = GitHubSyncDirection(_direction)

        _notice_delivery = d.pop("notice_delivery", UNSET)
        notice_delivery: GitHubNoticeDelivery | Unset
        if isinstance(_notice_delivery, Unset):
            notice_delivery = UNSET
        else:
            notice_delivery = GitHubNoticeDelivery(_notice_delivery)

        def _parse_board_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_id_type_0 = UUID(data)

                return board_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        board_id = _parse_board_id(d.pop("board_id", UNSET))

        git_hub_project_link_update = cls(
            direction=direction,
            notice_delivery=notice_delivery,
            board_id=board_id,
        )

        git_hub_project_link_update.additional_properties = d
        return git_hub_project_link_update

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
