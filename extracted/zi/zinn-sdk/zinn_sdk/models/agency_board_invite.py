from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_invite_role import AgencyBoardInviteRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardInvite")


@_attrs_define
class AgencyBoardInvite:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        role (AgencyBoardInviteRole): What a share link grants. `viewer` is **link-only**: it creates no board seat and
            no organisation membership, because it grants no identity — it is read-through-the-token, which is what lets
            somebody open a pasted link with no account. The other three seat the person on the board and therefore require
            them to sign in.
        token_prefix (str): The first few characters, so a manager with three links open can tell them apart. Far too
            short to shorten the search space of the secret part.
        expires_at (datetime.datetime): When the link stops admitting **new** people. ⛔ Expiry does not evict anybody
            who already joined — a colleague who joined in March must not lose the board in April because the string
            somebody pasted has aged out. Revocation is the remedy for a link that went astray, and that one does cascade.
            There is deliberately no "never expires" option; the ceiling is 90 days.
        uses (int): Seats created through this link. A repeat visit by somebody already on the board does **not** count,
            so a client who bookmarks the link cannot exhaust it.
        created_at (datetime.datetime):
        is_live (bool): Whether the link may admit somebody new right now — not revoked, not expired, not exhausted.
            Computed, so a caller never has to re-implement all three conditions.
        token (str | Unset): The full link token. ⛔ **Present on the create response and NOWHERE ELSE.** Only its
            SHA-256 digest is stored, so nothing can re-derive it — a screen that needs it must keep it from this response,
            which is why the UI offers *copy* and not *show*.
        label (str | Unset): A note the manager typed. Never shown to the recipient.
        member_org_id (None | Unset | UUID): The organisation a seat from this link belongs to. `null` for `viewer`,
            which seats nobody.
        max_uses (int | None | Unset): `null` is unlimited. `1` makes the link single-use.
        revoked_at (datetime.datetime | None | Unset):
        last_used_at (datetime.datetime | None | Unset):
    """

    id: UUID
    board_id: UUID
    role: AgencyBoardInviteRole
    token_prefix: str
    expires_at: datetime.datetime
    uses: int
    created_at: datetime.datetime
    is_live: bool
    token: str | Unset = UNSET
    label: str | Unset = UNSET
    member_org_id: None | Unset | UUID = UNSET
    max_uses: int | None | Unset = UNSET
    revoked_at: datetime.datetime | None | Unset = UNSET
    last_used_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        role = self.role.value

        token_prefix = self.token_prefix

        expires_at = self.expires_at.isoformat()

        uses = self.uses

        created_at = self.created_at.isoformat()

        is_live = self.is_live

        token = self.token

        label = self.label

        member_org_id: None | str | Unset
        if isinstance(self.member_org_id, Unset):
            member_org_id = UNSET
        elif isinstance(self.member_org_id, UUID):
            member_org_id = str(self.member_org_id)
        else:
            member_org_id = self.member_org_id

        max_uses: int | None | Unset
        if isinstance(self.max_uses, Unset):
            max_uses = UNSET
        else:
            max_uses = self.max_uses

        revoked_at: None | str | Unset
        if isinstance(self.revoked_at, Unset):
            revoked_at = UNSET
        elif isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        last_used_at: None | str | Unset
        if isinstance(self.last_used_at, Unset):
            last_used_at = UNSET
        elif isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "role": role,
                "token_prefix": token_prefix,
                "expires_at": expires_at,
                "uses": uses,
                "created_at": created_at,
                "is_live": is_live,
            }
        )
        if token is not UNSET:
            field_dict["token"] = token
        if label is not UNSET:
            field_dict["label"] = label
        if member_org_id is not UNSET:
            field_dict["member_org_id"] = member_org_id
        if max_uses is not UNSET:
            field_dict["max_uses"] = max_uses
        if revoked_at is not UNSET:
            field_dict["revoked_at"] = revoked_at
        if last_used_at is not UNSET:
            field_dict["last_used_at"] = last_used_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        role = AgencyBoardInviteRole(d.pop("role"))

        token_prefix = d.pop("token_prefix")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        uses = d.pop("uses")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        is_live = d.pop("is_live")

        token = d.pop("token", UNSET)

        label = d.pop("label", UNSET)

        def _parse_member_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                member_org_id_type_0 = UUID(data)

                return member_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        member_org_id = _parse_member_org_id(d.pop("member_org_id", UNSET))

        def _parse_max_uses(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_uses = _parse_max_uses(d.pop("max_uses", UNSET))

        def _parse_revoked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at", UNSET))

        def _parse_last_used_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at", UNSET))

        agency_board_invite = cls(
            id=id,
            board_id=board_id,
            role=role,
            token_prefix=token_prefix,
            expires_at=expires_at,
            uses=uses,
            created_at=created_at,
            is_live=is_live,
            token=token,
            label=label,
            member_org_id=member_org_id,
            max_uses=max_uses,
            revoked_at=revoked_at,
            last_used_at=last_used_at,
        )

        agency_board_invite.additional_properties = d
        return agency_board_invite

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
