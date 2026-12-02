from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_saved_view_cadence import AdsSavedViewCadence
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_saved_view_chart import AdsSavedViewChart
    from ..models.ads_saved_view_params import AdsSavedViewParams


T = TypeVar("T", bound="AdsSavedViewInput")


@_attrs_define
class AdsSavedViewInput:
    """
    Attributes:
        name (str):
        params (AdsSavedViewParams): The `/ads/analytics` filters, exactly the analytics API's query parameters (only
            those set).
        org_id (UUID | Unset):
        chart (AdsSavedViewChart | Unset):
        mail_cadence (AdsSavedViewCadence | Unset):
        mail_recipients (list[UUID] | Unset):
    """

    name: str
    params: AdsSavedViewParams
    org_id: UUID | Unset = UNSET
    chart: AdsSavedViewChart | Unset = UNSET
    mail_cadence: AdsSavedViewCadence | Unset = UNSET
    mail_recipients: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        params = self.params.to_dict()

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        chart: dict[str, Any] | Unset = UNSET
        if not isinstance(self.chart, Unset):
            chart = self.chart.to_dict()

        mail_cadence: str | Unset = UNSET
        if not isinstance(self.mail_cadence, Unset):
            mail_cadence = self.mail_cadence.value

        mail_recipients: list[str] | Unset = UNSET
        if not isinstance(self.mail_recipients, Unset):
            mail_recipients = []
            for mail_recipients_item_data in self.mail_recipients:
                mail_recipients_item = str(mail_recipients_item_data)
                mail_recipients.append(mail_recipients_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "params": params,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if chart is not UNSET:
            field_dict["chart"] = chart
        if mail_cadence is not UNSET:
            field_dict["mail_cadence"] = mail_cadence
        if mail_recipients is not UNSET:
            field_dict["mail_recipients"] = mail_recipients

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_saved_view_chart import AdsSavedViewChart  # noqa: PLC0415
        from ..models.ads_saved_view_params import AdsSavedViewParams  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        params = AdsSavedViewParams.from_dict(d.pop("params"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _chart = d.pop("chart", UNSET)
        chart: AdsSavedViewChart | Unset
        if isinstance(_chart, Unset):
            chart = UNSET
        else:
            chart = AdsSavedViewChart.from_dict(_chart)

        _mail_cadence = d.pop("mail_cadence", UNSET)
        mail_cadence: AdsSavedViewCadence | Unset
        if isinstance(_mail_cadence, Unset):
            mail_cadence = UNSET
        else:
            mail_cadence = AdsSavedViewCadence(_mail_cadence)

        _mail_recipients = d.pop("mail_recipients", UNSET)
        mail_recipients: list[UUID] | Unset = UNSET
        if _mail_recipients is not UNSET:
            mail_recipients = []
            for mail_recipients_item_data in _mail_recipients:
                mail_recipients_item = UUID(mail_recipients_item_data)

                mail_recipients.append(mail_recipients_item)

        ads_saved_view_input = cls(
            name=name,
            params=params,
            org_id=org_id,
            chart=chart,
            mail_cadence=mail_cadence,
            mail_recipients=mail_recipients,
        )

        ads_saved_view_input.additional_properties = d
        return ads_saved_view_input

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
