from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ApplicationAccess")


@_attrs_define
class ApplicationAccess:
    """The sign-in details for the application installed on one site.

    Attributes:
        application (str):  Example: nextcloud.
        name (str):  Example: Nextcloud.
        login_url (str): The full URL to sign in at. Example: https://cloud.example.com/.
        username (str): The administrator account the installer created.
        can_reveal (bool): Whether `revealSiteApplicationPassword` would return a password. The password itself is never
            part of this object.
        is_custom (bool): The customer set their own password, so there is nothing of ours to show. The screen says so
            rather than offering a reveal that would produce a blank.
        can_sign_in (bool): One-click sign-in exists for this application (`signInSiteApplication`). False for an
            application with no proven sign-in adapter; the sign-in link and the audited password reveal remain the way in
            (§"One-click sign-in"). True for AbanteCart, Concrete CMS, Craft, Dolibarr, Drupal, Joomla, Magento, Matomo,
            Mautic, MediaWiki, MODX, Moodle, Nextcloud, OpenCart, osCommerce, osTicket, ownCloud, phpBB, Piwigo, PrestaShop,
            Silverstripe, SuiteCRM, TYPO3, Zenphoto, Strapi and Payload; false for Laravel, CakePHP, custom PHP,.NET and
            WHMCS.
        can_reset_password (bool): The administrator password can be reset from the panel
            (`resetSiteApplicationPassword`). True for Joomla, Drupal, Magento, PrestaShop and Nextcloud; false for every
            other application until its reset is proven live (§"Admin password reset").
        has_admin_screen (bool): False when the application has no administrator screen of its own: Laravel and CakePHP
            (framework skeletons),.NET and a bring-your-own root (the customer's own code). The card then says so instead of
            a login address, a username and a password that sign in to nothing. True for every other application.
        vendor_url (str | Unset):
    """

    application: str
    name: str
    login_url: str
    username: str
    can_reveal: bool
    is_custom: bool
    can_sign_in: bool
    can_reset_password: bool
    has_admin_screen: bool
    vendor_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        application = self.application

        name = self.name

        login_url = self.login_url

        username = self.username

        can_reveal = self.can_reveal

        is_custom = self.is_custom

        can_sign_in = self.can_sign_in

        can_reset_password = self.can_reset_password

        has_admin_screen = self.has_admin_screen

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
                "can_reset_password": can_reset_password,
                "has_admin_screen": has_admin_screen,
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

        can_reset_password = d.pop("can_reset_password")

        has_admin_screen = d.pop("has_admin_screen")

        vendor_url = d.pop("vendor_url", UNSET)

        application_access = cls(
            application=application,
            name=name,
            login_url=login_url,
            username=username,
            can_reveal=can_reveal,
            is_custom=is_custom,
            can_sign_in=can_sign_in,
            can_reset_password=can_reset_password,
            has_admin_screen=has_admin_screen,
            vendor_url=vendor_url,
        )

        return application_access
