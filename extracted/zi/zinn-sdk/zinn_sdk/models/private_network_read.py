from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.private_network import PrivateNetwork


T = TypeVar("T", bound="PrivateNetworkRead")


@_attrs_define
class PrivateNetworkRead:
    """`GET /v1/private-network`. `network` is null when the organisation has not bought the product (NIGHTFIX1114 PNEMPTY:
    a normal answer, so a 200, not a 404).

        Attributes:
            network (None | PrivateNetwork):
    """

    network: None | PrivateNetwork

    def to_dict(self) -> dict[str, Any]:
        from ..models.private_network import PrivateNetwork  # noqa: PLC0415

        network: dict[str, Any] | None
        if isinstance(self.network, PrivateNetwork):
            network = self.network.to_dict()
        else:
            network = self.network

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "network": network,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.private_network import PrivateNetwork  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_network(data: object) -> None | PrivateNetwork:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                network_type_0 = PrivateNetwork.from_dict(data)

                return network_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PrivateNetwork, data)

        network = _parse_network(d.pop("network"))

        private_network_read = cls(
            network=network,
        )

        return private_network_read
