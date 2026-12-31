from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_site_source_kind import CampaignSiteSourceKind
from ..models.campaign_site_source_status import CampaignSiteSourceStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping


T = TypeVar("T", bound="CampaignSiteSource")


@_attrs_define
class CampaignSiteSource:
    """
    Attributes:
        id (UUID):
        site_id (None | UUID):
        connection_id (None | UUID):
        sheet_id (None | str): The Google sheet, for `google_sheet`.
        sheet_title (str):
        kind (CampaignSiteSourceKind):
        table (str):
        mapping (CampaignSiteSourceMapping): Which table and columns of the site hold the people. `id` and either
            `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
        contact_list_id (UUID):
        status (CampaignSiteSourceStatus):
        last_error (str):
        last_synced_at (datetime.datetime | None):
        next_sync_at (datetime.datetime | None):
        syncing (bool):
        rows_seen (int):
        contacts_created (int):
        consented (int):
        withdrawn (int):
        created_at (datetime.datetime):
        known_id (None | str | Unset): The known plugin source this row reads (see
            CampaignSiteSourceCandidate.known_id); null for a custom table or the hosted forms.
        sync_started (bool | Unset):
    """

    id: UUID
    site_id: None | UUID
    connection_id: None | UUID
    sheet_id: None | str
    sheet_title: str
    kind: CampaignSiteSourceKind
    table: str
    mapping: CampaignSiteSourceMapping
    contact_list_id: UUID
    status: CampaignSiteSourceStatus
    last_error: str
    last_synced_at: datetime.datetime | None
    next_sync_at: datetime.datetime | None
    syncing: bool
    rows_seen: int
    contacts_created: int
    consented: int
    withdrawn: int
    created_at: datetime.datetime
    known_id: None | str | Unset = UNSET
    sync_started: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        sheet_id: None | str
        sheet_id = self.sheet_id

        sheet_title = self.sheet_title

        kind = self.kind.value

        table = self.table

        mapping = self.mapping.to_dict()

        contact_list_id = str(self.contact_list_id)

        status = self.status.value

        last_error = self.last_error

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        next_sync_at: None | str
        if isinstance(self.next_sync_at, datetime.datetime):
            next_sync_at = self.next_sync_at.isoformat()
        else:
            next_sync_at = self.next_sync_at

        syncing = self.syncing

        rows_seen = self.rows_seen

        contacts_created = self.contacts_created

        consented = self.consented

        withdrawn = self.withdrawn

        created_at = self.created_at.isoformat()

        known_id: None | str | Unset
        if isinstance(self.known_id, Unset):
            known_id = UNSET
        else:
            known_id = self.known_id

        sync_started = self.sync_started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "connection_id": connection_id,
                "sheet_id": sheet_id,
                "sheet_title": sheet_title,
                "kind": kind,
                "table": table,
                "mapping": mapping,
                "contact_list_id": contact_list_id,
                "status": status,
                "last_error": last_error,
                "last_synced_at": last_synced_at,
                "next_sync_at": next_sync_at,
                "syncing": syncing,
                "rows_seen": rows_seen,
                "contacts_created": contacts_created,
                "consented": consented,
                "withdrawn": withdrawn,
                "created_at": created_at,
            }
        )
        if known_id is not UNSET:
            field_dict["known_id"] = known_id
        if sync_started is not UNSET:
            field_dict["sync_started"] = sync_started

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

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

        def _parse_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id"))

        def _parse_sheet_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        sheet_id = _parse_sheet_id(d.pop("sheet_id"))

        sheet_title = d.pop("sheet_title")

        kind = CampaignSiteSourceKind(d.pop("kind"))

        table = d.pop("table")

        mapping = CampaignSiteSourceMapping.from_dict(d.pop("mapping"))

        contact_list_id = UUID(d.pop("contact_list_id"))

        status = CampaignSiteSourceStatus(d.pop("status"))

        last_error = d.pop("last_error")

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

        def _parse_next_sync_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_sync_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_sync_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_sync_at = _parse_next_sync_at(d.pop("next_sync_at"))

        syncing = d.pop("syncing")

        rows_seen = d.pop("rows_seen")

        contacts_created = d.pop("contacts_created")

        consented = d.pop("consented")

        withdrawn = d.pop("withdrawn")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_known_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        known_id = _parse_known_id(d.pop("known_id", UNSET))

        sync_started = d.pop("sync_started", UNSET)

        campaign_site_source = cls(
            id=id,
            site_id=site_id,
            connection_id=connection_id,
            sheet_id=sheet_id,
            sheet_title=sheet_title,
            kind=kind,
            table=table,
            mapping=mapping,
            contact_list_id=contact_list_id,
            status=status,
            last_error=last_error,
            last_synced_at=last_synced_at,
            next_sync_at=next_sync_at,
            syncing=syncing,
            rows_seen=rows_seen,
            contacts_created=contacts_created,
            consented=consented,
            withdrawn=withdrawn,
            created_at=created_at,
            known_id=known_id,
            sync_started=sync_started,
        )

        campaign_site_source.additional_properties = d
        return campaign_site_source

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
