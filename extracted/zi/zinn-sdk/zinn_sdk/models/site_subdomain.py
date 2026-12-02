from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_subdomain_status import SiteSubdomainStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_subdomain_status_detail_refusal_type_0 import SiteSubdomainStatusDetailRefusalType0


T = TypeVar("T", bound="SiteSubdomain")


@_attrs_define
class SiteSubdomain:
    """One subdomain served by a site's hosting account — a name of its own, pointing at a folder of its own inside the
    same package.

        Attributes:
            name (str): The subdomain as the platform stored it. ⛔ Not necessarily what was requested — a vendor normalises
                it, and the client shows this value. Example: blog.example.com.
            document_root (str): The folder it serves. Relative to the package root on a resold package; an absolute path on
                our own fleet, where it is read back from the server's own configuration rather than from what we intended to
                write. Example: /public_html/blog.
            stack_type (str | Unset): What this subdomain runs, as the customer chose at creation. ⛔ **Empty on a resold
                package**, where the folder is the vendor's and there is no stack we chose — deliberately blank rather than a
                plausible default, because inventing a fact about a platform we do not build on is one a screen cannot recover
                from. Example: wordpress.
            status (SiteSubdomainStatus | Unset): Where the build has got to. `pending` while the record, the virtual host
                and the stack are being put in place; `active` once the name serves; `deleting` after a delete, when the slot
                has **already** been released and the name is still being withdrawn. ⛔ Empty on a resold package — the vendor
                performs the change inline, so there is no build to be part-way through. Example: active.
            status_detail (str | Unset): Why it failed, or a note about a build that partly succeeded — a sentence written
                for the customer. Empty on a healthy row.
            status_detail_refusal (None | SiteSubdomainStatusDetailRefusalType0 | Unset): The catalogue form of
                `status_detail` when the platform wrote it: a `refusal.*` `key` plus its `params`, so the dashboard renders the
                note in the reader's language. Null when `status_detail` is empty or is not a sentence the platform writes (a
                vendor's own text) — show `status_detail` as given then.
    """

    name: str
    document_root: str
    stack_type: str | Unset = UNSET
    status: SiteSubdomainStatus | Unset = UNSET
    status_detail: str | Unset = UNSET
    status_detail_refusal: None | SiteSubdomainStatusDetailRefusalType0 | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_subdomain_status_detail_refusal_type_0 import SiteSubdomainStatusDetailRefusalType0  # noqa: PLC0415

        name = self.name

        document_root = self.document_root

        stack_type = self.stack_type

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        status_detail = self.status_detail

        status_detail_refusal: dict[str, Any] | None | Unset
        if isinstance(self.status_detail_refusal, Unset):
            status_detail_refusal = UNSET
        elif isinstance(self.status_detail_refusal, SiteSubdomainStatusDetailRefusalType0):
            status_detail_refusal = self.status_detail_refusal.to_dict()
        else:
            status_detail_refusal = self.status_detail_refusal

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "document_root": document_root,
            }
        )
        if stack_type is not UNSET:
            field_dict["stack_type"] = stack_type
        if status is not UNSET:
            field_dict["status"] = status
        if status_detail is not UNSET:
            field_dict["status_detail"] = status_detail
        if status_detail_refusal is not UNSET:
            field_dict["status_detail_refusal"] = status_detail_refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_subdomain_status_detail_refusal_type_0 import SiteSubdomainStatusDetailRefusalType0  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        document_root = d.pop("document_root")

        stack_type = d.pop("stack_type", UNSET)

        _status = d.pop("status", UNSET)
        status: SiteSubdomainStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = SiteSubdomainStatus(_status)

        status_detail = d.pop("status_detail", UNSET)

        def _parse_status_detail_refusal(data: object) -> None | SiteSubdomainStatusDetailRefusalType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                status_detail_refusal_type_0 = SiteSubdomainStatusDetailRefusalType0.from_dict(data)

                return status_detail_refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteSubdomainStatusDetailRefusalType0 | Unset, data)

        status_detail_refusal = _parse_status_detail_refusal(d.pop("status_detail_refusal", UNSET))

        site_subdomain = cls(
            name=name,
            document_root=document_root,
            stack_type=stack_type,
            status=status,
            status_detail=status_detail,
            status_detail_refusal=status_detail_refusal,
        )

        return site_subdomain
