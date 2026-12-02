from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_swap_record import CdnSwapRecord


T = TypeVar("T", bound="CdnSwapCheck")


@_attrs_define
class CdnSwapCheck:
    """ "Check now" for a CDN move waiting on the domain's nameservers (CDNMOVE): what the domain uses right now against
    what the move needs.

        Attributes:
            waiting (bool): A move on this site is waiting on its nameservers.
            delegated (bool): The domain already answers with the nameservers the move needs.
            nameservers (list[str]): The nameservers to set at the domain's registrar. Empty when `customer_record` is set:
                that move needs one DNS record, never a nameserver change.
            customer_record (CdnSwapRecord | None): The one DNS record to set where the domain's DNS is hosted, for a move
                onto a pull CDN when the domain's DNS is not with us; `null` for every other move.
            live_nameservers (list[str] | None): The domain's nameservers right now; `null` if the lookup did not answer.
    """

    waiting: bool
    delegated: bool
    nameservers: list[str]
    customer_record: CdnSwapRecord | None
    live_nameservers: list[str] | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.cdn_swap_record import CdnSwapRecord  # noqa: PLC0415

        waiting = self.waiting

        delegated = self.delegated

        nameservers = self.nameservers

        customer_record: dict[str, Any] | None
        if isinstance(self.customer_record, CdnSwapRecord):
            customer_record = self.customer_record.to_dict()
        else:
            customer_record = self.customer_record

        live_nameservers: list[str] | None
        if isinstance(self.live_nameservers, list):
            live_nameservers = self.live_nameservers

        else:
            live_nameservers = self.live_nameservers

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "waiting": waiting,
                "delegated": delegated,
                "nameservers": nameservers,
                "customer_record": customer_record,
                "live_nameservers": live_nameservers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_swap_record import CdnSwapRecord  # noqa: PLC0415

        d = dict(src_dict)
        waiting = d.pop("waiting")

        delegated = d.pop("delegated")

        nameservers = cast(list[str], d.pop("nameservers"))

        def _parse_customer_record(data: object) -> CdnSwapRecord | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                customer_record_type_0 = CdnSwapRecord.from_dict(data)

                return customer_record_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnSwapRecord | None, data)

        customer_record = _parse_customer_record(d.pop("customer_record"))

        def _parse_live_nameservers(data: object) -> list[str] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                live_nameservers_type_0 = cast(list[str], data)

                return live_nameservers_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None, data)

        live_nameservers = _parse_live_nameservers(d.pop("live_nameservers"))

        cdn_swap_check = cls(
            waiting=waiting,
            delegated=delegated,
            nameservers=nameservers,
            customer_record=customer_record,
            live_nameservers=live_nameservers,
        )

        return cdn_swap_check
