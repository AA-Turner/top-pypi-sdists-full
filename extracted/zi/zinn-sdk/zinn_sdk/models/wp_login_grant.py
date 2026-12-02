from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WpLoginGrant")


@_attrs_define
class WpLoginGrant:
    """
    Attributes:
        url (str): The site URL carrying the token — send the customer's browser here to complete one-click login,
            unchanged. The token is single-use and short-lived. When the site's plugin has the hand-off page (zinn-footprint
            1.6.0+) the token is in the URL fragment (`/index.php?rest_route=/zinn-sso/v1/handoff#token=…`), which a browser
            never sends to the server, so it reaches no access log; otherwise it is in the query string
            (`/index.php?rest_route=/zinn-sso/v1/login&token=…`). The path is always WordPress's front controller
            `/index.php`, never `/`, which a static `index.html` on the site could answer.
        token (str): The signed SSO token (also embedded in `url`). Never put it in a query string yourself — follow
            `url` as given.
        wp_username (str): The target WordPress user ("" = the site's primary administrator).
        expires_at (datetime.datetime): When the token expires (UTC).
    """

    url: str
    token: str
    wp_username: str
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        token = self.token

        wp_username = self.wp_username

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "token": token,
                "wp_username": wp_username,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        token = d.pop("token")

        wp_username = d.pop("wp_username")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        wp_login_grant = cls(
            url=url,
            token=token,
            wp_username=wp_username,
            expires_at=expires_at,
        )

        wp_login_grant.additional_properties = d
        return wp_login_grant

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
