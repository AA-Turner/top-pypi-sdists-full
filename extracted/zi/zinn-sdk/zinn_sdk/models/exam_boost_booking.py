from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.exam_boost_booking_status import ExamBoostBookingStatus

if TYPE_CHECKING:
    from ..models.exam_boost_limits import ExamBoostLimits
    from ..models.exam_boost_money import ExamBoostMoney


T = TypeVar("T", bound="ExamBoostBooking")


@_attrs_define
class ExamBoostBooking:
    """One Exam Boost booking for a site.

    Attributes:
        id (UUID):
        status (ExamBoostBookingStatus):
        free (bool):
        starts_at (datetime.datetime):
        ends_at (datetime.datetime):
        applied_at (datetime.datetime | None):
        reverted_at (datetime.datetime | None):
        ended_early_at (datetime.datetime | None):
        refund_credit (ExamBoostMoney | None):
        boosted_resources (ExamBoostLimits | None):
        plan_resources (ExamBoostLimits | None):
    """

    id: UUID
    status: ExamBoostBookingStatus
    free: bool
    starts_at: datetime.datetime
    ends_at: datetime.datetime
    applied_at: datetime.datetime | None
    reverted_at: datetime.datetime | None
    ended_early_at: datetime.datetime | None
    refund_credit: ExamBoostMoney | None
    boosted_resources: ExamBoostLimits | None
    plan_resources: ExamBoostLimits | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.exam_boost_limits import ExamBoostLimits  # noqa: PLC0415
        from ..models.exam_boost_money import ExamBoostMoney  # noqa: PLC0415

        id = str(self.id)

        status = self.status.value

        free = self.free

        starts_at = self.starts_at.isoformat()

        ends_at = self.ends_at.isoformat()

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        reverted_at: None | str
        if isinstance(self.reverted_at, datetime.datetime):
            reverted_at = self.reverted_at.isoformat()
        else:
            reverted_at = self.reverted_at

        ended_early_at: None | str
        if isinstance(self.ended_early_at, datetime.datetime):
            ended_early_at = self.ended_early_at.isoformat()
        else:
            ended_early_at = self.ended_early_at

        refund_credit: dict[str, Any] | None
        if isinstance(self.refund_credit, ExamBoostMoney):
            refund_credit = self.refund_credit.to_dict()
        else:
            refund_credit = self.refund_credit

        boosted_resources: dict[str, Any] | None
        if isinstance(self.boosted_resources, ExamBoostLimits):
            boosted_resources = self.boosted_resources.to_dict()
        else:
            boosted_resources = self.boosted_resources

        plan_resources: dict[str, Any] | None
        if isinstance(self.plan_resources, ExamBoostLimits):
            plan_resources = self.plan_resources.to_dict()
        else:
            plan_resources = self.plan_resources

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "free": free,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "applied_at": applied_at,
                "reverted_at": reverted_at,
                "ended_early_at": ended_early_at,
                "refund_credit": refund_credit,
                "boosted_resources": boosted_resources,
                "plan_resources": plan_resources,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.exam_boost_limits import ExamBoostLimits  # noqa: PLC0415
        from ..models.exam_boost_money import ExamBoostMoney  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = ExamBoostBookingStatus(d.pop("status"))

        free = d.pop("free")

        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        def _parse_reverted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reverted_at_type_0 = datetime.datetime.fromisoformat(data)

                return reverted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reverted_at = _parse_reverted_at(d.pop("reverted_at"))

        def _parse_ended_early_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_early_at_type_0 = datetime.datetime.fromisoformat(data)

                return ended_early_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ended_early_at = _parse_ended_early_at(d.pop("ended_early_at"))

        def _parse_refund_credit(data: object) -> ExamBoostMoney | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refund_credit_type_1 = ExamBoostMoney.from_dict(data)

                return refund_credit_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostMoney | None, data)

        refund_credit = _parse_refund_credit(d.pop("refund_credit"))

        def _parse_boosted_resources(data: object) -> ExamBoostLimits | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                boosted_resources_type_1 = ExamBoostLimits.from_dict(data)

                return boosted_resources_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostLimits | None, data)

        boosted_resources = _parse_boosted_resources(d.pop("boosted_resources"))

        def _parse_plan_resources(data: object) -> ExamBoostLimits | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_resources_type_1 = ExamBoostLimits.from_dict(data)

                return plan_resources_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostLimits | None, data)

        plan_resources = _parse_plan_resources(d.pop("plan_resources"))

        exam_boost_booking = cls(
            id=id,
            status=status,
            free=free,
            starts_at=starts_at,
            ends_at=ends_at,
            applied_at=applied_at,
            reverted_at=reverted_at,
            ended_early_at=ended_early_at,
            refund_credit=refund_credit,
            boosted_resources=boosted_resources,
            plan_resources=plan_resources,
        )

        exam_boost_booking.additional_properties = d
        return exam_boost_booking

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
