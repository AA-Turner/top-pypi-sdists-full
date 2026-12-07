from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_import_request_source import AgencyBoardImportRequestSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_import_request_export import AgencyBoardImportRequestExport


T = TypeVar("T", bound="AgencyBoardImportRequest")


@_attrs_define
class AgencyBoardImportRequest:
    """
    Attributes:
        source (AgencyBoardImportRequestSource): The tool the export came from.
        export (AgencyBoardImportRequestExport): The board export as the tool wrote it. For Trello the importer reads
            `name`, `desc`, `lists`, `cards`, `labels`, `checklists` and the `commentCard` entries of `actions`; everything
            else is ignored.
        name (str | Unset): The new board's name. Defaults to the name in the export.
        org_id (UUID | Unset): The acting agency organisation. Defaults to the `X-Zinn-Org` header.
        client_org_id (None | Unset | UUID): A client organisation of the agency to attach the board to.
    """

    source: AgencyBoardImportRequestSource
    export: AgencyBoardImportRequestExport
    name: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    client_org_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        export = self.export.to_dict()

        name = self.name

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        client_org_id: None | str | Unset
        if isinstance(self.client_org_id, Unset):
            client_org_id = UNSET
        elif isinstance(self.client_org_id, UUID):
            client_org_id = str(self.client_org_id)
        else:
            client_org_id = self.client_org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "export": export,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if client_org_id is not UNSET:
            field_dict["client_org_id"] = client_org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_import_request_export import AgencyBoardImportRequestExport  # noqa: PLC0415

        d = dict(src_dict)
        source = AgencyBoardImportRequestSource(d.pop("source"))

        export = AgencyBoardImportRequestExport.from_dict(d.pop("export"))

        name = d.pop("name", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_client_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_org_id_type_0 = UUID(data)

                return client_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_org_id = _parse_client_org_id(d.pop("client_org_id", UNSET))

        agency_board_import_request = cls(
            source=source,
            export=export,
            name=name,
            org_id=org_id,
            client_org_id=client_org_id,
        )

        agency_board_import_request.additional_properties = d
        return agency_board_import_request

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
