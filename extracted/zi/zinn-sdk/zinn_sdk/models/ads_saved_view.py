from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_saved_view_cadence import AdsSavedViewCadence

if TYPE_CHECKING:
    from ..models.ads_saved_view_chart import AdsSavedViewChart
    from ..models.ads_saved_view_params import AdsSavedViewParams


T = TypeVar("T", bound="AdsSavedView")


@_attrs_define
class AdsSavedView:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        params (AdsSavedViewParams): The `/ads/analytics` filters, exactly the analytics API's query parameters (only
            those set).
        chart (AdsSavedViewChart):
        created_by (str):
        created_at (datetime.datetime | None):
        updated_at (datetime.datetime | None):
        mail_cadence (AdsSavedViewCadence):
        mail_recipients (list[UUID]):
        mail_next_run_at (datetime.datetime | None):
        mail_last_sent_at (datetime.datetime | None):
        mail_last_error (str): `notInGoodStanding`, `mailRefused` (a recipient refused fewer than 3 times this period:
            retried within the hour), `recipientRefused` (a recipient refused 3 times, left until the next period),
            `renderFailed` (retried within the hour), `renderGaveUp` (could not be prepared 3 times: tried again at the next
            scheduled send), `noRecipients` (nobody on the list can still receive it: nothing sent) or empty.
    """

    id: UUID
    org_id: UUID
    name: str
    params: AdsSavedViewParams
    chart: AdsSavedViewChart
    created_by: str
    created_at: datetime.datetime | None
    updated_at: datetime.datetime | None
    mail_cadence: AdsSavedViewCadence
    mail_recipients: list[UUID]
    mail_next_run_at: datetime.datetime | None
    mail_last_sent_at: datetime.datetime | None
    mail_last_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        params = self.params.to_dict()

        chart = self.chart.to_dict()

        created_by = self.created_by

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        mail_cadence = self.mail_cadence.value

        mail_recipients = []
        for mail_recipients_item_data in self.mail_recipients:
            mail_recipients_item = str(mail_recipients_item_data)
            mail_recipients.append(mail_recipients_item)

        mail_next_run_at: None | str
        if isinstance(self.mail_next_run_at, datetime.datetime):
            mail_next_run_at = self.mail_next_run_at.isoformat()
        else:
            mail_next_run_at = self.mail_next_run_at

        mail_last_sent_at: None | str
        if isinstance(self.mail_last_sent_at, datetime.datetime):
            mail_last_sent_at = self.mail_last_sent_at.isoformat()
        else:
            mail_last_sent_at = self.mail_last_sent_at

        mail_last_error = self.mail_last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "params": params,
                "chart": chart,
                "created_by": created_by,
                "created_at": created_at,
                "updated_at": updated_at,
                "mail_cadence": mail_cadence,
                "mail_recipients": mail_recipients,
                "mail_next_run_at": mail_next_run_at,
                "mail_last_sent_at": mail_last_sent_at,
                "mail_last_error": mail_last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_saved_view_chart import AdsSavedViewChart  # noqa: PLC0415
        from ..models.ads_saved_view_params import AdsSavedViewParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        params = AdsSavedViewParams.from_dict(d.pop("params"))

        chart = AdsSavedViewChart.from_dict(d.pop("chart"))

        created_by = d.pop("created_by")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        mail_cadence = AdsSavedViewCadence(d.pop("mail_cadence"))

        mail_recipients = []
        _mail_recipients = d.pop("mail_recipients")
        for mail_recipients_item_data in _mail_recipients:
            mail_recipients_item = UUID(mail_recipients_item_data)

            mail_recipients.append(mail_recipients_item)

        def _parse_mail_next_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mail_next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return mail_next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        mail_next_run_at = _parse_mail_next_run_at(d.pop("mail_next_run_at"))

        def _parse_mail_last_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mail_last_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return mail_last_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        mail_last_sent_at = _parse_mail_last_sent_at(d.pop("mail_last_sent_at"))

        mail_last_error = d.pop("mail_last_error")

        ads_saved_view = cls(
            id=id,
            org_id=org_id,
            name=name,
            params=params,
            chart=chart,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            mail_cadence=mail_cadence,
            mail_recipients=mail_recipients,
            mail_next_run_at=mail_next_run_at,
            mail_last_sent_at=mail_last_sent_at,
            mail_last_error=mail_last_error,
        )

        ads_saved_view.additional_properties = d
        return ads_saved_view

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
