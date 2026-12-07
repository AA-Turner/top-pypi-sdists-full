from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.connected_server_discovered_site import ConnectedServerDiscoveredSite


T = TypeVar("T", bound="ConnectedServerDiscovery")


@_attrs_define
class ConnectedServerDiscovery:
    """ANS-049 used-server pre-flight: what was found on the machine, which sites are already in the dashboard, and what an
    import changes (only a dashboard row) and keeps (the web server config, files, DNS and any other panel).

        Attributes:
            server_id (UUID):
            discovered_at (datetime.datetime | None):
            reported (bool): The agent has sent a discovery (an older agent never does until its install line is re-run).
            used_server (bool):
            panels (list[str]):
            sites (list[ConnectedServerDiscoveredSite]):
            import_changes (list[str]):
            import_keeps (list[str]):
    """

    server_id: UUID
    discovered_at: datetime.datetime | None
    reported: bool
    used_server: bool
    panels: list[str]
    sites: list[ConnectedServerDiscoveredSite]
    import_changes: list[str]
    import_keeps: list[str]

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        discovered_at: None | str
        if isinstance(self.discovered_at, datetime.datetime):
            discovered_at = self.discovered_at.isoformat()
        else:
            discovered_at = self.discovered_at

        reported = self.reported

        used_server = self.used_server

        panels = self.panels

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        import_changes = self.import_changes

        import_keeps = self.import_keeps

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "discovered_at": discovered_at,
                "reported": reported,
                "used_server": used_server,
                "panels": panels,
                "sites": sites,
                "import_changes": import_changes,
                "import_keeps": import_keeps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server_discovered_site import ConnectedServerDiscoveredSite  # noqa: PLC0415

        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        def _parse_discovered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                discovered_at_type_0 = datetime.datetime.fromisoformat(data)

                return discovered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        discovered_at = _parse_discovered_at(d.pop("discovered_at"))

        reported = d.pop("reported")

        used_server = d.pop("used_server")

        panels = cast(list[str], d.pop("panels"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = ConnectedServerDiscoveredSite.from_dict(sites_item_data)

            sites.append(sites_item)

        import_changes = cast(list[str], d.pop("import_changes"))

        import_keeps = cast(list[str], d.pop("import_keeps"))

        connected_server_discovery = cls(
            server_id=server_id,
            discovered_at=discovered_at,
            reported=reported,
            used_server=used_server,
            panels=panels,
            sites=sites,
            import_changes=import_changes,
            import_keeps=import_keeps,
        )

        return connected_server_discovery
