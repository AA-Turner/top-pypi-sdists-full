from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_storage_lapse_type_0 import SiteStorageLapseType0
    from ..models.site_storage_move_type_0 import SiteStorageMoveType0
    from ..models.site_storage_offer import SiteStorageOffer
    from ..models.site_storage_own_server_type_0 import SiteStorageOwnServerType0
    from ..models.site_storage_pack import SiteStoragePack
    from ..models.site_storage_usage import SiteStorageUsage


T = TypeVar("T", bound="SiteStorage")


@_attrs_define
class SiteStorage:
    """Extra storage for one site.

    Attributes:
        site_id (UUID):
        offered (bool): Whether extra storage is on sale to this organisation.
        disk (SiteStorageUsage): One resource of a site (disk in MB, or files), in stored units. `limit` is `base +
            packs` (plus any staff grant); `-1` is unlimited and null is not provisioned.
        inodes (SiteStorageUsage): One resource of a site (disk in MB, or files), in stored units. `limit` is `base +
            packs` (plus any staff grant); `-1` is unlimited and null is not provisioned.
        packs (list[SiteStoragePack]):
        offers (list[SiteStorageOffer]):
        own_server (None | SiteStorageOwnServerType0): Set when the site runs on a server the customer owns: it uses
            that server's disk and no storage pack is sold for it. The figures are the server's own and null when it has not
            reported lately. `can_grow` says whether a larger server can be chosen.
        lapse (None | SiteStorageLapseType0): Set while a pack that ended is still in use: the site keeps its space
            until `deadline`, after which only new growth stops. Files are never deleted.
        move (None | SiteStorageMoveType0): The latest "move and add" request for this site.
    """

    site_id: UUID
    offered: bool
    disk: SiteStorageUsage
    inodes: SiteStorageUsage
    packs: list[SiteStoragePack]
    offers: list[SiteStorageOffer]
    own_server: None | SiteStorageOwnServerType0
    lapse: None | SiteStorageLapseType0
    move: None | SiteStorageMoveType0

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_storage_lapse_type_0 import SiteStorageLapseType0  # noqa: PLC0415
        from ..models.site_storage_move_type_0 import SiteStorageMoveType0  # noqa: PLC0415
        from ..models.site_storage_own_server_type_0 import SiteStorageOwnServerType0  # noqa: PLC0415

        site_id = str(self.site_id)

        offered = self.offered

        disk = self.disk.to_dict()

        inodes = self.inodes.to_dict()

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        own_server: dict[str, Any] | None
        if isinstance(self.own_server, SiteStorageOwnServerType0):
            own_server = self.own_server.to_dict()
        else:
            own_server = self.own_server

        lapse: dict[str, Any] | None
        if isinstance(self.lapse, SiteStorageLapseType0):
            lapse = self.lapse.to_dict()
        else:
            lapse = self.lapse

        move: dict[str, Any] | None
        if isinstance(self.move, SiteStorageMoveType0):
            move = self.move.to_dict()
        else:
            move = self.move

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "offered": offered,
                "disk": disk,
                "inodes": inodes,
                "packs": packs,
                "offers": offers,
                "own_server": own_server,
                "lapse": lapse,
                "move": move,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_storage_lapse_type_0 import SiteStorageLapseType0  # noqa: PLC0415
        from ..models.site_storage_move_type_0 import SiteStorageMoveType0  # noqa: PLC0415
        from ..models.site_storage_offer import SiteStorageOffer  # noqa: PLC0415
        from ..models.site_storage_own_server_type_0 import SiteStorageOwnServerType0  # noqa: PLC0415
        from ..models.site_storage_pack import SiteStoragePack  # noqa: PLC0415
        from ..models.site_storage_usage import SiteStorageUsage  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        offered = d.pop("offered")

        disk = SiteStorageUsage.from_dict(d.pop("disk"))

        inodes = SiteStorageUsage.from_dict(d.pop("inodes"))

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = SiteStoragePack.from_dict(packs_item_data)

            packs.append(packs_item)

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = SiteStorageOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        def _parse_own_server(data: object) -> None | SiteStorageOwnServerType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                own_server_type_0 = SiteStorageOwnServerType0.from_dict(data)

                return own_server_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStorageOwnServerType0, data)

        own_server = _parse_own_server(d.pop("own_server"))

        def _parse_lapse(data: object) -> None | SiteStorageLapseType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                lapse_type_0 = SiteStorageLapseType0.from_dict(data)

                return lapse_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStorageLapseType0, data)

        lapse = _parse_lapse(d.pop("lapse"))

        def _parse_move(data: object) -> None | SiteStorageMoveType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                move_type_0 = SiteStorageMoveType0.from_dict(data)

                return move_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStorageMoveType0, data)

        move = _parse_move(d.pop("move"))

        site_storage = cls(
            site_id=site_id,
            offered=offered,
            disk=disk,
            inodes=inodes,
            packs=packs,
            offers=offers,
            own_server=own_server,
            lapse=lapse,
            move=move,
        )

        return site_storage
