from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ticket_plugin_kind import AdminTicketPluginKind

if TYPE_CHECKING:
    from ..models.admin_ticket_plugin_connection_type_0 import AdminTicketPluginConnectionType0
    from ..models.admin_ticket_plugin_contact import AdminTicketPluginContact
    from ..models.admin_ticket_plugin_credentials_item import AdminTicketPluginCredentialsItem
    from ..models.admin_ticket_plugin_licence import AdminTicketPluginLicence
    from ..models.plugin_support_diagnostics import PluginSupportDiagnostics


T = TypeVar("T", bound="AdminTicketPlugin")


@_attrs_define
class AdminTicketPlugin:
    """The plugin-support half of a ticket (ADR 0035). ⛔ Credentials are MASKED rows; the secret is only ever returned by
    `revealPluginSupportCredential`.

        Attributes:
            reference (str):
            product (str):
            kind (AdminTicketPluginKind):
            contact (AdminTicketPluginContact):
            connection (AdminTicketPluginConnectionType0 | None):
            diagnostics_consented (bool):
            diagnostics (None | PluginSupportDiagnostics):
            licence (AdminTicketPluginLicence):
            credentials (list[AdminTicketPluginCredentialsItem]):
    """

    reference: str
    product: str
    kind: AdminTicketPluginKind
    contact: AdminTicketPluginContact
    connection: AdminTicketPluginConnectionType0 | None
    diagnostics_consented: bool
    diagnostics: None | PluginSupportDiagnostics
    licence: AdminTicketPluginLicence
    credentials: list[AdminTicketPluginCredentialsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_ticket_plugin_connection_type_0 import AdminTicketPluginConnectionType0  # noqa: PLC0415
        from ..models.plugin_support_diagnostics import PluginSupportDiagnostics  # noqa: PLC0415

        reference = self.reference

        product = self.product

        kind = self.kind.value

        contact = self.contact.to_dict()

        connection: dict[str, Any] | None
        if isinstance(self.connection, AdminTicketPluginConnectionType0):
            connection = self.connection.to_dict()
        else:
            connection = self.connection

        diagnostics_consented = self.diagnostics_consented

        diagnostics: dict[str, Any] | None
        if isinstance(self.diagnostics, PluginSupportDiagnostics):
            diagnostics = self.diagnostics.to_dict()
        else:
            diagnostics = self.diagnostics

        licence = self.licence.to_dict()

        credentials = []
        for credentials_item_data in self.credentials:
            credentials_item = credentials_item_data.to_dict()
            credentials.append(credentials_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reference": reference,
                "product": product,
                "kind": kind,
                "contact": contact,
                "connection": connection,
                "diagnostics_consented": diagnostics_consented,
                "diagnostics": diagnostics,
                "licence": licence,
                "credentials": credentials,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ticket_plugin_connection_type_0 import AdminTicketPluginConnectionType0  # noqa: PLC0415
        from ..models.admin_ticket_plugin_contact import AdminTicketPluginContact  # noqa: PLC0415
        from ..models.admin_ticket_plugin_credentials_item import AdminTicketPluginCredentialsItem  # noqa: PLC0415
        from ..models.admin_ticket_plugin_licence import AdminTicketPluginLicence  # noqa: PLC0415
        from ..models.plugin_support_diagnostics import PluginSupportDiagnostics  # noqa: PLC0415

        d = dict(src_dict)
        reference = d.pop("reference")

        product = d.pop("product")

        kind = AdminTicketPluginKind(d.pop("kind"))

        contact = AdminTicketPluginContact.from_dict(d.pop("contact"))

        def _parse_connection(data: object) -> AdminTicketPluginConnectionType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                connection_type_0 = AdminTicketPluginConnectionType0.from_dict(data)

                return connection_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminTicketPluginConnectionType0 | None, data)

        connection = _parse_connection(d.pop("connection"))

        diagnostics_consented = d.pop("diagnostics_consented")

        def _parse_diagnostics(data: object) -> None | PluginSupportDiagnostics:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                diagnostics_type_0 = PluginSupportDiagnostics.from_dict(data)

                return diagnostics_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PluginSupportDiagnostics, data)

        diagnostics = _parse_diagnostics(d.pop("diagnostics"))

        licence = AdminTicketPluginLicence.from_dict(d.pop("licence"))

        credentials = []
        _credentials = d.pop("credentials")
        for credentials_item_data in _credentials:
            credentials_item = AdminTicketPluginCredentialsItem.from_dict(credentials_item_data)

            credentials.append(credentials_item)

        admin_ticket_plugin = cls(
            reference=reference,
            product=product,
            kind=kind,
            contact=contact,
            connection=connection,
            diagnostics_consented=diagnostics_consented,
            diagnostics=diagnostics,
            licence=licence,
            credentials=credentials,
        )

        admin_ticket_plugin.additional_properties = d
        return admin_ticket_plugin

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
