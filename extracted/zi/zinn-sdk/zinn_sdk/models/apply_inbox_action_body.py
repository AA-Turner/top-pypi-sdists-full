from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.apply_inbox_action_body_action import ApplyInboxActionBodyAction
from ..models.apply_inbox_action_body_folder import ApplyInboxActionBodyFolder
from ..models.apply_inbox_action_body_kind import ApplyInboxActionBodyKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ApplyInboxActionBody")


@_attrs_define
class ApplyInboxActionBody:
    """
    Attributes:
        action (ApplyInboxActionBodyAction):
        thread_keys (list[str] | Unset):
        folder (ApplyInboxActionBodyFolder | Unset): For `delete`, the folder the conversations are in. Default inbox.
        kind (ApplyInboxActionBodyKind | Unset): For `archive_read`, only this kind of conversation.
        up_to (datetime.datetime | Unset): Leave messages newer than this alone, so a reply that arrived after the list
            was loaded is never put away unseen.
        acted_at (datetime.datetime | Unset): For `undo`, the `acted_at` of the answer to take back.
    """

    action: ApplyInboxActionBodyAction
    thread_keys: list[str] | Unset = UNSET
    folder: ApplyInboxActionBodyFolder | Unset = UNSET
    kind: ApplyInboxActionBodyKind | Unset = UNSET
    up_to: datetime.datetime | Unset = UNSET
    acted_at: datetime.datetime | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        thread_keys: list[str] | Unset = UNSET
        if not isinstance(self.thread_keys, Unset):
            thread_keys = self.thread_keys

        folder: str | Unset = UNSET
        if not isinstance(self.folder, Unset):
            folder = self.folder.value

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        up_to: str | Unset = UNSET
        if not isinstance(self.up_to, Unset):
            up_to = self.up_to.isoformat()

        acted_at: str | Unset = UNSET
        if not isinstance(self.acted_at, Unset):
            acted_at = self.acted_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
            }
        )
        if thread_keys is not UNSET:
            field_dict["thread_keys"] = thread_keys
        if folder is not UNSET:
            field_dict["folder"] = folder
        if kind is not UNSET:
            field_dict["kind"] = kind
        if up_to is not UNSET:
            field_dict["up_to"] = up_to
        if acted_at is not UNSET:
            field_dict["acted_at"] = acted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = ApplyInboxActionBodyAction(d.pop("action"))

        thread_keys = cast(list[str], d.pop("thread_keys", UNSET))

        _folder = d.pop("folder", UNSET)
        folder: ApplyInboxActionBodyFolder | Unset
        if isinstance(_folder, Unset):
            folder = UNSET
        else:
            folder = ApplyInboxActionBodyFolder(_folder)

        _kind = d.pop("kind", UNSET)
        kind: ApplyInboxActionBodyKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = ApplyInboxActionBodyKind(_kind)

        _up_to = d.pop("up_to", UNSET)
        up_to: datetime.datetime | Unset
        if isinstance(_up_to, Unset):
            up_to = UNSET
        else:
            up_to = datetime.datetime.fromisoformat(_up_to)

        _acted_at = d.pop("acted_at", UNSET)
        acted_at: datetime.datetime | Unset
        if isinstance(_acted_at, Unset):
            acted_at = UNSET
        else:
            acted_at = datetime.datetime.fromisoformat(_acted_at)

        apply_inbox_action_body = cls(
            action=action,
            thread_keys=thread_keys,
            folder=folder,
            kind=kind,
            up_to=up_to,
            acted_at=acted_at,
        )

        return apply_inbox_action_body
