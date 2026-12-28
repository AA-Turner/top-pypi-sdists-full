from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.my_seo_engagement_state import MySeoEngagementState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.my_seo_engagement_messages_item import MySeoEngagementMessagesItem
    from ..models.my_seo_engagement_periods_item import MySeoEngagementPeriodsItem
    from ..models.my_seo_engagement_reports_item import MySeoEngagementReportsItem


T = TypeVar("T", bound="MySeoEngagement")


@_attrs_define
class MySeoEngagement:
    """
    Attributes:
        id (UUID):
        client_org_id (UUID):
        name (str):
        website (str):
        state (MySeoEngagementState):
        start_date (datetime.date):
        fee_minor (int): Monthly fee in minor units.
        currency (str):
        keyword_count (int):
        periods (list[MySeoEngagementPeriodsItem]):
        reports (list[MySeoEngagementReportsItem]):
        onboarding_open (bool | Unset): True until the onboarding answers are complete, for every linked client: opened
            by a subscription or entered by hand (getMySeoOnboarding / saveMySeoOnboarding).
        messages (list[MySeoEngagementMessagesItem] | Unset): The chat thread with the SEO team, oldest first (never
            says which staff member wrote).
    """

    id: UUID
    client_org_id: UUID
    name: str
    website: str
    state: MySeoEngagementState
    start_date: datetime.date
    fee_minor: int
    currency: str
    keyword_count: int
    periods: list[MySeoEngagementPeriodsItem]
    reports: list[MySeoEngagementReportsItem]
    onboarding_open: bool | Unset = UNSET
    messages: list[MySeoEngagementMessagesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        client_org_id = str(self.client_org_id)

        name = self.name

        website = self.website

        state = self.state.value

        start_date = self.start_date.isoformat()

        fee_minor = self.fee_minor

        currency = self.currency

        keyword_count = self.keyword_count

        periods = []
        for periods_item_data in self.periods:
            periods_item = periods_item_data.to_dict()
            periods.append(periods_item)

        reports = []
        for reports_item_data in self.reports:
            reports_item = reports_item_data.to_dict()
            reports.append(reports_item)

        onboarding_open = self.onboarding_open

        messages: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.messages, Unset):
            messages = []
            for messages_item_data in self.messages:
                messages_item = messages_item_data.to_dict()
                messages.append(messages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_org_id": client_org_id,
                "name": name,
                "website": website,
                "state": state,
                "start_date": start_date,
                "fee_minor": fee_minor,
                "currency": currency,
                "keyword_count": keyword_count,
                "periods": periods,
                "reports": reports,
            }
        )
        if onboarding_open is not UNSET:
            field_dict["onboarding_open"] = onboarding_open
        if messages is not UNSET:
            field_dict["messages"] = messages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.my_seo_engagement_messages_item import MySeoEngagementMessagesItem  # noqa: PLC0415
        from ..models.my_seo_engagement_periods_item import MySeoEngagementPeriodsItem  # noqa: PLC0415
        from ..models.my_seo_engagement_reports_item import MySeoEngagementReportsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        client_org_id = UUID(d.pop("client_org_id"))

        name = d.pop("name")

        website = d.pop("website")

        state = MySeoEngagementState(d.pop("state"))

        start_date = datetime.date.fromisoformat(d.pop("start_date"))

        fee_minor = d.pop("fee_minor")

        currency = d.pop("currency")

        keyword_count = d.pop("keyword_count")

        periods = []
        _periods = d.pop("periods")
        for periods_item_data in _periods:
            periods_item = MySeoEngagementPeriodsItem.from_dict(periods_item_data)

            periods.append(periods_item)

        reports = []
        _reports = d.pop("reports")
        for reports_item_data in _reports:
            reports_item = MySeoEngagementReportsItem.from_dict(reports_item_data)

            reports.append(reports_item)

        onboarding_open = d.pop("onboarding_open", UNSET)

        _messages = d.pop("messages", UNSET)
        messages: list[MySeoEngagementMessagesItem] | Unset = UNSET
        if _messages is not UNSET:
            messages = []
            for messages_item_data in _messages:
                messages_item = MySeoEngagementMessagesItem.from_dict(messages_item_data)

                messages.append(messages_item)

        my_seo_engagement = cls(
            id=id,
            client_org_id=client_org_id,
            name=name,
            website=website,
            state=state,
            start_date=start_date,
            fee_minor=fee_minor,
            currency=currency,
            keyword_count=keyword_count,
            periods=periods,
            reports=reports,
            onboarding_open=onboarding_open,
            messages=messages,
        )

        my_seo_engagement.additional_properties = d
        return my_seo_engagement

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
