from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_seo_site_status import AgencySeoSiteStatus

if TYPE_CHECKING:
    from ..models.agency_seo_site_client_type_0 import AgencySeoSiteClientType0
    from ..models.agency_seo_site_held_kinds import AgencySeoSiteHeldKinds
    from ..models.agency_seo_site_scores import AgencySeoSiteScores


T = TypeVar("T", bound="AgencySeoSite")


@_attrs_define
class AgencySeoSite:
    """
    Attributes:
        connection_id (UUID):
        site_url (str):
        domain (str):
        status (AgencySeoSiteStatus):
        scopes (list[str]):
        plugin_version (str):
        last_used_at (datetime.datetime | None):
        created_at (datetime.datetime):
        target_id (None | UUID):
        monthly_spend_cap_micros (int | None): USD micros.
        spent_this_month_micros (int): USD micros, net of refunds, from the credit ledger.
        cap_remaining_micros (int | None):
        held_kinds (AgencySeoSiteHeldKinds): Kinds held for credit, and since when.
        open_guard_incidents (int):
        scores (AgencySeoSiteScores):
        client (AgencySeoSiteClientType0 | None):
    """

    connection_id: UUID
    site_url: str
    domain: str
    status: AgencySeoSiteStatus
    scopes: list[str]
    plugin_version: str
    last_used_at: datetime.datetime | None
    created_at: datetime.datetime
    target_id: None | UUID
    monthly_spend_cap_micros: int | None
    spent_this_month_micros: int
    cap_remaining_micros: int | None
    held_kinds: AgencySeoSiteHeldKinds
    open_guard_incidents: int
    scores: AgencySeoSiteScores
    client: AgencySeoSiteClientType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_seo_site_client_type_0 import AgencySeoSiteClientType0  # noqa: PLC0415

        connection_id = str(self.connection_id)

        site_url = self.site_url

        domain = self.domain

        status = self.status.value

        scopes = self.scopes

        plugin_version = self.plugin_version

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        created_at = self.created_at.isoformat()

        target_id: None | str
        if isinstance(self.target_id, UUID):
            target_id = str(self.target_id)
        else:
            target_id = self.target_id

        monthly_spend_cap_micros: int | None
        monthly_spend_cap_micros = self.monthly_spend_cap_micros

        spent_this_month_micros = self.spent_this_month_micros

        cap_remaining_micros: int | None
        cap_remaining_micros = self.cap_remaining_micros

        held_kinds = self.held_kinds.to_dict()

        open_guard_incidents = self.open_guard_incidents

        scores = self.scores.to_dict()

        client: dict[str, Any] | None
        if isinstance(self.client, AgencySeoSiteClientType0):
            client = self.client.to_dict()
        else:
            client = self.client

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "site_url": site_url,
                "domain": domain,
                "status": status,
                "scopes": scopes,
                "plugin_version": plugin_version,
                "last_used_at": last_used_at,
                "created_at": created_at,
                "target_id": target_id,
                "monthly_spend_cap_micros": monthly_spend_cap_micros,
                "spent_this_month_micros": spent_this_month_micros,
                "cap_remaining_micros": cap_remaining_micros,
                "held_kinds": held_kinds,
                "open_guard_incidents": open_guard_incidents,
                "scores": scores,
                "client": client,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_seo_site_client_type_0 import AgencySeoSiteClientType0  # noqa: PLC0415
        from ..models.agency_seo_site_held_kinds import AgencySeoSiteHeldKinds  # noqa: PLC0415
        from ..models.agency_seo_site_scores import AgencySeoSiteScores  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        site_url = d.pop("site_url")

        domain = d.pop("domain")

        status = AgencySeoSiteStatus(d.pop("status"))

        scopes = cast(list[str], d.pop("scopes"))

        plugin_version = d.pop("plugin_version")

        def _parse_last_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_target_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_id_type_0 = UUID(data)

                return target_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        target_id = _parse_target_id(d.pop("target_id"))

        def _parse_monthly_spend_cap_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_spend_cap_micros = _parse_monthly_spend_cap_micros(d.pop("monthly_spend_cap_micros"))

        spent_this_month_micros = d.pop("spent_this_month_micros")

        def _parse_cap_remaining_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cap_remaining_micros = _parse_cap_remaining_micros(d.pop("cap_remaining_micros"))

        held_kinds = AgencySeoSiteHeldKinds.from_dict(d.pop("held_kinds"))

        open_guard_incidents = d.pop("open_guard_incidents")

        scores = AgencySeoSiteScores.from_dict(d.pop("scores"))

        def _parse_client(data: object) -> AgencySeoSiteClientType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                client_type_0 = AgencySeoSiteClientType0.from_dict(data)

                return client_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencySeoSiteClientType0 | None, data)

        client = _parse_client(d.pop("client"))

        agency_seo_site = cls(
            connection_id=connection_id,
            site_url=site_url,
            domain=domain,
            status=status,
            scopes=scopes,
            plugin_version=plugin_version,
            last_used_at=last_used_at,
            created_at=created_at,
            target_id=target_id,
            monthly_spend_cap_micros=monthly_spend_cap_micros,
            spent_this_month_micros=spent_this_month_micros,
            cap_remaining_micros=cap_remaining_micros,
            held_kinds=held_kinds,
            open_guard_incidents=open_guard_incidents,
            scores=scores,
            client=client,
        )

        agency_seo_site.additional_properties = d
        return agency_seo_site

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
