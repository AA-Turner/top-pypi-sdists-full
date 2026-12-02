from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_support_ticket_input_kind import StoreSupportTicketInputKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_support_diagnostics import PluginSupportDiagnostics


T = TypeVar("T", bound="StoreSupportTicketInput")


@_attrs_define
class StoreSupportTicketInput:
    """
    Attributes:
        subject (str):
        message (str):
        kind (StoreSupportTicketInputKind | Unset):  Default: StoreSupportTicketInputKind.HELP.
        email (str | Unset): A reply address; default the member who approved the store.
        name (str | Unset):
        locale (str | Unset):
        consent_diagnostics (bool | Unset):  Default: False.
        diagnostics (PluginSupportDiagnostics | Unset): Site facts the plugin collected. Stored only when
            `consent_diagnostics` is true.
        deflection_id (None | Unset | UUID): The AI answer read first (`deflectPublicSupportQuestion`); stale ids are
            ignored.
    """

    subject: str
    message: str
    kind: StoreSupportTicketInputKind | Unset = StoreSupportTicketInputKind.HELP
    email: str | Unset = UNSET
    name: str | Unset = UNSET
    locale: str | Unset = UNSET
    consent_diagnostics: bool | Unset = False
    diagnostics: PluginSupportDiagnostics | Unset = UNSET
    deflection_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject = self.subject

        message = self.message

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        email = self.email

        name = self.name

        locale = self.locale

        consent_diagnostics = self.consent_diagnostics

        diagnostics: dict[str, Any] | Unset = UNSET
        if not isinstance(self.diagnostics, Unset):
            diagnostics = self.diagnostics.to_dict()

        deflection_id: None | str | Unset
        if isinstance(self.deflection_id, Unset):
            deflection_id = UNSET
        elif isinstance(self.deflection_id, UUID):
            deflection_id = str(self.deflection_id)
        else:
            deflection_id = self.deflection_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject": subject,
                "message": message,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if email is not UNSET:
            field_dict["email"] = email
        if name is not UNSET:
            field_dict["name"] = name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if consent_diagnostics is not UNSET:
            field_dict["consent_diagnostics"] = consent_diagnostics
        if diagnostics is not UNSET:
            field_dict["diagnostics"] = diagnostics
        if deflection_id is not UNSET:
            field_dict["deflection_id"] = deflection_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_support_diagnostics import PluginSupportDiagnostics  # noqa: PLC0415

        d = dict(src_dict)
        subject = d.pop("subject")

        message = d.pop("message")

        _kind = d.pop("kind", UNSET)
        kind: StoreSupportTicketInputKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = StoreSupportTicketInputKind(_kind)

        email = d.pop("email", UNSET)

        name = d.pop("name", UNSET)

        locale = d.pop("locale", UNSET)

        consent_diagnostics = d.pop("consent_diagnostics", UNSET)

        _diagnostics = d.pop("diagnostics", UNSET)
        diagnostics: PluginSupportDiagnostics | Unset
        if isinstance(_diagnostics, Unset):
            diagnostics = UNSET
        else:
            diagnostics = PluginSupportDiagnostics.from_dict(_diagnostics)

        def _parse_deflection_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deflection_id_type_0 = UUID(data)

                return deflection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        deflection_id = _parse_deflection_id(d.pop("deflection_id", UNSET))

        store_support_ticket_input = cls(
            subject=subject,
            message=message,
            kind=kind,
            email=email,
            name=name,
            locale=locale,
            consent_diagnostics=consent_diagnostics,
            diagnostics=diagnostics,
            deflection_id=deflection_id,
        )

        store_support_ticket_input.additional_properties = d
        return store_support_ticket_input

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
