from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_sequence_status import EmailMarketingColdSequenceStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_sequence_enrolments import EmailMarketingColdSequenceEnrolments
    from ..models.email_marketing_cold_step import EmailMarketingColdStep
    from ..models.email_marketing_cold_texts import EmailMarketingColdTexts


T = TypeVar("T", bound="EmailMarketingColdSequence")


@_attrs_define
class EmailMarketingColdSequence:
    """
    Attributes:
        id (UUID):
        name (str):
        status (EmailMarketingColdSequenceStatus):
        locale (str):
        time_zone (str):
        window_days (list[int]):
        postal_address (str):
        mailbox_ids (list[UUID]):
        created_at (datetime.datetime):
        enrolments (EmailMarketingColdSequenceEnrolments): Leads per enrolment status.
        window_start_hour (int | Unset):
        window_end_hour (int | Unset):
        stop_on_company_reply (bool | Unset):
        track_opens (bool | Unset):
        track_clicks (bool | Unset):
        launched_at (datetime.datetime | None | Unset):
        eta_days (float | None | Unset): Days to finish at the current caps (leads x steps / summed daily caps).
        steps (list[EmailMarketingColdStep] | Unset): Only on the single-sequence answers.
        texts (EmailMarketingColdTexts | None | Unset): Only on the single-sequence answers; null without text steps.
    """

    id: UUID
    name: str
    status: EmailMarketingColdSequenceStatus
    locale: str
    time_zone: str
    window_days: list[int]
    postal_address: str
    mailbox_ids: list[UUID]
    created_at: datetime.datetime
    enrolments: EmailMarketingColdSequenceEnrolments
    window_start_hour: int | Unset = UNSET
    window_end_hour: int | Unset = UNSET
    stop_on_company_reply: bool | Unset = UNSET
    track_opens: bool | Unset = UNSET
    track_clicks: bool | Unset = UNSET
    launched_at: datetime.datetime | None | Unset = UNSET
    eta_days: float | None | Unset = UNSET
    steps: list[EmailMarketingColdStep] | Unset = UNSET
    texts: EmailMarketingColdTexts | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_cold_texts import EmailMarketingColdTexts  # noqa: PLC0415

        id = str(self.id)

        name = self.name

        status = self.status.value

        locale = self.locale

        time_zone = self.time_zone

        window_days = self.window_days

        postal_address = self.postal_address

        mailbox_ids = []
        for mailbox_ids_item_data in self.mailbox_ids:
            mailbox_ids_item = str(mailbox_ids_item_data)
            mailbox_ids.append(mailbox_ids_item)

        created_at = self.created_at.isoformat()

        enrolments = self.enrolments.to_dict()

        window_start_hour = self.window_start_hour

        window_end_hour = self.window_end_hour

        stop_on_company_reply = self.stop_on_company_reply

        track_opens = self.track_opens

        track_clicks = self.track_clicks

        launched_at: None | str | Unset
        if isinstance(self.launched_at, Unset):
            launched_at = UNSET
        elif isinstance(self.launched_at, datetime.datetime):
            launched_at = self.launched_at.isoformat()
        else:
            launched_at = self.launched_at

        eta_days: float | None | Unset
        if isinstance(self.eta_days, Unset):
            eta_days = UNSET
        else:
            eta_days = self.eta_days

        steps: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.steps, Unset):
            steps = []
            for steps_item_data in self.steps:
                steps_item = steps_item_data.to_dict()
                steps.append(steps_item)

        texts: dict[str, Any] | None | Unset
        if isinstance(self.texts, Unset):
            texts = UNSET
        elif isinstance(self.texts, EmailMarketingColdTexts):
            texts = self.texts.to_dict()
        else:
            texts = self.texts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "locale": locale,
                "time_zone": time_zone,
                "window_days": window_days,
                "postal_address": postal_address,
                "mailbox_ids": mailbox_ids,
                "created_at": created_at,
                "enrolments": enrolments,
            }
        )
        if window_start_hour is not UNSET:
            field_dict["window_start_hour"] = window_start_hour
        if window_end_hour is not UNSET:
            field_dict["window_end_hour"] = window_end_hour
        if stop_on_company_reply is not UNSET:
            field_dict["stop_on_company_reply"] = stop_on_company_reply
        if track_opens is not UNSET:
            field_dict["track_opens"] = track_opens
        if track_clicks is not UNSET:
            field_dict["track_clicks"] = track_clicks
        if launched_at is not UNSET:
            field_dict["launched_at"] = launched_at
        if eta_days is not UNSET:
            field_dict["eta_days"] = eta_days
        if steps is not UNSET:
            field_dict["steps"] = steps
        if texts is not UNSET:
            field_dict["texts"] = texts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_sequence_enrolments import EmailMarketingColdSequenceEnrolments  # noqa: PLC0415
        from ..models.email_marketing_cold_step import EmailMarketingColdStep  # noqa: PLC0415
        from ..models.email_marketing_cold_texts import EmailMarketingColdTexts  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        status = EmailMarketingColdSequenceStatus(d.pop("status"))

        locale = d.pop("locale")

        time_zone = d.pop("time_zone")

        window_days = cast(list[int], d.pop("window_days"))

        postal_address = d.pop("postal_address")

        mailbox_ids = []
        _mailbox_ids = d.pop("mailbox_ids")
        for mailbox_ids_item_data in _mailbox_ids:
            mailbox_ids_item = UUID(mailbox_ids_item_data)

            mailbox_ids.append(mailbox_ids_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        enrolments = EmailMarketingColdSequenceEnrolments.from_dict(d.pop("enrolments"))

        window_start_hour = d.pop("window_start_hour", UNSET)

        window_end_hour = d.pop("window_end_hour", UNSET)

        stop_on_company_reply = d.pop("stop_on_company_reply", UNSET)

        track_opens = d.pop("track_opens", UNSET)

        track_clicks = d.pop("track_clicks", UNSET)

        def _parse_launched_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                launched_at_type_0 = datetime.datetime.fromisoformat(data)

                return launched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        launched_at = _parse_launched_at(d.pop("launched_at", UNSET))

        def _parse_eta_days(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        eta_days = _parse_eta_days(d.pop("eta_days", UNSET))

        _steps = d.pop("steps", UNSET)
        steps: list[EmailMarketingColdStep] | Unset = UNSET
        if _steps is not UNSET:
            steps = []
            for steps_item_data in _steps:
                steps_item = EmailMarketingColdStep.from_dict(steps_item_data)

                steps.append(steps_item)

        def _parse_texts(data: object) -> EmailMarketingColdTexts | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                texts_type_1 = EmailMarketingColdTexts.from_dict(data)

                return texts_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingColdTexts | None | Unset, data)

        texts = _parse_texts(d.pop("texts", UNSET))

        email_marketing_cold_sequence = cls(
            id=id,
            name=name,
            status=status,
            locale=locale,
            time_zone=time_zone,
            window_days=window_days,
            postal_address=postal_address,
            mailbox_ids=mailbox_ids,
            created_at=created_at,
            enrolments=enrolments,
            window_start_hour=window_start_hour,
            window_end_hour=window_end_hour,
            stop_on_company_reply=stop_on_company_reply,
            track_opens=track_opens,
            track_clicks=track_clicks,
            launched_at=launched_at,
            eta_days=eta_days,
            steps=steps,
            texts=texts,
        )

        email_marketing_cold_sequence.additional_properties = d
        return email_marketing_cold_sequence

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
