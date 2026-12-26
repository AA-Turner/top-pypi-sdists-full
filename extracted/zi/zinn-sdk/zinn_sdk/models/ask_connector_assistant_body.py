from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ask_connector_assistant_body_site import AskConnectorAssistantBodySite


T = TypeVar("T", bound="AskConnectorAssistantBody")


@_attrs_define
class AskConnectorAssistantBody:
    """
    Attributes:
        question (str):
        conversation_id (None | Unset | UUID): The panel's earlier thread, to continue it. Unknown ids start a new one.
        locale (str | Unset): The admin's WordPress locale (`en_US`, `ar`); the reply follows the question's language.
        site (AskConnectorAssistantBodySite | Unset): The site's own WordPress facts, sent by the plugin and treated as
            untrusted data (capped): `wp_version`, `php_version`, `theme` {name, version} and `active_plugins` [{file, name,
            version, update}].
    """

    question: str
    conversation_id: None | Unset | UUID = UNSET
    locale: str | Unset = UNSET
    site: AskConnectorAssistantBodySite | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        question = self.question

        conversation_id: None | str | Unset
        if isinstance(self.conversation_id, Unset):
            conversation_id = UNSET
        elif isinstance(self.conversation_id, UUID):
            conversation_id = str(self.conversation_id)
        else:
            conversation_id = self.conversation_id

        locale = self.locale

        site: dict[str, Any] | Unset = UNSET
        if not isinstance(self.site, Unset):
            site = self.site.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "question": question,
            }
        )
        if conversation_id is not UNSET:
            field_dict["conversation_id"] = conversation_id
        if locale is not UNSET:
            field_dict["locale"] = locale
        if site is not UNSET:
            field_dict["site"] = site

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ask_connector_assistant_body_site import AskConnectorAssistantBodySite  # noqa: PLC0415

        d = dict(src_dict)
        question = d.pop("question")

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

        locale = d.pop("locale", UNSET)

        _site = d.pop("site", UNSET)
        site: AskConnectorAssistantBodySite | Unset
        if isinstance(_site, Unset):
            site = UNSET
        else:
            site = AskConnectorAssistantBodySite.from_dict(_site)

        ask_connector_assistant_body = cls(
            question=question,
            conversation_id=conversation_id,
            locale=locale,
            site=site,
        )

        ask_connector_assistant_body.additional_properties = d
        return ask_connector_assistant_body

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
