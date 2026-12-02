from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_attachment_scan_state import AgencyBoardAttachmentScanState
from ..models.agency_board_visibility import AgencyBoardVisibility
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_actor import AgencyBoardActor


T = TypeVar("T", bound="AgencyBoardAttachment")


@_attrs_define
class AgencyBoardAttachment:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        filename (str):
        size_bytes (int):
        scan_state (AgencyBoardAttachmentScanState): Where an uploaded file is in the malware pipeline. ⛔ `clean` is the
            ONLY state the bytes are ever served in — `pending`, `infected` and `error` all refuse, including to the
            agency's own staff. An unscannable file is not a clean file.
        downloadable (bool): ⭐ Whether these bytes may be fetched right now. Computed from the scan state by the engine
            rather than derived by a caller — two copies of "may this leave the building" is how the second one ends up more
            permissive.
        content_type (str | Unset):
        visibility (AgencyBoardVisibility | Unset): Who may see this object. `internal` is always the default. A
            **card** reaches the client only when it is `client` **and its column is too** — an AND, not inheritance,
            because that is the only rule under which both of the obvious slips (dragging a shared card into an internal
            column; marking a column shared while it already holds internal cards) fail towards hiding.
        uploaded_by (AgencyBoardActor | None | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    card_id: UUID
    filename: str
    size_bytes: int
    scan_state: AgencyBoardAttachmentScanState
    downloadable: bool
    content_type: str | Unset = UNSET
    visibility: AgencyBoardVisibility | Unset = UNSET
    uploaded_by: AgencyBoardActor | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        id = str(self.id)

        card_id = str(self.card_id)

        filename = self.filename

        size_bytes = self.size_bytes

        scan_state = self.scan_state.value

        downloadable = self.downloadable

        content_type = self.content_type

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value

        uploaded_by: dict[str, Any] | None | Unset
        if isinstance(self.uploaded_by, Unset):
            uploaded_by = UNSET
        elif isinstance(self.uploaded_by, AgencyBoardActor):
            uploaded_by = self.uploaded_by.to_dict()
        else:
            uploaded_by = self.uploaded_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "card_id": card_id,
                "filename": filename,
                "size_bytes": size_bytes,
                "scan_state": scan_state,
                "downloadable": downloadable,
            }
        )
        if content_type is not UNSET:
            field_dict["content_type"] = content_type
        if visibility is not UNSET:
            field_dict["visibility"] = visibility
        if uploaded_by is not UNSET:
            field_dict["uploaded_by"] = uploaded_by
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        card_id = UUID(d.pop("card_id"))

        filename = d.pop("filename")

        size_bytes = d.pop("size_bytes")

        scan_state = AgencyBoardAttachmentScanState(d.pop("scan_state"))

        downloadable = d.pop("downloadable")

        content_type = d.pop("content_type", UNSET)

        _visibility = d.pop("visibility", UNSET)
        visibility: AgencyBoardVisibility | Unset
        if isinstance(_visibility, Unset):
            visibility = UNSET
        else:
            visibility = AgencyBoardVisibility(_visibility)

        def _parse_uploaded_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                uploaded_by_type_1 = AgencyBoardActor.from_dict(data)

                return uploaded_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        uploaded_by = _parse_uploaded_by(d.pop("uploaded_by", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        agency_board_attachment = cls(
            id=id,
            card_id=card_id,
            filename=filename,
            size_bytes=size_bytes,
            scan_state=scan_state,
            downloadable=downloadable,
            content_type=content_type,
            visibility=visibility,
            uploaded_by=uploaded_by,
            created_at=created_at,
        )

        agency_board_attachment.additional_properties = d
        return agency_board_attachment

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
