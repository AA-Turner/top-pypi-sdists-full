from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_ftp_user_list_credential import SiteFtpUserListCredential
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_ftp_user import SiteFtpUser
    from ..models.vendor_allowance import VendorAllowance


T = TypeVar("T", bound="SiteFtpUserList")


@_attrs_define
class SiteFtpUserList:
    """A site's FTP accounts, with the two facts a screen needs before it offers an "add" control: whether the plan
    includes the service at all, and whether the effective ceiling has room left.

        Attributes:
            data (list[SiteFtpUser]): The accounts on the package, the primary one first.
            credential (SiteFtpUserListCredential): How accounts on this site sign in, which decides the form a client shows
                before any account exists. `password`: a vendor package, and `createSiteFtpUser` takes a `password`.
                `public_key`: our own servers, which are key-only — `createSiteFtpUser` takes a `public_key` and refuses a
                password. `ssh`: our own servers on a plan that includes SSH, whose SSH keys already carry SFTP, so there is
                nothing to create here and `can_create` is false.
            host (str): The server an SFTP client connects to, on our own servers: the site's own hostname where one is in
                force and confirmed by public DNS for the server the site is on, otherwise the server's address. Empty on a
                vendor package, whose FTP host is the vendor's to publish. Example: worker-1.example.net.
            port (int | None): The port on `host`; null when `host` is empty. Example: 22.
            limit (VendorAllowance): The **effective** ceiling on one site service, after the vendor package's allowance and
                the quantity the customer actually bought have been reconciled: the lower of the two, with either side being
                unlimited yielding to the other. Distinct from `HostingAllowance`, which reports what the package advertises —
                this reports what the customer may use, and the two differ whenever a plan sells less than the package template
                happens to permit.
            permitted (bool): Whether the package type includes FTP at all. This is the flag behind *"your plan does not
                include this"*.
            can_create (bool): `permitted`, **and** the effective ceiling has room. This is the flag behind *"you have used
                all of them"*. Two fields rather than one because those are different sentences, and a single flag makes the
                screen say the wrong one.
            keys_max (int | None | Unset): How many keys the SFTP login may hold: the plan's `sftp_keys_max` entitlement
                (`sftp_keys_max_trial` on a trial). The card offers "Add another key" while the login holds fewer. Null where
                keys are not managed here. Example: 5.
    """

    data: list[SiteFtpUser]
    credential: SiteFtpUserListCredential
    host: str
    port: int | None
    limit: VendorAllowance
    permitted: bool
    can_create: bool
    keys_max: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        credential = self.credential.value

        host = self.host

        port: int | None
        port = self.port

        limit = self.limit.to_dict()

        permitted = self.permitted

        can_create = self.can_create

        keys_max: int | None | Unset
        if isinstance(self.keys_max, Unset):
            keys_max = UNSET
        else:
            keys_max = self.keys_max

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "credential": credential,
                "host": host,
                "port": port,
                "limit": limit,
                "permitted": permitted,
                "can_create": can_create,
            }
        )
        if keys_max is not UNSET:
            field_dict["keys_max"] = keys_max

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_ftp_user import SiteFtpUser  # noqa: PLC0415
        from ..models.vendor_allowance import VendorAllowance  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteFtpUser.from_dict(data_item_data)

            data.append(data_item)

        credential = SiteFtpUserListCredential(d.pop("credential"))

        host = d.pop("host")

        def _parse_port(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        port = _parse_port(d.pop("port"))

        limit = VendorAllowance.from_dict(d.pop("limit"))

        permitted = d.pop("permitted")

        can_create = d.pop("can_create")

        def _parse_keys_max(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        keys_max = _parse_keys_max(d.pop("keys_max", UNSET))

        site_ftp_user_list = cls(
            data=data,
            credential=credential,
            host=host,
            port=port,
            limit=limit,
            permitted=permitted,
            can_create=can_create,
            keys_max=keys_max,
        )

        return site_ftp_user_list
