from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_listing_task_kind import SeoAutopilotListingTaskKind
from ..models.seo_autopilot_listing_task_sitting import SeoAutopilotListingTaskSitting

T = TypeVar("T", bound="SeoAutopilotListingTask")


@_attrs_define
class SeoAutopilotListingTask:
    """
    Attributes:
        deep_link (str): One-click link for this step: the platform's own page for a platform sitting, else the listing
            once its address is known, else the source's sign-up page; always https.
        can_assist (bool): True when "Do it for me" is offered (a phone code goes to the number we rent per brand); a
            postcard or video stays the customer's.
        id (UUID):
        kind (SeoAutopilotListingTaskKind):
        submit_url (str):
        created_at (datetime.datetime):
        minutes (int): Minutes this step takes the customer (summed into the progress line, DAY-1110).
        sitting (SeoAutopilotListingTaskSitting): What the customer needs in hand for this step: one platform sign-in
            covers every step on that platform, then the phone codes, the postcard/video, the rest.
    """

    deep_link: str
    can_assist: bool
    id: UUID
    kind: SeoAutopilotListingTaskKind
    submit_url: str
    created_at: datetime.datetime
    minutes: int
    sitting: SeoAutopilotListingTaskSitting
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        deep_link = self.deep_link

        can_assist = self.can_assist

        id = str(self.id)

        kind = self.kind.value

        submit_url = self.submit_url

        created_at = self.created_at.isoformat()

        minutes = self.minutes

        sitting = self.sitting.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "deep_link": deep_link,
                "can_assist": can_assist,
                "id": id,
                "kind": kind,
                "submit_url": submit_url,
                "created_at": created_at,
                "minutes": minutes,
                "sitting": sitting,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        deep_link = d.pop("deep_link")

        can_assist = d.pop("can_assist")

        id = UUID(d.pop("id"))

        kind = SeoAutopilotListingTaskKind(d.pop("kind"))

        submit_url = d.pop("submit_url")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        minutes = d.pop("minutes")

        sitting = SeoAutopilotListingTaskSitting(d.pop("sitting"))

        seo_autopilot_listing_task = cls(
            deep_link=deep_link,
            can_assist=can_assist,
            id=id,
            kind=kind,
            submit_url=submit_url,
            created_at=created_at,
            minutes=minutes,
            sitting=sitting,
        )

        seo_autopilot_listing_task.additional_properties = d
        return seo_autopilot_listing_task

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
