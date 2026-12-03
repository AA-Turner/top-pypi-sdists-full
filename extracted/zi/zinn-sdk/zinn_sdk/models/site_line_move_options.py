from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_line_move_options_blocked_reason_type_1 import SiteLineMoveOptionsBlockedReasonType1
from ..models.site_line_move_options_blocked_reason_type_2_type_1 import SiteLineMoveOptionsBlockedReasonType2Type1
from ..models.site_line_move_options_blocked_reason_type_3_type_1 import SiteLineMoveOptionsBlockedReasonType3Type1

if TYPE_CHECKING:
    from ..models.site_line_move import SiteLineMove
    from ..models.site_line_move_options_offer_type_0 import SiteLineMoveOptionsOfferType0
    from ..models.site_line_move_options_plan_type_0 import SiteLineMoveOptionsPlanType0


T = TypeVar("T", bound="SiteLineMoveOptions")


@_attrs_define
class SiteLineMoveOptions:
    """
    Attributes:
        current_line (str):
        targets (list[str]):
        target_line (str):
        free_slot (bool): A live subscription of the target line has a free site slot.
        price_due (bool): No free slot; a plan of the line must be bought first.
        plan (None | SiteLineMoveOptionsPlanType0): The cheapest monthly plan of the target line, when `price_due`.
        blocked_reason (None | SiteLineMoveOptionsBlockedReasonType1 | SiteLineMoveOptionsBlockedReasonType2Type1 |
            SiteLineMoveOptionsBlockedReasonType3Type1):
        regions (list[str]): Cities with a server of the target line that has room (empty when blocked before capacity
            is read).
        region (str): The city the move lands in; empty means the customer must choose one of `regions`.
        move (None | SiteLineMove):
        move_back_until (datetime.datetime | None):
        offer (None | SiteLineMoveOptionsOfferType0): P1-135: we suggested moving this Footprint-Free site to Mainstream
            because it passed `threshold` human page views over 30 days. `null` when never offered or dismissed.
    """

    current_line: str
    targets: list[str]
    target_line: str
    free_slot: bool
    price_due: bool
    plan: None | SiteLineMoveOptionsPlanType0
    blocked_reason: (
        None
        | SiteLineMoveOptionsBlockedReasonType1
        | SiteLineMoveOptionsBlockedReasonType2Type1
        | SiteLineMoveOptionsBlockedReasonType3Type1
    )
    regions: list[str]
    region: str
    move: None | SiteLineMove
    move_back_until: datetime.datetime | None
    offer: None | SiteLineMoveOptionsOfferType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_line_move import SiteLineMove  # noqa: PLC0415
        from ..models.site_line_move_options_offer_type_0 import SiteLineMoveOptionsOfferType0  # noqa: PLC0415
        from ..models.site_line_move_options_plan_type_0 import SiteLineMoveOptionsPlanType0  # noqa: PLC0415

        current_line = self.current_line

        targets = self.targets

        target_line = self.target_line

        free_slot = self.free_slot

        price_due = self.price_due

        plan: dict[str, Any] | None
        if isinstance(self.plan, SiteLineMoveOptionsPlanType0):
            plan = self.plan.to_dict()
        else:
            plan = self.plan

        blocked_reason: None | str
        if isinstance(self.blocked_reason, SiteLineMoveOptionsBlockedReasonType1):
            blocked_reason = self.blocked_reason.value
        elif isinstance(self.blocked_reason, SiteLineMoveOptionsBlockedReasonType2Type1):
            blocked_reason = self.blocked_reason.value
        elif isinstance(self.blocked_reason, SiteLineMoveOptionsBlockedReasonType3Type1):
            blocked_reason = self.blocked_reason.value
        else:
            blocked_reason = self.blocked_reason

        regions = self.regions

        region = self.region

        move: dict[str, Any] | None
        if isinstance(self.move, SiteLineMove):
            move = self.move.to_dict()
        else:
            move = self.move

        move_back_until: None | str
        if isinstance(self.move_back_until, datetime.datetime):
            move_back_until = self.move_back_until.isoformat()
        else:
            move_back_until = self.move_back_until

        offer: dict[str, Any] | None
        if isinstance(self.offer, SiteLineMoveOptionsOfferType0):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "current_line": current_line,
                "targets": targets,
                "target_line": target_line,
                "free_slot": free_slot,
                "price_due": price_due,
                "plan": plan,
                "blocked_reason": blocked_reason,
                "regions": regions,
                "region": region,
                "move": move,
                "move_back_until": move_back_until,
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_line_move import SiteLineMove  # noqa: PLC0415
        from ..models.site_line_move_options_offer_type_0 import SiteLineMoveOptionsOfferType0  # noqa: PLC0415
        from ..models.site_line_move_options_plan_type_0 import SiteLineMoveOptionsPlanType0  # noqa: PLC0415

        d = dict(src_dict)
        current_line = d.pop("current_line")

        targets = cast(list[str], d.pop("targets"))

        target_line = d.pop("target_line")

        free_slot = d.pop("free_slot")

        price_due = d.pop("price_due")

        def _parse_plan(data: object) -> None | SiteLineMoveOptionsPlanType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_type_0 = SiteLineMoveOptionsPlanType0.from_dict(data)

                return plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteLineMoveOptionsPlanType0, data)

        plan = _parse_plan(d.pop("plan"))

        def _parse_blocked_reason(
            data: object,
        ) -> (
            None
            | SiteLineMoveOptionsBlockedReasonType1
            | SiteLineMoveOptionsBlockedReasonType2Type1
            | SiteLineMoveOptionsBlockedReasonType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_reason_type_1 = SiteLineMoveOptionsBlockedReasonType1(data)

                return blocked_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_reason_type_2_type_1 = SiteLineMoveOptionsBlockedReasonType2Type1(data)

                return blocked_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                blocked_reason_type_3_type_1 = SiteLineMoveOptionsBlockedReasonType3Type1(data)

                return blocked_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteLineMoveOptionsBlockedReasonType1
                | SiteLineMoveOptionsBlockedReasonType2Type1
                | SiteLineMoveOptionsBlockedReasonType3Type1,
                data,
            )

        blocked_reason = _parse_blocked_reason(d.pop("blocked_reason"))

        regions = cast(list[str], d.pop("regions"))

        region = d.pop("region")

        def _parse_move(data: object) -> None | SiteLineMove:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                move_type_1 = SiteLineMove.from_dict(data)

                return move_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteLineMove, data)

        move = _parse_move(d.pop("move"))

        def _parse_move_back_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                move_back_until_type_0 = datetime.datetime.fromisoformat(data)

                return move_back_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        move_back_until = _parse_move_back_until(d.pop("move_back_until"))

        def _parse_offer(data: object) -> None | SiteLineMoveOptionsOfferType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = SiteLineMoveOptionsOfferType0.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteLineMoveOptionsOfferType0, data)

        offer = _parse_offer(d.pop("offer"))

        site_line_move_options = cls(
            current_line=current_line,
            targets=targets,
            target_line=target_line,
            free_slot=free_slot,
            price_due=price_due,
            plan=plan,
            blocked_reason=blocked_reason,
            regions=regions,
            region=region,
            move=move,
            move_back_until=move_back_until,
            offer=offer,
        )

        site_line_move_options.additional_properties = d
        return site_line_move_options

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
