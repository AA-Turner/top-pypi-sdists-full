from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_review_spec_options_item import AdsReviewSpecOptionsItem
from ..models.ads_review_spec_subject import AdsReviewSpecSubject
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsReviewSpec")


@_attrs_define
class AdsReviewSpec:
    """A scheduled review to create (AUTOREVIEW1, docs/1006 §54). `due_on` or `days`.

    Attributes:
        title (str):
        subject (AdsReviewSpecSubject | Unset):  Default: AdsReviewSpecSubject.RESULTS.
        question (str | Unset):
        due_on (datetime.date | Unset):
        days (int | Unset):
        measure_from (datetime.date | Unset):
        campaign_ids (list[str] | Unset):
        change_id (UUID | Unset):
        options (list[AdsReviewSpecOptionsItem] | Unset):
    """

    title: str
    subject: AdsReviewSpecSubject | Unset = AdsReviewSpecSubject.RESULTS
    question: str | Unset = UNSET
    due_on: datetime.date | Unset = UNSET
    days: int | Unset = UNSET
    measure_from: datetime.date | Unset = UNSET
    campaign_ids: list[str] | Unset = UNSET
    change_id: UUID | Unset = UNSET
    options: list[AdsReviewSpecOptionsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        subject: str | Unset = UNSET
        if not isinstance(self.subject, Unset):
            subject = self.subject.value

        question = self.question

        due_on: str | Unset = UNSET
        if not isinstance(self.due_on, Unset):
            due_on = self.due_on.isoformat()

        days = self.days

        measure_from: str | Unset = UNSET
        if not isinstance(self.measure_from, Unset):
            measure_from = self.measure_from.isoformat()

        campaign_ids: list[str] | Unset = UNSET
        if not isinstance(self.campaign_ids, Unset):
            campaign_ids = self.campaign_ids

        change_id: str | Unset = UNSET
        if not isinstance(self.change_id, Unset):
            change_id = str(self.change_id)

        options: list[str] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = []
            for options_item_data in self.options:
                options_item = options_item_data.value
                options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
            }
        )
        if subject is not UNSET:
            field_dict["subject"] = subject
        if question is not UNSET:
            field_dict["question"] = question
        if due_on is not UNSET:
            field_dict["due_on"] = due_on
        if days is not UNSET:
            field_dict["days"] = days
        if measure_from is not UNSET:
            field_dict["measure_from"] = measure_from
        if campaign_ids is not UNSET:
            field_dict["campaign_ids"] = campaign_ids
        if change_id is not UNSET:
            field_dict["change_id"] = change_id
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        _subject = d.pop("subject", UNSET)
        subject: AdsReviewSpecSubject | Unset
        if isinstance(_subject, Unset):
            subject = UNSET
        else:
            subject = AdsReviewSpecSubject(_subject)

        question = d.pop("question", UNSET)

        _due_on = d.pop("due_on", UNSET)
        due_on: datetime.date | Unset
        if isinstance(_due_on, Unset):
            due_on = UNSET
        else:
            due_on = datetime.date.fromisoformat(_due_on)

        days = d.pop("days", UNSET)

        _measure_from = d.pop("measure_from", UNSET)
        measure_from: datetime.date | Unset
        if isinstance(_measure_from, Unset):
            measure_from = UNSET
        else:
            measure_from = datetime.date.fromisoformat(_measure_from)

        campaign_ids = cast(list[str], d.pop("campaign_ids", UNSET))

        _change_id = d.pop("change_id", UNSET)
        change_id: UUID | Unset
        if isinstance(_change_id, Unset):
            change_id = UNSET
        else:
            change_id = UUID(_change_id)

        _options = d.pop("options", UNSET)
        options: list[AdsReviewSpecOptionsItem] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = AdsReviewSpecOptionsItem(options_item_data)

                options.append(options_item)

        ads_review_spec = cls(
            title=title,
            subject=subject,
            question=question,
            due_on=due_on,
            days=days,
            measure_from=measure_from,
            campaign_ids=campaign_ids,
            change_id=change_id,
            options=options,
        )

        ads_review_spec.additional_properties = d
        return ads_review_spec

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
