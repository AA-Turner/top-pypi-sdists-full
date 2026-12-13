from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_swap import CdnSwap


T = TypeVar("T", bound="CdnSwapMoveBack")


@_attrs_define
class CdnSwapMoveBack:
    """What a move back did (P6e-031).

    Attributes:
        swap (CdnSwap): A CDN move and what it is waiting for.
        registrar_switched (bool): True when we switched the domain's nameservers back at the registrar ourselves. False
            means the customer sets `nameservers` at their registrar.
        nameservers (list[str]): The exact nameservers the domain must use again (the old zone's pair).
    """

    swap: CdnSwap
    registrar_switched: bool
    nameservers: list[str]

    def to_dict(self) -> dict[str, Any]:
        swap = self.swap.to_dict()

        registrar_switched = self.registrar_switched

        nameservers = self.nameservers

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "swap": swap,
                "registrar_switched": registrar_switched,
                "nameservers": nameservers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_swap import CdnSwap  # noqa: PLC0415

        d = dict(src_dict)
        swap = CdnSwap.from_dict(d.pop("swap"))

        registrar_switched = d.pop("registrar_switched")

        nameservers = cast(list[str], d.pop("nameservers"))

        cdn_swap_move_back = cls(
            swap=swap,
            registrar_switched=registrar_switched,
            nameservers=nameservers,
        )

        return cdn_swap_move_back
