from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_move_intake_approx_size import AiMoveIntakeApproxSize
from ..models.ai_move_intake_edge_choice import AiMoveIntakeEdgeChoice
from ..models.ai_move_intake_move_items_item import AiMoveIntakeMoveItemsItem
from ..models.ai_move_intake_platform import AiMoveIntakePlatform
from ..models.ai_move_intake_source_app import AiMoveIntakeSourceApp
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_move_access import AiMoveAccess


T = TypeVar("T", bound="AiMoveIntake")


@_attrs_define
class AiMoveIntake:
    """
    Attributes:
        target_domain (str): The domain being moved.
        platform (AiMoveIntakePlatform):
        source_urls (list[str]):
        access (AiMoveAccess): At least one of `ssh`, `panel`, `ftp`; `database` and `wp_admin` help the checks.
        consent (bool): Must be true: our AI may sign in to the old host and copy the site (read-only).
        site_id (None | Unset | UUID): Move into this site; omit to create one.
        replace_confirmation (str | Unset): With `site_id`: the chosen site's primary domain, typed back. Required when
            that site has ever served anything (its content is replaced; it is backed up first and can be restored for 30
            days). `422` `replace_not_confirmed` when it is missing, `replace_confirmation_mismatch` when it is not that
            site's domain. Ignored without `site_id`.
        product_line (str | Unset): The line a new site is created on.
        source_app (AiMoveIntakeSourceApp | Unset): P2b-092: the app the site runs, asked apart from its control panel
            (platform). Blank = not said.
        approx_size (AiMoveIntakeApproxSize | Unset):
        move_items (list[AiMoveIntakeMoveItemsItem] | Unset):
        cutover_window (str | Unset):
        timezone (str | Unset):
        contact_name (str | Unset):
        contact_email (str | Unset):
        notes (str | Unset):
        edge_choice (AiMoveIntakeEdgeChoice | Unset): The CDN the new site is created on: `auto` uses the account's own
            connected CDN if it has one, else ours. Footprint-Free lines ignore it (pool rules).
    """

    target_domain: str
    platform: AiMoveIntakePlatform
    source_urls: list[str]
    access: AiMoveAccess
    consent: bool
    site_id: None | Unset | UUID = UNSET
    replace_confirmation: str | Unset = UNSET
    product_line: str | Unset = UNSET
    source_app: AiMoveIntakeSourceApp | Unset = UNSET
    approx_size: AiMoveIntakeApproxSize | Unset = UNSET
    move_items: list[AiMoveIntakeMoveItemsItem] | Unset = UNSET
    cutover_window: str | Unset = UNSET
    timezone: str | Unset = UNSET
    contact_name: str | Unset = UNSET
    contact_email: str | Unset = UNSET
    notes: str | Unset = UNSET
    edge_choice: AiMoveIntakeEdgeChoice | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_domain = self.target_domain

        platform = self.platform.value

        source_urls = self.source_urls

        access = self.access.to_dict()

        consent = self.consent

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        replace_confirmation = self.replace_confirmation

        product_line = self.product_line

        source_app: str | Unset = UNSET
        if not isinstance(self.source_app, Unset):
            source_app = self.source_app.value

        approx_size: str | Unset = UNSET
        if not isinstance(self.approx_size, Unset):
            approx_size = self.approx_size.value

        move_items: list[str] | Unset = UNSET
        if not isinstance(self.move_items, Unset):
            move_items = []
            for move_items_item_data in self.move_items:
                move_items_item = move_items_item_data.value
                move_items.append(move_items_item)

        cutover_window = self.cutover_window

        timezone = self.timezone

        contact_name = self.contact_name

        contact_email = self.contact_email

        notes = self.notes

        edge_choice: str | Unset = UNSET
        if not isinstance(self.edge_choice, Unset):
            edge_choice = self.edge_choice.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_domain": target_domain,
                "platform": platform,
                "source_urls": source_urls,
                "access": access,
                "consent": consent,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if replace_confirmation is not UNSET:
            field_dict["replace_confirmation"] = replace_confirmation
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if source_app is not UNSET:
            field_dict["source_app"] = source_app
        if approx_size is not UNSET:
            field_dict["approx_size"] = approx_size
        if move_items is not UNSET:
            field_dict["move_items"] = move_items
        if cutover_window is not UNSET:
            field_dict["cutover_window"] = cutover_window
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email
        if notes is not UNSET:
            field_dict["notes"] = notes
        if edge_choice is not UNSET:
            field_dict["edge_choice"] = edge_choice

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_move_access import AiMoveAccess  # noqa: PLC0415

        d = dict(src_dict)
        target_domain = d.pop("target_domain")

        platform = AiMoveIntakePlatform(d.pop("platform"))

        source_urls = cast(list[str], d.pop("source_urls"))

        access = AiMoveAccess.from_dict(d.pop("access"))

        consent = d.pop("consent")

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        replace_confirmation = d.pop("replace_confirmation", UNSET)

        product_line = d.pop("product_line", UNSET)

        _source_app = d.pop("source_app", UNSET)
        source_app: AiMoveIntakeSourceApp | Unset
        if isinstance(_source_app, Unset):
            source_app = UNSET
        else:
            source_app = AiMoveIntakeSourceApp(_source_app)

        _approx_size = d.pop("approx_size", UNSET)
        approx_size: AiMoveIntakeApproxSize | Unset
        if isinstance(_approx_size, Unset):
            approx_size = UNSET
        else:
            approx_size = AiMoveIntakeApproxSize(_approx_size)

        _move_items = d.pop("move_items", UNSET)
        move_items: list[AiMoveIntakeMoveItemsItem] | Unset = UNSET
        if _move_items is not UNSET:
            move_items = []
            for move_items_item_data in _move_items:
                move_items_item = AiMoveIntakeMoveItemsItem(move_items_item_data)

                move_items.append(move_items_item)

        cutover_window = d.pop("cutover_window", UNSET)

        timezone = d.pop("timezone", UNSET)

        contact_name = d.pop("contact_name", UNSET)

        contact_email = d.pop("contact_email", UNSET)

        notes = d.pop("notes", UNSET)

        _edge_choice = d.pop("edge_choice", UNSET)
        edge_choice: AiMoveIntakeEdgeChoice | Unset
        if isinstance(_edge_choice, Unset):
            edge_choice = UNSET
        else:
            edge_choice = AiMoveIntakeEdgeChoice(_edge_choice)

        ai_move_intake = cls(
            target_domain=target_domain,
            platform=platform,
            source_urls=source_urls,
            access=access,
            consent=consent,
            site_id=site_id,
            replace_confirmation=replace_confirmation,
            product_line=product_line,
            source_app=source_app,
            approx_size=approx_size,
            move_items=move_items,
            cutover_window=cutover_window,
            timezone=timezone,
            contact_name=contact_name,
            contact_email=contact_email,
            notes=notes,
            edge_choice=edge_choice,
        )

        ai_move_intake.additional_properties = d
        return ai_move_intake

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
