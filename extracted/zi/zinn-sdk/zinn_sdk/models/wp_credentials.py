from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WpCredentials")


@_attrs_define
class WpCredentials:
    """The WordPress administrator login for a site. Every site used to share the username `zinn_admin` and the password
    was shown nowhere at all, so a customer could not sign in to the WordPress they had just bought.

    The username, e-mail and the password's validity are re-read from the site itself on every request, because
    `wp_users` is a row the customer can edit directly and used to move underneath us silently — the platform went on
    displaying the credentials it *used to* be, with `can_reveal: true`, and the customer copied a password that could
    not open their site.

        Attributes:
            site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            username (str): This site's own admin username, re-read from the site's `wp_users` row on every request. A
                customer who renames the account in phpMyAdmin, wp-admin or wp-cli sees the new name here. Sites created before
                per-site usernames existed still report the shared legacy name, because that is what is on their server.
            email (str): `wp_users.user_email` on the site itself — where a WordPress password reset would actually go.
                Empty until the platform has managed to read one.
            password (str): The current password, or empty when it cannot be shown — see `can_reveal`. It is derived from a
                platform key and the site's rotation epoch, never stored, so there is no per-site secret at rest.
            can_reveal (bool): False when the customer set their own password (nothing of ours to show) or the environment
                has no signing key. Rotating makes it true again.
            is_custom (bool): The password in use was set by the customer through this app, so there is nothing of ours to
                show. Distinct from `changed_outside_app`.
            changed_outside_app (bool): Proven: the password the platform holds no longer opens the site, so it was changed
                outside of the Zinn Digital® Hosting App — phpMyAdmin, wp-admin or wp-cli. WordPress stores `user_pass` as a
                one-way hash, so the new password cannot be read back by anyone; what is decidable is whether ours still works,
                and this says it does not. Rotating sets a fresh one and clears this.
                Never inferred from `can_reveal: false`, which is also false when the environment has no signing key — that is
                the platform's problem, not the customer's, and the two need different sentences on screen.
            checked_at (datetime.datetime | None): When the platform last managed to LOOK at the site's admin row. Null
                means never.
            verified_at (datetime.datetime | None): When the platform last PROVED these credentials are the live ones. Null
                means never. Deliberately separate from `checked_at`: "we have not been able to reach this site for a week" and
                "verified a week ago" are different facts, and a surface showing only one of them lets the reassuring reading
                stand.
            login_url (str): Where to sign in.
    """

    site_id: UUID
    username: str
    email: str
    password: str
    can_reveal: bool
    is_custom: bool
    changed_outside_app: bool
    checked_at: datetime.datetime | None
    verified_at: datetime.datetime | None
    login_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        username = self.username

        email = self.email

        password = self.password

        can_reveal = self.can_reveal

        is_custom = self.is_custom

        changed_outside_app = self.changed_outside_app

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        login_url = self.login_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "username": username,
                "email": email,
                "password": password,
                "can_reveal": can_reveal,
                "is_custom": is_custom,
                "changed_outside_app": changed_outside_app,
                "checked_at": checked_at,
                "verified_at": verified_at,
                "login_url": login_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        username = d.pop("username")

        email = d.pop("email")

        password = d.pop("password")

        can_reveal = d.pop("can_reveal")

        is_custom = d.pop("is_custom")

        changed_outside_app = d.pop("changed_outside_app")

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        login_url = d.pop("login_url")

        wp_credentials = cls(
            site_id=site_id,
            username=username,
            email=email,
            password=password,
            can_reveal=can_reveal,
            is_custom=is_custom,
            changed_outside_app=changed_outside_app,
            checked_at=checked_at,
            verified_at=verified_at,
            login_url=login_url,
        )

        wp_credentials.additional_properties = d
        return wp_credentials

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
