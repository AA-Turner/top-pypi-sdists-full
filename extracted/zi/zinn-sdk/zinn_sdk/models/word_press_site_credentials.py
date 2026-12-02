from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.word_press_admin import WordPressAdmin


T = TypeVar("T", bound="WordPressSiteCredentials")


@_attrs_define
class WordPressSiteCredentials:
    """⛔⛔ **There is no `password` property and there cannot be one.** WordPress stores a hash, so no plaintext exists on
    our side or theirs. A customer copies the username from here; a password is *minted* by
    `rotateWordPressAdminPassword`.

        Attributes:
            admin_url (str):
            sso_available (bool): Whether this platform can mint a one-click login. Our own fleet writes the SSO signing key
                into `wp-config.php`; this platform has no shell, so it cannot — and a button offered there would mint a grant
                the site cannot honour.
            admins (list[WordPressAdmin]):
    """

    admin_url: str
    sso_available: bool
    admins: list[WordPressAdmin]

    def to_dict(self) -> dict[str, Any]:
        admin_url = self.admin_url

        sso_available = self.sso_available

        admins = []
        for admins_item_data in self.admins:
            admins_item = admins_item_data.to_dict()
            admins.append(admins_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "admin_url": admin_url,
                "sso_available": sso_available,
                "admins": admins,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_admin import WordPressAdmin  # noqa: PLC0415

        d = dict(src_dict)
        admin_url = d.pop("admin_url")

        sso_available = d.pop("sso_available")

        admins = []
        _admins = d.pop("admins")
        for admins_item_data in _admins:
            admins_item = WordPressAdmin.from_dict(admins_item_data)

            admins.append(admins_item)

        word_press_site_credentials = cls(
            admin_url=admin_url,
            sso_available=sso_available,
            admins=admins,
        )

        return word_press_site_credentials
