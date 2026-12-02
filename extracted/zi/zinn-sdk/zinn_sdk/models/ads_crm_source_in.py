from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_crm_source_in_object_type import AdsCrmSourceInObjectType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_crm_source_in_field_map import AdsCrmSourceInFieldMap
    from ..models.ads_crm_stage_rule import AdsCrmStageRule


T = TypeVar("T", bound="AdsCrmSourceIn")


@_attrs_define
class AdsCrmSourceIn:
    """
    Attributes:
        name (str | Unset):
        enabled (bool | Unset):
        token (str | Unset):
        client_id (str | Unset):
        client_secret (str | Unset):
        instance (str | Unset):
        sandbox (bool | Unset):
        object_type (AdsCrmSourceInObjectType | Unset):
        sheet_gid (str | Unset):
        stage_map (list[AdsCrmStageRule] | Unset):
        field_map (AdsCrmSourceInFieldMap | Unset):
        currency (str | Unset):
        consent_attested (bool | Unset):
        consent_values (list[str] | Unset):
        min_call_seconds (int | Unset):
        call_action (str | Unset):
        call_value_minor (int | None | Unset):
    """

    name: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    token: str | Unset = UNSET
    client_id: str | Unset = UNSET
    client_secret: str | Unset = UNSET
    instance: str | Unset = UNSET
    sandbox: bool | Unset = UNSET
    object_type: AdsCrmSourceInObjectType | Unset = UNSET
    sheet_gid: str | Unset = UNSET
    stage_map: list[AdsCrmStageRule] | Unset = UNSET
    field_map: AdsCrmSourceInFieldMap | Unset = UNSET
    currency: str | Unset = UNSET
    consent_attested: bool | Unset = UNSET
    consent_values: list[str] | Unset = UNSET
    min_call_seconds: int | Unset = UNSET
    call_action: str | Unset = UNSET
    call_value_minor: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        enabled = self.enabled

        token = self.token

        client_id = self.client_id

        client_secret = self.client_secret

        instance = self.instance

        sandbox = self.sandbox

        object_type: str | Unset = UNSET
        if not isinstance(self.object_type, Unset):
            object_type = self.object_type.value

        sheet_gid = self.sheet_gid

        stage_map: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.stage_map, Unset):
            stage_map = []
            for stage_map_item_data in self.stage_map:
                stage_map_item = stage_map_item_data.to_dict()
                stage_map.append(stage_map_item)

        field_map: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_map, Unset):
            field_map = self.field_map.to_dict()

        currency = self.currency

        consent_attested = self.consent_attested

        consent_values: list[str] | Unset = UNSET
        if not isinstance(self.consent_values, Unset):
            consent_values = self.consent_values

        min_call_seconds = self.min_call_seconds

        call_action = self.call_action

        call_value_minor: int | None | Unset
        if isinstance(self.call_value_minor, Unset):
            call_value_minor = UNSET
        else:
            call_value_minor = self.call_value_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if token is not UNSET:
            field_dict["token"] = token
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if client_secret is not UNSET:
            field_dict["client_secret"] = client_secret
        if instance is not UNSET:
            field_dict["instance"] = instance
        if sandbox is not UNSET:
            field_dict["sandbox"] = sandbox
        if object_type is not UNSET:
            field_dict["object_type"] = object_type
        if sheet_gid is not UNSET:
            field_dict["sheet_gid"] = sheet_gid
        if stage_map is not UNSET:
            field_dict["stage_map"] = stage_map
        if field_map is not UNSET:
            field_dict["field_map"] = field_map
        if currency is not UNSET:
            field_dict["currency"] = currency
        if consent_attested is not UNSET:
            field_dict["consent_attested"] = consent_attested
        if consent_values is not UNSET:
            field_dict["consent_values"] = consent_values
        if min_call_seconds is not UNSET:
            field_dict["min_call_seconds"] = min_call_seconds
        if call_action is not UNSET:
            field_dict["call_action"] = call_action
        if call_value_minor is not UNSET:
            field_dict["call_value_minor"] = call_value_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_crm_source_in_field_map import AdsCrmSourceInFieldMap  # noqa: PLC0415
        from ..models.ads_crm_stage_rule import AdsCrmStageRule  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        enabled = d.pop("enabled", UNSET)

        token = d.pop("token", UNSET)

        client_id = d.pop("client_id", UNSET)

        client_secret = d.pop("client_secret", UNSET)

        instance = d.pop("instance", UNSET)

        sandbox = d.pop("sandbox", UNSET)

        _object_type = d.pop("object_type", UNSET)
        object_type: AdsCrmSourceInObjectType | Unset
        if isinstance(_object_type, Unset):
            object_type = UNSET
        else:
            object_type = AdsCrmSourceInObjectType(_object_type)

        sheet_gid = d.pop("sheet_gid", UNSET)

        _stage_map = d.pop("stage_map", UNSET)
        stage_map: list[AdsCrmStageRule] | Unset = UNSET
        if _stage_map is not UNSET:
            stage_map = []
            for stage_map_item_data in _stage_map:
                stage_map_item = AdsCrmStageRule.from_dict(stage_map_item_data)

                stage_map.append(stage_map_item)

        _field_map = d.pop("field_map", UNSET)
        field_map: AdsCrmSourceInFieldMap | Unset
        if isinstance(_field_map, Unset):
            field_map = UNSET
        else:
            field_map = AdsCrmSourceInFieldMap.from_dict(_field_map)

        currency = d.pop("currency", UNSET)

        consent_attested = d.pop("consent_attested", UNSET)

        consent_values = cast(list[str], d.pop("consent_values", UNSET))

        min_call_seconds = d.pop("min_call_seconds", UNSET)

        call_action = d.pop("call_action", UNSET)

        def _parse_call_value_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        call_value_minor = _parse_call_value_minor(d.pop("call_value_minor", UNSET))

        ads_crm_source_in = cls(
            name=name,
            enabled=enabled,
            token=token,
            client_id=client_id,
            client_secret=client_secret,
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
        )

        ads_crm_source_in.additional_properties = d
        return ads_crm_source_in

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
