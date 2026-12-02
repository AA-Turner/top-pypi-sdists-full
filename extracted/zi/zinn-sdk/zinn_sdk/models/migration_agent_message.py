from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_agent_message_confirm_item import MigrationAgentMessageConfirmItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_agent_message_credentials import MigrationAgentMessageCredentials


T = TypeVar("T", bound="MigrationAgentMessage")


@_attrs_define
class MigrationAgentMessage:
    """
    Attributes:
        message (str): What you want, in your own words. Example: Move my site from oldhost.example.com onto my
            WordPress plan..
        conversation_id (None | Unset | UUID): Continue an existing thread. Omit to start a new one.
        site_id (None | Unset | UUID): The site this thread is about, when you already know it.
        confirm (list[MigrationAgentMessageConfirmItem] | Unset): The actions you approve **for this message**, by name.
            The assistant cannot act on anything that is not in this list, however it words its own request — the platform
            compares its claim against what you sent.

            It is a list of names rather than a single yes/no on purpose: agreeing to start a migration is not agreeing to
            roll one back, and one flag would make those the same word. Example: ['migration_start'].
        credentials (MigrationAgentMessageCredentials | Unset): The login for your old host, in the same shape `POST
            /v1/sites/{siteId}/migrations` takes. Used for this request only: it is never stored on the conversation, never
            returned by any endpoint, and never shown to the model — the assistant is told whether a login was supplied and
            nothing more.
    """

    message: str
    conversation_id: None | Unset | UUID = UNSET
    site_id: None | Unset | UUID = UNSET
    confirm: list[MigrationAgentMessageConfirmItem] | Unset = UNSET
    credentials: MigrationAgentMessageCredentials | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        conversation_id: None | str | Unset
        if isinstance(self.conversation_id, Unset):
            conversation_id = UNSET
        elif isinstance(self.conversation_id, UUID):
            conversation_id = str(self.conversation_id)
        else:
            conversation_id = self.conversation_id

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        confirm: list[str] | Unset = UNSET
        if not isinstance(self.confirm, Unset):
            confirm = []
            for confirm_item_data in self.confirm:
                confirm_item = confirm_item_data.value
                confirm.append(confirm_item)

        credentials: dict[str, Any] | Unset = UNSET
        if not isinstance(self.credentials, Unset):
            credentials = self.credentials.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "message": message,
            }
        )
        if conversation_id is not UNSET:
            field_dict["conversation_id"] = conversation_id
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if confirm is not UNSET:
            field_dict["confirm"] = confirm
        if credentials is not UNSET:
            field_dict["credentials"] = credentials

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_agent_message_credentials import MigrationAgentMessageCredentials  # noqa: PLC0415

        d = dict(src_dict)
        message = d.pop("message")

        def _parse_conversation_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                conversation_id_type_0 = UUID(data)

                return conversation_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        conversation_id = _parse_conversation_id(d.pop("conversation_id", UNSET))

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        _confirm = d.pop("confirm", UNSET)
        confirm: list[MigrationAgentMessageConfirmItem] | Unset = UNSET
        if _confirm is not UNSET:
            confirm = []
            for confirm_item_data in _confirm:
                confirm_item = MigrationAgentMessageConfirmItem(confirm_item_data)

                confirm.append(confirm_item)

        _credentials = d.pop("credentials", UNSET)
        credentials: MigrationAgentMessageCredentials | Unset
        if isinstance(_credentials, Unset):
            credentials = UNSET
        else:
            credentials = MigrationAgentMessageCredentials.from_dict(_credentials)

        migration_agent_message = cls(
            message=message,
            conversation_id=conversation_id,
            site_id=site_id,
            confirm=confirm,
            credentials=credentials,
        )

        migration_agent_message.additional_properties = d
        return migration_agent_message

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
