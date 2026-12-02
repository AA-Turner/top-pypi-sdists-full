from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.link_edit_action import LinkEditAction
from ..models.link_edit_status import LinkEditStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link_edit_item import LinkEditItem


T = TypeVar("T", bound="LinkEdit")


@_attrs_define
class LinkEdit:
    """A bulk edit across the customer's network: change where a target's links point, or remove them, everywhere or on
    chosen sites.

    ⭐ **Reversible by construction.** Every item stores the exact string it replaced and the exact string it wrote, so
    `undoLinkEdit` is an ordinary edit with the two the other way round. A "restore the previous content" undo would
    silently discard whatever the customer edited in the meantime, across every site at once.

        Attributes:
            id (UUID):
            target_host (str): The host as it read when the edit was made. Kept as a string as well as a key, because a
                rewrite can empty a target of its last link and an audit line reading "edited (deleted target)" is not an audit
                line.
            action (LinkEditAction):
            status (LinkEditStatus): `partial` is the honest answer when some sites succeeded and some did not, and it
                exists because the other two are lies in that case: an operator's next action depends entirely on whether the
                network is now consistent.
            expected_links (int): What the operator was told would change, **recorded when they confirmed it** rather than
                recomputed later. The whole value of a confirmation is that it can be held up against the outcome afterwards.
            expected_posts (int):
            expected_sites (int):
            created_at (datetime.datetime):
            target_id (None | Unset | UUID):
            new_href (str | Unset):
            new_text (str | Unset): New visible text. Empty means *keep whatever each link already says* — which is the
                common case, because one target's links carry many different anchors and flattening them all to one string is
                rarely what anybody wants.
            undo_of (None | Unset | UUID): The edit this one reverses, if any.
            undone_by (None | Unset | UUID): The edit that has already reversed this one. Present so the screen offers undo
                once — two undos of one edit put the original change back.
            finished_at (datetime.datetime | None | Unset):
            items (list[LinkEditItem] | Unset):
    """

    id: UUID
    target_host: str
    action: LinkEditAction
    status: LinkEditStatus
    expected_links: int
    expected_posts: int
    expected_sites: int
    created_at: datetime.datetime
    target_id: None | Unset | UUID = UNSET
    new_href: str | Unset = UNSET
    new_text: str | Unset = UNSET
    undo_of: None | Unset | UUID = UNSET
    undone_by: None | Unset | UUID = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    items: list[LinkEditItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        target_host = self.target_host

        action = self.action.value

        status = self.status.value

        expected_links = self.expected_links

        expected_posts = self.expected_posts

        expected_sites = self.expected_sites

        created_at = self.created_at.isoformat()

        target_id: None | str | Unset
        if isinstance(self.target_id, Unset):
            target_id = UNSET
        elif isinstance(self.target_id, UUID):
            target_id = str(self.target_id)
        else:
            target_id = self.target_id

        new_href = self.new_href

        new_text = self.new_text

        undo_of: None | str | Unset
        if isinstance(self.undo_of, Unset):
            undo_of = UNSET
        elif isinstance(self.undo_of, UUID):
            undo_of = str(self.undo_of)
        else:
            undo_of = self.undo_of

        undone_by: None | str | Unset
        if isinstance(self.undone_by, Unset):
            undone_by = UNSET
        elif isinstance(self.undone_by, UUID):
            undone_by = str(self.undone_by)
        else:
            undone_by = self.undone_by

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "target_host": target_host,
                "action": action,
                "status": status,
                "expected_links": expected_links,
                "expected_posts": expected_posts,
                "expected_sites": expected_sites,
                "created_at": created_at,
            }
        )
        if target_id is not UNSET:
            field_dict["target_id"] = target_id
        if new_href is not UNSET:
            field_dict["new_href"] = new_href
        if new_text is not UNSET:
            field_dict["new_text"] = new_text
        if undo_of is not UNSET:
            field_dict["undo_of"] = undo_of
        if undone_by is not UNSET:
            field_dict["undone_by"] = undone_by
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link_edit_item import LinkEditItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        target_host = d.pop("target_host")

        action = LinkEditAction(d.pop("action"))

        status = LinkEditStatus(d.pop("status"))

        expected_links = d.pop("expected_links")

        expected_posts = d.pop("expected_posts")

        expected_sites = d.pop("expected_sites")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_target_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_id_type_0 = UUID(data)

                return target_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        target_id = _parse_target_id(d.pop("target_id", UNSET))

        new_href = d.pop("new_href", UNSET)

        new_text = d.pop("new_text", UNSET)

        def _parse_undo_of(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_of_type_0 = UUID(data)

                return undo_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        undo_of = _parse_undo_of(d.pop("undo_of", UNSET))

        def _parse_undone_by(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_by_type_0 = UUID(data)

                return undone_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        undone_by = _parse_undone_by(d.pop("undone_by", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        _items = d.pop("items", UNSET)
        items: list[LinkEditItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = LinkEditItem.from_dict(items_item_data)

                items.append(items_item)

        link_edit = cls(
            id=id,
            target_host=target_host,
            action=action,
            status=status,
            expected_links=expected_links,
            expected_posts=expected_posts,
            expected_sites=expected_sites,
            created_at=created_at,
            target_id=target_id,
            new_href=new_href,
            new_text=new_text,
            undo_of=undo_of,
            undone_by=undone_by,
            finished_at=finished_at,
            items=items,
        )

        link_edit.additional_properties = d
        return link_edit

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
