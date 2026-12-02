from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.reseller_ai_client import ResellerAiClient
    from ..models.reseller_ai_pack import ResellerAiPack
    from ..models.reseller_ai_pool import ResellerAiPool


T = TypeVar("T", bound="ResellerAiCredits")


@_attrs_define
class ResellerAiCredits:
    """
    Attributes:
        pool (ResellerAiPool):
        wholesale_discount_bps (int): Your discount off Zinn®'s list price for AI credit, in basis points. Separate from
            your hosting discount — different product, different margin.
        packs (list[ResellerAiPack]):
        clients (list[ResellerAiClient]):
    """

    pool: ResellerAiPool
    wholesale_discount_bps: int
    packs: list[ResellerAiPack]
    clients: list[ResellerAiClient]

    def to_dict(self) -> dict[str, Any]:
        pool = self.pool.to_dict()

        wholesale_discount_bps = self.wholesale_discount_bps

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        clients = []
        for clients_item_data in self.clients:
            clients_item = clients_item_data.to_dict()
            clients.append(clients_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pool": pool,
                "wholesale_discount_bps": wholesale_discount_bps,
                "packs": packs,
                "clients": clients,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_ai_client import ResellerAiClient  # noqa: PLC0415
        from ..models.reseller_ai_pack import ResellerAiPack  # noqa: PLC0415
        from ..models.reseller_ai_pool import ResellerAiPool  # noqa: PLC0415

        d = dict(src_dict)
        pool = ResellerAiPool.from_dict(d.pop("pool"))

        wholesale_discount_bps = d.pop("wholesale_discount_bps")

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = ResellerAiPack.from_dict(packs_item_data)

            packs.append(packs_item)

        clients = []
        _clients = d.pop("clients")
        for clients_item_data in _clients:
            clients_item = ResellerAiClient.from_dict(clients_item_data)

            clients.append(clients_item)

        reseller_ai_credits = cls(
            pool=pool,
            wholesale_discount_bps=wholesale_discount_bps,
            packs=packs,
            clients=clients,
        )

        return reseller_ai_credits
