from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_settings_transfer_result_waiting_for_premium_item import (
    ChatSettingsTransferResultWaitingForPremiumItem,
)

if TYPE_CHECKING:
    from ..models.chat_settings_change import ChatSettingsChange


T = TypeVar("T", bound="ChatSettingsTransferResult")


@_attrs_define
class ChatSettingsTransferResult:
    """
    Attributes:
        widget_id (None | UUID): Null only for a chat a dry run would create.
        site_id (None | UUID):
        name (str):
        created (bool):
        applied (bool):
        tier (str):
        changes (list[ChatSettingsChange]):
        waiting_for_premium (list[ChatSettingsTransferResultWaitingForPremiumItem]): Changed settings that are stored on
            this chat and shown to visitors only once it is on Premium.
    """

    widget_id: None | UUID
    site_id: None | UUID
    name: str
    created: bool
    applied: bool
    tier: str
    changes: list[ChatSettingsChange]
    waiting_for_premium: list[ChatSettingsTransferResultWaitingForPremiumItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        widget_id: None | str
        if isinstance(self.widget_id, UUID):
            widget_id = str(self.widget_id)
        else:
            widget_id = self.widget_id

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        name = self.name

        created = self.created

        applied = self.applied

        tier = self.tier

        changes = []
        for changes_item_data in self.changes:
            changes_item = changes_item_data.to_dict()
            changes.append(changes_item)

        waiting_for_premium = []
        for waiting_for_premium_item_data in self.waiting_for_premium:
            waiting_for_premium_item = waiting_for_premium_item_data.value
            waiting_for_premium.append(waiting_for_premium_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "widget_id": widget_id,
                "site_id": site_id,
                "name": name,
                "created": created,
                "applied": applied,
                "tier": tier,
                "changes": changes,
                "waiting_for_premium": waiting_for_premium,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_settings_change import ChatSettingsChange  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_widget_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                widget_id_type_0 = UUID(data)

                return widget_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        widget_id = _parse_widget_id(d.pop("widget_id"))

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

        name = d.pop("name")

        created = d.pop("created")

        applied = d.pop("applied")

        tier = d.pop("tier")

        changes = []
        _changes = d.pop("changes")
        for changes_item_data in _changes:
            changes_item = ChatSettingsChange.from_dict(changes_item_data)

            changes.append(changes_item)

        waiting_for_premium = []
        _waiting_for_premium = d.pop("waiting_for_premium")
        for waiting_for_premium_item_data in _waiting_for_premium:
            waiting_for_premium_item = ChatSettingsTransferResultWaitingForPremiumItem(waiting_for_premium_item_data)

            waiting_for_premium.append(waiting_for_premium_item)

        chat_settings_transfer_result = cls(
            widget_id=widget_id,
            site_id=site_id,
            name=name,
            created=created,
            applied=applied,
            tier=tier,
            changes=changes,
            waiting_for_premium=waiting_for_premium,
        )

        chat_settings_transfer_result.additional_properties = d
        return chat_settings_transfer_result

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
