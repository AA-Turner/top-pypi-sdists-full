from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingConnectorWithSecret")


@_attrs_define
class EmailMarketingConnectorWithSecret:
    """
    Attributes:
        id (UUID):
        name (str):
        snippet_html (str): The one script tag to paste just before the closing body tag on any website (white-label
            host aware).
        leads_url (str): Where a server posts a lead (Bearer secret, Idempotency-Key).
        allowed_hosts (list[str]):
        public_key (str): The snippet key (zcp_...); not a secret.
        secret_hint (str): The secret's last four characters.
        signup_form_id (None | UUID):
        enabled (bool):
        leads_count (int):
        last_lead_at (datetime.datetime | None):
        created_at (datetime.datetime):
        secret (str): zcs_...; shown only now. Send it as a Bearer token.
    """

    id: UUID
    name: str
    snippet_html: str
    leads_url: str
    allowed_hosts: list[str]
    public_key: str
    secret_hint: str
    signup_form_id: None | UUID
    enabled: bool
    leads_count: int
    last_lead_at: datetime.datetime | None
    created_at: datetime.datetime
    secret: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        snippet_html = self.snippet_html

        leads_url = self.leads_url

        allowed_hosts = self.allowed_hosts

        public_key = self.public_key

        secret_hint = self.secret_hint

        signup_form_id: None | str
        if isinstance(self.signup_form_id, UUID):
            signup_form_id = str(self.signup_form_id)
        else:
            signup_form_id = self.signup_form_id

        enabled = self.enabled

        leads_count = self.leads_count

        last_lead_at: None | str
        if isinstance(self.last_lead_at, datetime.datetime):
            last_lead_at = self.last_lead_at.isoformat()
        else:
            last_lead_at = self.last_lead_at

        created_at = self.created_at.isoformat()

        secret = self.secret

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "snippet_html": snippet_html,
                "leads_url": leads_url,
                "allowed_hosts": allowed_hosts,
                "public_key": public_key,
                "secret_hint": secret_hint,
                "signup_form_id": signup_form_id,
                "enabled": enabled,
                "leads_count": leads_count,
                "last_lead_at": last_lead_at,
                "created_at": created_at,
                "secret": secret,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        snippet_html = d.pop("snippet_html")

        leads_url = d.pop("leads_url")

        allowed_hosts = cast(list[str], d.pop("allowed_hosts"))

        public_key = d.pop("public_key")

        secret_hint = d.pop("secret_hint")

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

        enabled = d.pop("enabled")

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

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        secret = d.pop("secret")

        email_marketing_connector_with_secret = cls(
            id=id,
            name=name,
            snippet_html=snippet_html,
            leads_url=leads_url,
            allowed_hosts=allowed_hosts,
            public_key=public_key,
            secret_hint=secret_hint,
            signup_form_id=signup_form_id,
            enabled=enabled,
            leads_count=leads_count,
            last_lead_at=last_lead_at,
            created_at=created_at,
            secret=secret,
        )

        email_marketing_connector_with_secret.additional_properties = d
        return email_marketing_connector_with_secret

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
