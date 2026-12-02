from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ApplicationAccess")


@_attrs_define
class ApplicationAccess:
    """The sign-in details for the application installed on one site (docs/139).

    Attributes:
        application (str):  Example: nextcloud.
        name (str):  Example: Nextcloud.
        login_url (str): The full URL to sign in at. Example: https://cloud.example.com/.
        username (str): The administrator account the installer created.
        can_reveal (bool): Whether `revealSiteApplicationPassword` would return a password. The password itself is never
            part of this object (docs/72 D52510).
        is_custom (bool): The customer set their own password, so there is nothing of ours to show. The screen says so
            rather than offering a reveal that would produce a blank.
        can_sign_in (bool): One-click sign-in exists for this application (`signInSiteApplication`). False for an
            application with no proven sign-in adapter; the sign-in link and the audited password reveal remain the way in
            (docs/139 §"One-click sign-in"). True for AbanteCart, Concrete CMS, Craft, Dolibarr, Drupal, Joomla, Matomo,
            Mautic, MediaWiki, MODX, Moodle, Nextcloud, OpenCart, osTicket, ownCloud, phpBB, Piwigo, PrestaShop,
            Silverstripe, SuiteCRM, TYPO3 and Zenphoto; false for Laravel, CakePHP, custom PHP, .NET, Strapi, Payload and
            WHMCS.
        vendor_url (str | Unset):
    """

    application: str
    name: str
    login_url: str
    username: str
    can_reveal: bool
    is_custom: bool
    can_sign_in: bool
    vendor_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        application = self.application

        name = self.name

        login_url = self.login_url

        username = self.username

        can_reveal = self.can_reveal

        is_custom = self.is_custom

        can_sign_in = self.can_sign_in

        vendor_url = self.vendor_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "application": application,
                "name": name,
                "login_url": login_url,
                "username": username,
                "can_reveal": can_reveal,
                "is_custom": is_custom,
                "can_sign_in": can_sign_in,
            }
        )
        if vendor_url is not UNSET:
            field_dict["vendor_url"] = vendor_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        application = d.pop("application")

        name = d.pop("name")

        login_url = d.pop("login_url")

        username = d.pop("username")

        can_reveal = d.pop("can_reveal")

        is_custom = d.pop("is_custom")

        can_sign_in = d.pop("can_sign_in")

        vendor_url = d.pop("vendor_url", UNSET)

        application_access = cls(
            application=application,
            name=name,
            login_url=login_url,
            username=username,
            can_reveal=can_reveal,
            is_custom=is_custom,
            can_sign_in=can_sign_in,
            vendor_url=vendor_url,
        )

        return application_access
