from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_campaigns_addon_reason_type_1 import ContainerCampaignsAddonReasonType1
from ..models.container_campaigns_addon_reason_type_2_type_1 import ContainerCampaignsAddonReasonType2Type1
from ..models.container_campaigns_addon_reason_type_3_type_1 import ContainerCampaignsAddonReasonType3Type1
from ..models.container_campaigns_addon_source_type_1 import ContainerCampaignsAddonSourceType1
from ..models.container_campaigns_addon_source_type_2_type_1 import ContainerCampaignsAddonSourceType2Type1
from ..models.container_campaigns_addon_source_type_3_type_1 import ContainerCampaignsAddonSourceType3Type1
from ..models.container_campaigns_addon_state import ContainerCampaignsAddonState

T = TypeVar("T", bound="ContainerCampaignsAddon")


@_attrs_define
class ContainerCampaignsAddon:
    """Zinn® Campaigns on one Zinn® Deploy app.

    Attributes:
        state (ContainerCampaignsAddonState): `on`: our line is on the app's page and may run. `deploying`: a build is
            on its way. `not_on_page`: the page has no such line. `blocked`: the page's own Content-Security-Policy stops
            it. `no_answer`: the app did not answer, so we could not look. `available`: not connected.
        reason (ContainerCampaignsAddonReasonType1 | ContainerCampaignsAddonReasonType2Type1 |
            ContainerCampaignsAddonReasonType3Type1 | None): Why this call could not change the app's code; null when it
            could.
        source (ContainerCampaignsAddonSourceType1 | ContainerCampaignsAddonSourceType2Type1 |
            ContainerCampaignsAddonSourceType3Type1 | None): Where the app's code is; null when it has none.
        snippet_html (None | str): The line to paste before `</body>` by hand; null while not connected.
        connector_id (None | UUID):
        signup_form_id (None | UUID):
        list_id (None | UUID):
        leads_count (int):
        last_lead_at (datetime.datetime | None):
    """

    state: ContainerCampaignsAddonState
    reason: (
        ContainerCampaignsAddonReasonType1
        | ContainerCampaignsAddonReasonType2Type1
        | ContainerCampaignsAddonReasonType3Type1
        | None
    )
    source: (
        ContainerCampaignsAddonSourceType1
        | ContainerCampaignsAddonSourceType2Type1
        | ContainerCampaignsAddonSourceType3Type1
        | None
    )
    snippet_html: None | str
    connector_id: None | UUID
    signup_form_id: None | UUID
    list_id: None | UUID
    leads_count: int
    last_lead_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        reason: None | str
        if isinstance(self.reason, ContainerCampaignsAddonReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ContainerCampaignsAddonReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ContainerCampaignsAddonReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        source: None | str
        if isinstance(self.source, ContainerCampaignsAddonSourceType1):
            source = self.source.value
        elif isinstance(self.source, ContainerCampaignsAddonSourceType2Type1):
            source = self.source.value
        elif isinstance(self.source, ContainerCampaignsAddonSourceType3Type1):
            source = self.source.value
        else:
            source = self.source

        snippet_html: None | str
        snippet_html = self.snippet_html

        connector_id: None | str
        if isinstance(self.connector_id, UUID):
            connector_id = str(self.connector_id)
        else:
            connector_id = self.connector_id

        signup_form_id: None | str
        if isinstance(self.signup_form_id, UUID):
            signup_form_id = str(self.signup_form_id)
        else:
            signup_form_id = self.signup_form_id

        list_id: None | str
        if isinstance(self.list_id, UUID):
            list_id = str(self.list_id)
        else:
            list_id = self.list_id

        leads_count = self.leads_count

        last_lead_at: None | str
        if isinstance(self.last_lead_at, datetime.datetime):
            last_lead_at = self.last_lead_at.isoformat()
        else:
            last_lead_at = self.last_lead_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "reason": reason,
                "source": source,
                "snippet_html": snippet_html,
                "connector_id": connector_id,
                "signup_form_id": signup_form_id,
                "list_id": list_id,
                "leads_count": leads_count,
                "last_lead_at": last_lead_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ContainerCampaignsAddonState(d.pop("state"))

        def _parse_reason(
            data: object,
        ) -> (
            ContainerCampaignsAddonReasonType1
            | ContainerCampaignsAddonReasonType2Type1
            | ContainerCampaignsAddonReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ContainerCampaignsAddonReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ContainerCampaignsAddonReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ContainerCampaignsAddonReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ContainerCampaignsAddonReasonType1
                | ContainerCampaignsAddonReasonType2Type1
                | ContainerCampaignsAddonReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        def _parse_source(
            data: object,
        ) -> (
            ContainerCampaignsAddonSourceType1
            | ContainerCampaignsAddonSourceType2Type1
            | ContainerCampaignsAddonSourceType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_type_1 = ContainerCampaignsAddonSourceType1(data)

                return source_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_type_2_type_1 = ContainerCampaignsAddonSourceType2Type1(data)

                return source_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_type_3_type_1 = ContainerCampaignsAddonSourceType3Type1(data)

                return source_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ContainerCampaignsAddonSourceType1
                | ContainerCampaignsAddonSourceType2Type1
                | ContainerCampaignsAddonSourceType3Type1
                | None,
                data,
            )

        source = _parse_source(d.pop("source"))

        def _parse_snippet_html(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        snippet_html = _parse_snippet_html(d.pop("snippet_html"))

        def _parse_connector_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connector_id_type_0 = UUID(data)

                return connector_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        connector_id = _parse_connector_id(d.pop("connector_id"))

        def _parse_signup_form_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                signup_form_id_type_0 = UUID(data)

                return signup_form_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        signup_form_id = _parse_signup_form_id(d.pop("signup_form_id"))

        def _parse_list_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                list_id_type_0 = UUID(data)

                return list_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        list_id = _parse_list_id(d.pop("list_id"))

        leads_count = d.pop("leads_count")

        def _parse_last_lead_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_lead_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_lead_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_lead_at = _parse_last_lead_at(d.pop("last_lead_at"))

        container_campaigns_addon = cls(
            state=state,
            reason=reason,
            source=source,
            snippet_html=snippet_html,
            connector_id=connector_id,
            signup_form_id=signup_form_id,
            list_id=list_id,
            leads_count=leads_count,
            last_lead_at=last_lead_at,
        )

        container_campaigns_addon.additional_properties = d
        return container_campaigns_addon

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
