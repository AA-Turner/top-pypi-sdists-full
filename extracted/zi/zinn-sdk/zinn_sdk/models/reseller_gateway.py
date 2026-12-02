from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_gateway_field import ResellerGatewayField


T = TypeVar("T", bound="ResellerGateway")


@_attrs_define
class ResellerGateway:
    """
    Attributes:
        code (str):
        name (str):
        summary (str):
        dashboard_url (str):
        webhook_url (str): An OUTPUT — paste it into the provider. Built from the host the request arrived on, so it is
            reachable by construction.
        webhook_events (list[str]):
        webhook_instructions (str):
        inputs (list[ResellerGatewayField]):
        connected (bool):
        is_default (bool):
        connection_id (None | Unset | UUID):
        account_login (str | Unset):
        validated_at (datetime.datetime | None | Unset):
    """

    code: str
    name: str
    summary: str
    dashboard_url: str
    webhook_url: str
    webhook_events: list[str]
    webhook_instructions: str
    inputs: list[ResellerGatewayField]
    connected: bool
    is_default: bool
    connection_id: None | Unset | UUID = UNSET
    account_login: str | Unset = UNSET
    validated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        summary = self.summary

        dashboard_url = self.dashboard_url

        webhook_url = self.webhook_url

        webhook_events = self.webhook_events

        webhook_instructions = self.webhook_instructions

        inputs = []
        for inputs_item_data in self.inputs:
            inputs_item = inputs_item_data.to_dict()
            inputs.append(inputs_item)

        connected = self.connected

        is_default = self.is_default

        connection_id: None | str | Unset
        if isinstance(self.connection_id, Unset):
            connection_id = UNSET
        elif isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        account_login = self.account_login

        validated_at: None | str | Unset
        if isinstance(self.validated_at, Unset):
            validated_at = UNSET
        elif isinstance(self.validated_at, datetime.datetime):
            validated_at = self.validated_at.isoformat()
        else:
            validated_at = self.validated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "summary": summary,
                "dashboard_url": dashboard_url,
                "webhook_url": webhook_url,
                "webhook_events": webhook_events,
                "webhook_instructions": webhook_instructions,
                "inputs": inputs,
                "connected": connected,
                "is_default": is_default,
            }
        )
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if account_login is not UNSET:
            field_dict["account_login"] = account_login
        if validated_at is not UNSET:
            field_dict["validated_at"] = validated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_gateway_field import ResellerGatewayField  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        summary = d.pop("summary")

        dashboard_url = d.pop("dashboard_url")

        webhook_url = d.pop("webhook_url")

        webhook_events = cast(list[str], d.pop("webhook_events"))

        webhook_instructions = d.pop("webhook_instructions")

        inputs = []
        _inputs = d.pop("inputs")
        for inputs_item_data in _inputs:
            inputs_item = ResellerGatewayField.from_dict(inputs_item_data)

            inputs.append(inputs_item)

        connected = d.pop("connected")

        is_default = d.pop("is_default")

        def _parse_connection_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id", UNSET))

        account_login = d.pop("account_login", UNSET)

        def _parse_validated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                validated_at_type_0 = datetime.datetime.fromisoformat(data)

                return validated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        validated_at = _parse_validated_at(d.pop("validated_at", UNSET))

        reseller_gateway = cls(
            code=code,
            name=name,
            summary=summary,
            dashboard_url=dashboard_url,
            webhook_url=webhook_url,
            webhook_events=webhook_events,
            webhook_instructions=webhook_instructions,
            inputs=inputs,
            connected=connected,
            is_default=is_default,
            connection_id=connection_id,
            account_login=account_login,
            validated_at=validated_at,
        )

        reseller_gateway.additional_properties = d
        return reseller_gateway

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
