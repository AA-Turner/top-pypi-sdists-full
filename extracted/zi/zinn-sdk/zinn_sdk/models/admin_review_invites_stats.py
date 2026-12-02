from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_review_invites_stats_by_locale import AdminReviewInvitesStatsByLocale
    from ..models.admin_review_invites_stats_by_message import AdminReviewInvitesStatsByMessage


T = TypeVar("T", bound="AdminReviewInvitesStats")


@_attrs_define
class AdminReviewInvitesStats:
    """
    Attributes:
        days (int):
        total (int):
        customers (int):
        by_message (AdminReviewInvitesStatsByMessage):
        by_locale (AdminReviewInvitesStatsByLocale):
        tests (int):
    """

    days: int
    total: int
    customers: int
    by_message: AdminReviewInvitesStatsByMessage
    by_locale: AdminReviewInvitesStatsByLocale
    tests: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        total = self.total

        customers = self.customers

        by_message = self.by_message.to_dict()

        by_locale = self.by_locale.to_dict()

        tests = self.tests

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "total": total,
                "customers": customers,
                "by_message": by_message,
                "by_locale": by_locale,
                "tests": tests,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_review_invites_stats_by_locale import AdminReviewInvitesStatsByLocale  # noqa: PLC0415
        from ..models.admin_review_invites_stats_by_message import AdminReviewInvitesStatsByMessage  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        total = d.pop("total")

        customers = d.pop("customers")

        by_message = AdminReviewInvitesStatsByMessage.from_dict(d.pop("by_message"))

        by_locale = AdminReviewInvitesStatsByLocale.from_dict(d.pop("by_locale"))

        tests = d.pop("tests")

        admin_review_invites_stats = cls(
            days=days,
            total=total,
            customers=customers,
            by_message=by_message,
            by_locale=by_locale,
            tests=tests,
        )

        admin_review_invites_stats.additional_properties = d
        return admin_review_invites_stats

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
