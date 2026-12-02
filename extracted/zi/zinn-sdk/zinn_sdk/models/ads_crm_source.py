from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_crm_source_vendor import AdsCrmSourceVendor

if TYPE_CHECKING:
    from ..models.ads_crm_source_field_map import AdsCrmSourceFieldMap
    from ..models.ads_crm_stage_rule import AdsCrmStageRule
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsCrmSource")


@_attrs_define
class AdsCrmSource:
    """One CRM / sheet / call-log source feeding offline conversions (za-160). The credential is never returned.

    Attributes:
        id (UUID):
        connection_id (UUID):
        vendor (AdsCrmSourceVendor):
        name (str):
        enabled (bool):
        has_secret (bool):
        instance (str): Salesforce My Domain name, or the Google Sheet id.
        sandbox (bool):
        object_type (str): Salesforce: `Lead` or `Opportunity`.
        sheet_gid (str):
        stage_map (list[AdsCrmStageRule]):
        field_map (AdsCrmSourceFieldMap): Which CRM property / column holds each value (`gclid`, `msclkid`, `email`,
            `consent` …).
        currency (str):
        consent_attested (bool):
        consent_values (list[str]):
        min_call_seconds (int):
        call_action (str):
        call_value_minor (int | None):
        cursor_at (datetime.datetime | None):
        last_attempted_at (datetime.datetime | None):
        last_synced_at (datetime.datetime | None):
        last_failure (str):
        failure (None | VendorFailure):
        leads_read (int):
        outcomes_made (int):
        not_consented (int):
        unmapped (int):
        created_at (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    vendor: AdsCrmSourceVendor
    name: str
    enabled: bool
    has_secret: bool
    instance: str
    sandbox: bool
    object_type: str
    sheet_gid: str
    stage_map: list[AdsCrmStageRule]
    field_map: AdsCrmSourceFieldMap
    currency: str
    consent_attested: bool
    consent_values: list[str]
    min_call_seconds: int
    call_action: str
    call_value_minor: int | None
    cursor_at: datetime.datetime | None
    last_attempted_at: datetime.datetime | None
    last_synced_at: datetime.datetime | None
    last_failure: str
    failure: None | VendorFailure
    leads_read: int
    outcomes_made: int
    not_consented: int
    unmapped: int
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        id = str(self.id)

        connection_id = str(self.connection_id)

        vendor = self.vendor.value

        name = self.name

        enabled = self.enabled

        has_secret = self.has_secret

        instance = self.instance

        sandbox = self.sandbox

        object_type = self.object_type

        sheet_gid = self.sheet_gid

        stage_map = []
        for stage_map_item_data in self.stage_map:
            stage_map_item = stage_map_item_data.to_dict()
            stage_map.append(stage_map_item)

        field_map = self.field_map.to_dict()

        currency = self.currency

        consent_attested = self.consent_attested

        consent_values = self.consent_values

        min_call_seconds = self.min_call_seconds

        call_action = self.call_action

        call_value_minor: int | None
        call_value_minor = self.call_value_minor

        cursor_at: None | str
        if isinstance(self.cursor_at, datetime.datetime):
            cursor_at = self.cursor_at.isoformat()
        else:
            cursor_at = self.cursor_at

        last_attempted_at: None | str
        if isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_failure = self.last_failure

        failure: dict[str, Any] | None
        if isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        leads_read = self.leads_read

        outcomes_made = self.outcomes_made

        not_consented = self.not_consented

        unmapped = self.unmapped

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "vendor": vendor,
                "name": name,
                "enabled": enabled,
                "has_secret": has_secret,
                "instance": instance,
                "sandbox": sandbox,
                "object_type": object_type,
                "sheet_gid": sheet_gid,
                "stage_map": stage_map,
                "field_map": field_map,
                "currency": currency,
                "consent_attested": consent_attested,
                "consent_values": consent_values,
                "min_call_seconds": min_call_seconds,
                "call_action": call_action,
                "call_value_minor": call_value_minor,
                "cursor_at": cursor_at,
                "last_attempted_at": last_attempted_at,
                "last_synced_at": last_synced_at,
                "last_failure": last_failure,
                "failure": failure,
                "leads_read": leads_read,
                "outcomes_made": outcomes_made,
                "not_consented": not_consented,
                "unmapped": unmapped,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_crm_source_field_map import AdsCrmSourceFieldMap  # noqa: PLC0415
        from ..models.ads_crm_stage_rule import AdsCrmStageRule  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        vendor = AdsCrmSourceVendor(d.pop("vendor"))

        name = d.pop("name")

        enabled = d.pop("enabled")

        has_secret = d.pop("has_secret")

        instance = d.pop("instance")

        sandbox = d.pop("sandbox")

        object_type = d.pop("object_type")

        sheet_gid = d.pop("sheet_gid")

        stage_map = []
        _stage_map = d.pop("stage_map")
        for stage_map_item_data in _stage_map:
            stage_map_item = AdsCrmStageRule.from_dict(stage_map_item_data)

            stage_map.append(stage_map_item)

        field_map = AdsCrmSourceFieldMap.from_dict(d.pop("field_map"))

        currency = d.pop("currency")

        consent_attested = d.pop("consent_attested")

        consent_values = cast(list[str], d.pop("consent_values"))

        min_call_seconds = d.pop("min_call_seconds")

        call_action = d.pop("call_action")

        def _parse_call_value_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        call_value_minor = _parse_call_value_minor(d.pop("call_value_minor"))

        def _parse_cursor_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cursor_at_type_0 = datetime.datetime.fromisoformat(data)

                return cursor_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        cursor_at = _parse_cursor_at(d.pop("cursor_at"))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at"))

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

        last_failure = d.pop("last_failure")

        def _parse_failure(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = VendorFailure.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        failure = _parse_failure(d.pop("failure"))

        leads_read = d.pop("leads_read")

        outcomes_made = d.pop("outcomes_made")

        not_consented = d.pop("not_consented")

        unmapped = d.pop("unmapped")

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

        ads_crm_source = cls(
            id=id,
            connection_id=connection_id,
            vendor=vendor,
            name=name,
            enabled=enabled,
            has_secret=has_secret,
            instance=instance,
            sandbox=sandbox,
            object_type=object_type,
            sheet_gid=sheet_gid,
            stage_map=stage_map,
            field_map=field_map,
            currency=currency,
            consent_attested=consent_attested,
            consent_values=consent_values,
            min_call_seconds=min_call_seconds,
            call_action=call_action,
            call_value_minor=call_value_minor,
            cursor_at=cursor_at,
            last_attempted_at=last_attempted_at,
            last_synced_at=last_synced_at,
            last_failure=last_failure,
            failure=failure,
            leads_read=leads_read,
            outcomes_made=outcomes_made,
            not_consented=not_consented,
            unmapped=unmapped,
            created_at=created_at,
        )

        ads_crm_source.additional_properties = d
        return ads_crm_source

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
