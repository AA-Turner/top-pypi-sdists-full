from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_settings_document_format import ChatSettingsDocumentFormat

if TYPE_CHECKING:
    from ..models.chat_settings_document_settings import ChatSettingsDocumentSettings


T = TypeVar("T", bound="ChatSettingsDocument")


@_attrs_define
class ChatSettingsDocument:
    """
    Attributes:
        format_ (ChatSettingsDocumentFormat):
        version (int):
        settings (ChatSettingsDocumentSettings):
    """

    format_: ChatSettingsDocumentFormat
    version: int
    settings: ChatSettingsDocumentSettings
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        format_ = self.format_.value

        version = self.version

        settings = self.settings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "format": format_,
                "version": version,
                "settings": settings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_settings_document_settings import ChatSettingsDocumentSettings  # noqa: PLC0415

        d = dict(src_dict)
        format_ = ChatSettingsDocumentFormat(d.pop("format"))

        version = d.pop("version")

        settings = ChatSettingsDocumentSettings.from_dict(d.pop("settings"))

        chat_settings_document = cls(
            format_=format_,
            version=version,
            settings=settings,
        )

        chat_settings_document.additional_properties = d
        return chat_settings_document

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
