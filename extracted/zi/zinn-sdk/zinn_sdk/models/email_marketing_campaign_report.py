from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_campaign_report_status import EmailMarketingCampaignReportStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_ab_result import EmailMarketingAbResult
    from ..models.email_marketing_campaign_report_by_status import EmailMarketingCampaignReportByStatus
    from ..models.email_marketing_campaign_report_links_item import EmailMarketingCampaignReportLinksItem
    from ..models.email_marketing_campaign_report_timeline import EmailMarketingCampaignReportTimeline
    from ..models.email_marketing_zero_bounce_verification import EmailMarketingZeroBounceVerification


T = TypeVar("T", bound="EmailMarketingCampaignReport")


@_attrs_define
class EmailMarketingCampaignReport:
    """
    Attributes:
        campaign_id (UUID):
        status (EmailMarketingCampaignReportStatus):
        recipients (int):
        by_status (EmailMarketingCampaignReportByStatus):
        sent (int):
        refused (int): Messages the mail service clearly refused; not sent.
        unconfirmed (int): Messages without an answer; they may have arrived and are never sent again.
        delivered (int):
        bounced (int):
        complained (int):
        opened (int):
        clicked (int):
        unsubscribed (int):
        bounce_rate_bps (int):
        complaint_rate_bps (int):
        open_rate_bps (int):
        click_rate_bps (int):
        ab (EmailMarketingAbResult | None | Unset): The A/B subject test, or null when the campaign is not a test.
        verification (EmailMarketingZeroBounceVerification | Unset):
        links (list[EmailMarketingCampaignReportLinksItem] | Unset): Every clicked link with the distinct recipients who
            clicked it, busiest first (frozen with the totals when the events are rolled up).
        timeline (EmailMarketingCampaignReportTimeline | Unset): Distinct people who opened / clicked in each hour (each
            day once the events span more than 72 hours), from the first event to the last, quiet buckets as zeros. Frozen
            with the totals when the events are rolled up; a campaign rolled up before the timeline existed returns no
            points.
    """

    campaign_id: UUID
    status: EmailMarketingCampaignReportStatus
    recipients: int
    by_status: EmailMarketingCampaignReportByStatus
    sent: int
    refused: int
    unconfirmed: int
    delivered: int
    bounced: int
    complained: int
    opened: int
    clicked: int
    unsubscribed: int
    bounce_rate_bps: int
    complaint_rate_bps: int
    open_rate_bps: int
    click_rate_bps: int
    ab: EmailMarketingAbResult | None | Unset = UNSET
    verification: EmailMarketingZeroBounceVerification | Unset = UNSET
    links: list[EmailMarketingCampaignReportLinksItem] | Unset = UNSET
    timeline: EmailMarketingCampaignReportTimeline | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_ab_result import EmailMarketingAbResult  # noqa: PLC0415

        campaign_id = str(self.campaign_id)

        status = self.status.value

        recipients = self.recipients

        by_status = self.by_status.to_dict()

        sent = self.sent

        refused = self.refused

        unconfirmed = self.unconfirmed

        delivered = self.delivered

        bounced = self.bounced

        complained = self.complained

        opened = self.opened

        clicked = self.clicked

        unsubscribed = self.unsubscribed

        bounce_rate_bps = self.bounce_rate_bps

        complaint_rate_bps = self.complaint_rate_bps

        open_rate_bps = self.open_rate_bps

        click_rate_bps = self.click_rate_bps

        ab: dict[str, Any] | None | Unset
        if isinstance(self.ab, Unset):
            ab = UNSET
        elif isinstance(self.ab, EmailMarketingAbResult):
            ab = self.ab.to_dict()
        else:
            ab = self.ab

        verification: dict[str, Any] | Unset = UNSET
        if not isinstance(self.verification, Unset):
            verification = self.verification.to_dict()

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        timeline: dict[str, Any] | Unset = UNSET
        if not isinstance(self.timeline, Unset):
            timeline = self.timeline.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "status": status,
                "recipients": recipients,
                "by_status": by_status,
                "sent": sent,
                "refused": refused,
                "unconfirmed": unconfirmed,
                "delivered": delivered,
                "bounced": bounced,
                "complained": complained,
                "opened": opened,
                "clicked": clicked,
                "unsubscribed": unsubscribed,
                "bounce_rate_bps": bounce_rate_bps,
                "complaint_rate_bps": complaint_rate_bps,
                "open_rate_bps": open_rate_bps,
                "click_rate_bps": click_rate_bps,
            }
        )
        if ab is not UNSET:
            field_dict["ab"] = ab
        if verification is not UNSET:
            field_dict["verification"] = verification
        if links is not UNSET:
            field_dict["links"] = links
        if timeline is not UNSET:
            field_dict["timeline"] = timeline

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_ab_result import EmailMarketingAbResult  # noqa: PLC0415
        from ..models.email_marketing_campaign_report_by_status import EmailMarketingCampaignReportByStatus  # noqa: PLC0415
        from ..models.email_marketing_campaign_report_links_item import EmailMarketingCampaignReportLinksItem  # noqa: PLC0415
        from ..models.email_marketing_campaign_report_timeline import EmailMarketingCampaignReportTimeline  # noqa: PLC0415
        from ..models.email_marketing_zero_bounce_verification import EmailMarketingZeroBounceVerification  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = UUID(d.pop("campaign_id"))

        status = EmailMarketingCampaignReportStatus(d.pop("status"))

        recipients = d.pop("recipients")

        by_status = EmailMarketingCampaignReportByStatus.from_dict(d.pop("by_status"))

        sent = d.pop("sent")

        refused = d.pop("refused")

        unconfirmed = d.pop("unconfirmed")

        delivered = d.pop("delivered")

        bounced = d.pop("bounced")

        complained = d.pop("complained")

        opened = d.pop("opened")

        clicked = d.pop("clicked")

        unsubscribed = d.pop("unsubscribed")

        bounce_rate_bps = d.pop("bounce_rate_bps")

        complaint_rate_bps = d.pop("complaint_rate_bps")

        open_rate_bps = d.pop("open_rate_bps")

        click_rate_bps = d.pop("click_rate_bps")

        def _parse_ab(data: object) -> EmailMarketingAbResult | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ab_type_1 = EmailMarketingAbResult.from_dict(data)

                return ab_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingAbResult | None | Unset, data)

        ab = _parse_ab(d.pop("ab", UNSET))

        _verification = d.pop("verification", UNSET)
        verification: EmailMarketingZeroBounceVerification | Unset
        if isinstance(_verification, Unset):
            verification = UNSET
        else:
            verification = EmailMarketingZeroBounceVerification.from_dict(_verification)

        _links = d.pop("links", UNSET)
        links: list[EmailMarketingCampaignReportLinksItem] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = EmailMarketingCampaignReportLinksItem.from_dict(links_item_data)

                links.append(links_item)

        _timeline = d.pop("timeline", UNSET)
        timeline: EmailMarketingCampaignReportTimeline | Unset
        if isinstance(_timeline, Unset):
            timeline = UNSET
        else:
            timeline = EmailMarketingCampaignReportTimeline.from_dict(_timeline)

        email_marketing_campaign_report = cls(
            campaign_id=campaign_id,
            status=status,
            recipients=recipients,
            by_status=by_status,
            sent=sent,
            refused=refused,
            unconfirmed=unconfirmed,
            delivered=delivered,
            bounced=bounced,
            complained=complained,
            opened=opened,
            clicked=clicked,
            unsubscribed=unsubscribed,
            bounce_rate_bps=bounce_rate_bps,
            complaint_rate_bps=complaint_rate_bps,
            open_rate_bps=open_rate_bps,
            click_rate_bps=click_rate_bps,
            ab=ab,
            verification=verification,
            links=links,
            timeline=timeline,
        )

        email_marketing_campaign_report.additional_properties = d
        return email_marketing_campaign_report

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
