from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_support_ticket_input_kind import PluginSupportTicketInputKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_support_credential_input import PluginSupportCredentialInput
    from ..models.plugin_support_diagnostics import PluginSupportDiagnostics
    from ..models.plugin_support_ticket_input_licence import PluginSupportTicketInputLicence


T = TypeVar("T", bound="PluginSupportTicketInput")


@_attrs_define
class PluginSupportTicketInput:
    """
    Attributes:
        product (str):  Example: tranzly.
        subject (str):
        message (str):
        email (str | Unset): Required when no connection token is sent.
        name (str | Unset):
        kind (PluginSupportTicketInputKind | Unset):  Default: PluginSupportTicketInputKind.HELP.
        locale (str | Unset):
        consent_diagnostics (bool | Unset):  Default: False.
        diagnostics (PluginSupportDiagnostics | Unset): Site facts the plugin collected. Stored only when
            `consent_diagnostics` is true.
        credentials (list[PluginSupportCredentialInput] | Unset):
        licence (PluginSupportTicketInputLicence | Unset): A CLAIM, verified with Freemius before it changes priority.
        deflection_id (None | Unset | UUID): The AI answer the visitor read first (`deflectPublicSupportQuestion`), so
            the support stats count this ticket as answered-then-ticketed. An unknown or stale id is ignored.
        website (str | Unset): Honeypot. Must be empty.
    """

    product: str
    subject: str
    message: str
    email: str | Unset = UNSET
    name: str | Unset = UNSET
    kind: PluginSupportTicketInputKind | Unset = PluginSupportTicketInputKind.HELP
    locale: str | Unset = UNSET
    consent_diagnostics: bool | Unset = False
    diagnostics: PluginSupportDiagnostics | Unset = UNSET
    credentials: list[PluginSupportCredentialInput] | Unset = UNSET
    licence: PluginSupportTicketInputLicence | Unset = UNSET
    deflection_id: None | Unset | UUID = UNSET
    website: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product

        subject = self.subject

        message = self.message

        email = self.email

        name = self.name

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        locale = self.locale

        consent_diagnostics = self.consent_diagnostics

        diagnostics: dict[str, Any] | Unset = UNSET
        if not isinstance(self.diagnostics, Unset):
            diagnostics = self.diagnostics.to_dict()

        credentials: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.credentials, Unset):
            credentials = []
            for credentials_item_data in self.credentials:
                credentials_item = credentials_item_data.to_dict()
                credentials.append(credentials_item)

        licence: dict[str, Any] | Unset = UNSET
        if not isinstance(self.licence, Unset):
            licence = self.licence.to_dict()

        deflection_id: None | str | Unset
        if isinstance(self.deflection_id, Unset):
            deflection_id = UNSET
        elif isinstance(self.deflection_id, UUID):
            deflection_id = str(self.deflection_id)
        else:
            deflection_id = self.deflection_id

        website = self.website

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
                "subject": subject,
                "message": message,
            }
        )
        if email is not UNSET:
            field_dict["email"] = email
        if name is not UNSET:
            field_dict["name"] = name
        if kind is not UNSET:
            field_dict["kind"] = kind
        if locale is not UNSET:
            field_dict["locale"] = locale
        if consent_diagnostics is not UNSET:
            field_dict["consent_diagnostics"] = consent_diagnostics
        if diagnostics is not UNSET:
            field_dict["diagnostics"] = diagnostics
        if credentials is not UNSET:
            field_dict["credentials"] = credentials
        if licence is not UNSET:
            field_dict["licence"] = licence
        if deflection_id is not UNSET:
            field_dict["deflection_id"] = deflection_id
        if website is not UNSET:
            field_dict["website"] = website

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_support_credential_input import PluginSupportCredentialInput  # noqa: PLC0415
        from ..models.plugin_support_diagnostics import PluginSupportDiagnostics  # noqa: PLC0415
        from ..models.plugin_support_ticket_input_licence import PluginSupportTicketInputLicence  # noqa: PLC0415

        d = dict(src_dict)
        product = d.pop("product")

        subject = d.pop("subject")

        message = d.pop("message")

        email = d.pop("email", UNSET)

        name = d.pop("name", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: PluginSupportTicketInputKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = PluginSupportTicketInputKind(_kind)

        locale = d.pop("locale", UNSET)

        consent_diagnostics = d.pop("consent_diagnostics", UNSET)

        _diagnostics = d.pop("diagnostics", UNSET)
        diagnostics: PluginSupportDiagnostics | Unset
        if isinstance(_diagnostics, Unset):
            diagnostics = UNSET
        else:
            diagnostics = PluginSupportDiagnostics.from_dict(_diagnostics)

        _credentials = d.pop("credentials", UNSET)
        credentials: list[PluginSupportCredentialInput] | Unset = UNSET
        if _credentials is not UNSET:
            credentials = []
            for credentials_item_data in _credentials:
                credentials_item = PluginSupportCredentialInput.from_dict(credentials_item_data)

                credentials.append(credentials_item)

        _licence = d.pop("licence", UNSET)
        licence: PluginSupportTicketInputLicence | Unset
        if isinstance(_licence, Unset):
            licence = UNSET
        else:
            licence = PluginSupportTicketInputLicence.from_dict(_licence)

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

        website = d.pop("website", UNSET)

        plugin_support_ticket_input = cls(
            product=product,
            subject=subject,
            message=message,
            email=email,
            name=name,
            kind=kind,
            locale=locale,
            consent_diagnostics=consent_diagnostics,
            diagnostics=diagnostics,
            credentials=credentials,
            licence=licence,
            deflection_id=deflection_id,
            website=website,
        )

        plugin_support_ticket_input.additional_properties = d
        return plugin_support_ticket_input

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
