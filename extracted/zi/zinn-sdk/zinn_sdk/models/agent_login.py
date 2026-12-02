from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_login_method import AgentLoginMethod

T = TypeVar("T", bound="AgentLogin")


@_attrs_define
class AgentLogin:
    """
    Attributes:
        method (AgentLoginMethod):
        url (str): The agent's public address.
        username (None | str): Set for `password` only.
        secret (None | str): The token (`token`) or password (`password`); null for `app_account` and `open`.
        open_url (str): Opens the app signed in where the app reads its token from a URL fragment (`token`: `url` +
            `/#token=…`); otherwise `url`. To open an agent signed in, use `openAgent`.
    """

    method: AgentLoginMethod
    url: str
    username: None | str
    secret: None | str
    open_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        method = self.method.value

        url = self.url

        username: None | str
        username = self.username

        secret: None | str
        secret = self.secret

        open_url = self.open_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "method": method,
                "url": url,
                "username": username,
                "secret": secret,
                "open_url": open_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        method = AgentLoginMethod(d.pop("method"))

        url = d.pop("url")

        def _parse_username(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        username = _parse_username(d.pop("username"))

        def _parse_secret(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        secret = _parse_secret(d.pop("secret"))

        open_url = d.pop("open_url")

        agent_login = cls(
            method=method,
            url=url,
            username=username,
            secret=secret,
            open_url=open_url,
        )

        agent_login.additional_properties = d
        return agent_login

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
