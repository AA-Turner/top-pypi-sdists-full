from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_provider_code import PaymentProviderCode
from ..models.payment_provider_mode import PaymentProviderMode
from ..models.payment_provider_probe_status import PaymentProviderProbeStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.payment_provider_field import PaymentProviderField


T = TypeVar("T", bound="PaymentProvider")


@_attrs_define
class PaymentProvider:
    """One gateway — its catalogue, what is installed, and the last probe verdict.

    Attributes:
        code (PaymentProviderCode): A gateway the platform can be configured with (docs/36 §1).
        name (str):  Example: Stripe.
        summary (str): One line on what this gateway is for.
        mode (PaymentProviderMode): Which credential set. Both are stored per provider; exactly one is enabled, and that
            is the one that charges money.
        enabled (bool): Whether this credential set is the one the engine charges with.
        configured (bool): Whether anything has been stored at all.
        dashboard_url (str): Where the operator signs in to collect these values, for this mode.
        webhook_url (str): **An output.** The URL to paste into the provider, built from the host this request arrived
            on so it is by construction reachable. Example: https://api.zinndigital.com/v1/webhooks/stripe.
        webhook_events (list[str]): The events the engine acts on. Subscribing to fewer produces a gateway that charges
            and never settles.
        webhook_instructions (str): How to register the webhook, in the provider's own wording.
        fields (list[PaymentProviderField]):
        probe_status (PaymentProviderProbeStatus): The verdict of the last "Test connection" against the provider's API.
        probe_detail (str):
        probe_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    code: PaymentProviderCode
    name: str
    summary: str
    mode: PaymentProviderMode
    enabled: bool
    configured: bool
    dashboard_url: str
    webhook_url: str
    webhook_events: list[str]
    webhook_instructions: str
    fields: list[PaymentProviderField]
    probe_status: PaymentProviderProbeStatus
    probe_detail: str
    probe_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        name = self.name

        summary = self.summary

        mode = self.mode.value

        enabled = self.enabled

        configured = self.configured

        dashboard_url = self.dashboard_url

        webhook_url = self.webhook_url

        webhook_events = self.webhook_events

        webhook_instructions = self.webhook_instructions

        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        probe_status = self.probe_status.value

        probe_detail = self.probe_detail

        probe_at: None | str | Unset
        if isinstance(self.probe_at, Unset):
            probe_at = UNSET
        elif isinstance(self.probe_at, datetime.datetime):
            probe_at = self.probe_at.isoformat()
        else:
            probe_at = self.probe_at

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "summary": summary,
                "mode": mode,
                "enabled": enabled,
                "configured": configured,
                "dashboard_url": dashboard_url,
                "webhook_url": webhook_url,
                "webhook_events": webhook_events,
                "webhook_instructions": webhook_instructions,
                "fields": fields,
                "probe_status": probe_status,
                "probe_detail": probe_detail,
            }
        )
        if probe_at is not UNSET:
            field_dict["probe_at"] = probe_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.payment_provider_field import PaymentProviderField  # noqa: PLC0415

        d = dict(src_dict)
        code = PaymentProviderCode(d.pop("code"))

        name = d.pop("name")

        summary = d.pop("summary")

        mode = PaymentProviderMode(d.pop("mode"))

        enabled = d.pop("enabled")

        configured = d.pop("configured")

        dashboard_url = d.pop("dashboard_url")

        webhook_url = d.pop("webhook_url")

        webhook_events = cast(list[str], d.pop("webhook_events"))

        webhook_instructions = d.pop("webhook_instructions")

        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = PaymentProviderField.from_dict(fields_item_data)

            fields.append(fields_item)

        probe_status = PaymentProviderProbeStatus(d.pop("probe_status"))

        probe_detail = d.pop("probe_detail")

        def _parse_probe_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                probe_at_type_0 = datetime.datetime.fromisoformat(data)

                return probe_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        probe_at = _parse_probe_at(d.pop("probe_at", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        payment_provider = cls(
            code=code,
            name=name,
            summary=summary,
            mode=mode,
            enabled=enabled,
            configured=configured,
            dashboard_url=dashboard_url,
            webhook_url=webhook_url,
            webhook_events=webhook_events,
            webhook_instructions=webhook_instructions,
            fields=fields,
            probe_status=probe_status,
            probe_detail=probe_detail,
            probe_at=probe_at,
            updated_at=updated_at,
        )

        payment_provider.additional_properties = d
        return payment_provider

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
