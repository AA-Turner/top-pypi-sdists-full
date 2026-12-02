from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.link_edit_item_status import LinkEditItemStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="LinkEditItem")


@_attrs_define
class LinkEditItem:
    """One site's part of a bulk edit, and what actually happened to it.

    ⭐ `before_html` and `after_html` are on the wire because the operator has to be able to see **exactly** what was
    written to their site. An edit screen that reports "197 links changed" and cannot show you one of them is asking to
    be trusted rather than checked.

        Attributes:
            id (UUID):
            site_id (UUID):
            site_domain (str):
            before_html (str): The exact `<a>` tag that was on the site.
            after_html (str): The exact string that replaced it. For an `unlink` this is the tag's **inner HTML** — the
                image or the bold text stays, only the link goes.
            expected_posts (int): How many posts our index said carried this link.
            status (LinkEditItemStatus): `stale` — the link was no longer on the site, so nothing was changed; that is not a
                failure. `unsupported` — this host exposes no managed command (managed hosting), so the edit cannot be applied
                from here; also not a failure, and per item, because a mixed estate legitimately succeeds on some sites and
                cannot start on others.
            replacements (int | None | Unset): How many rows the site itself reported changing. **Null until the item has
                run** — `0` is a real and different answer, meaning the link was already gone.
            error (str | Unset): Operator-facing, and it says what to do next. Never a stack trace.
            applied_at (datetime.datetime | None | Unset):
    """

    id: UUID
    site_id: UUID
    site_domain: str
    before_html: str
    after_html: str
    expected_posts: int
    status: LinkEditItemStatus
    replacements: int | None | Unset = UNSET
    error: str | Unset = UNSET
    applied_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        site_domain = self.site_domain

        before_html = self.before_html

        after_html = self.after_html

        expected_posts = self.expected_posts

        status = self.status.value

        replacements: int | None | Unset
        if isinstance(self.replacements, Unset):
            replacements = UNSET
        else:
            replacements = self.replacements

        error = self.error

        applied_at: None | str | Unset
        if isinstance(self.applied_at, Unset):
            applied_at = UNSET
        elif isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "site_domain": site_domain,
                "before_html": before_html,
                "after_html": after_html,
                "expected_posts": expected_posts,
                "status": status,
            }
        )
        if replacements is not UNSET:
            field_dict["replacements"] = replacements
        if error is not UNSET:
            field_dict["error"] = error
        if applied_at is not UNSET:
            field_dict["applied_at"] = applied_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        before_html = d.pop("before_html")

        after_html = d.pop("after_html")

        expected_posts = d.pop("expected_posts")

        status = LinkEditItemStatus(d.pop("status"))

        def _parse_replacements(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        replacements = _parse_replacements(d.pop("replacements", UNSET))

        error = d.pop("error", UNSET)

        def _parse_applied_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        applied_at = _parse_applied_at(d.pop("applied_at", UNSET))

        link_edit_item = cls(
            id=id,
            site_id=site_id,
            site_domain=site_domain,
            before_html=before_html,
            after_html=after_html,
            expected_posts=expected_posts,
            status=status,
            replacements=replacements,
            error=error,
            applied_at=applied_at,
        )

        link_edit_item.additional_properties = d
        return link_edit_item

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
