from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWebLogs")


@_attrs_define
class SiteWebLogs:
    """The tail of a site's access and error logs.

    ⛔ **The only response on this surface carrying another person's personal data.** `access` is a list of the
    customer's *visitors'* IP addresses, held under the customer's lawful basis and not ours. A client must not cache
    it, log it, or include it in an error report.

        Attributes:
            access (str): The tail of the access log, or `""` when the vendor published none.
            error (str): The tail of the error log, or `""` when the vendor published none. On a misconfigured application
                it can carry absolute paths and credentials in a stack trace.
            truncated (bool): Either stream was cut to its most recent bytes. Say so rather than implying the tail is the
                whole log.
            unreadable (bool): Neither log could be read. ⛔ Not the same as a site with no traffic, and must never render as
                two empty panes.
            access_available (bool): Whether the access log could be read. On our own servers the two logs are different
                files and one can be readable while the other is not, so `access: ""` with this `false` means "could not look",
                never "no traffic". Serves sites on our own servers as well as vendor-hosted ones since W43-54 (previously a
                `404`).
            error_available (bool): Whether the error log could be read — the same distinction, for `error`.
    """

    access: str
    error: str
    truncated: bool
    unreadable: bool
    access_available: bool
    error_available: bool

    def to_dict(self) -> dict[str, Any]:
        access = self.access

        error = self.error

        truncated = self.truncated

        unreadable = self.unreadable

        access_available = self.access_available

        error_available = self.error_available

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "access": access,
                "error": error,
                "truncated": truncated,
                "unreadable": unreadable,
                "access_available": access_available,
                "error_available": error_available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        access = d.pop("access")

        error = d.pop("error")

        truncated = d.pop("truncated")

        unreadable = d.pop("unreadable")

        access_available = d.pop("access_available")

        error_available = d.pop("error_available")

        site_web_logs = cls(
            access=access,
            error=error,
            truncated=truncated,
            unreadable=unreadable,
            access_available=access_available,
            error_available=error_available,
        )

        return site_web_logs
