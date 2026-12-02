from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_invite_role import AgencyBoardInviteRole
from ..models.shared_board_status import SharedBoardStatus

if TYPE_CHECKING:
    from ..models.shared_agency_board_detail import SharedAgencyBoardDetail
    from ..models.shared_board_sign_in import SharedBoardSignIn


T = TypeVar("T", bound="SharedBoard")


@_attrs_define
class SharedBoard:
    """
    Attributes:
        status (SharedBoardStatus):
        role (AgencyBoardInviteRole): What a share link grants. `viewer` is **link-only**: it creates no board seat and
            no organisation membership, because it grants no identity — it is read-through-the-token, which is what lets
            somebody open a pasted link with no account. The other three seat the person on the board and therefore require
            them to sign in.
        requires_account (bool): Whether the visitor must sign in before they can do anything. `false` for a `viewer`
            link — they can read this board with no Zinn® account at all.
        shared_by (str): The **brand** whose board this is, resolved by walking up the organisation tree — so a
            reseller's client is told the reseller's name, not the client org's and not ours.
        sign_in (SharedBoardSignIn): Where this board's visitors sign in, and under whose name.

            ⛔⛔ Computed by the engine from the board, because nothing downstream knows whose board it is: the dashboard
            reads one hardcoded OIDC authority and a marketing page has no organisation at all, so a landing page resolving
            its own sign-in link would resolve **ours** — sending a reseller's client to a stranger's login on the one
            journey the reseller white-labelled.
        board (SharedAgencyBoardDetail):
    """

    status: SharedBoardStatus
    role: AgencyBoardInviteRole
    requires_account: bool
    shared_by: str
    sign_in: SharedBoardSignIn
    board: SharedAgencyBoardDetail
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        role = self.role.value

        requires_account = self.requires_account

        shared_by = self.shared_by

        sign_in = self.sign_in.to_dict()

        board = self.board.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "role": role,
                "requires_account": requires_account,
                "shared_by": shared_by,
                "sign_in": sign_in,
                "board": board,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.shared_agency_board_detail import SharedAgencyBoardDetail  # noqa: PLC0415
        from ..models.shared_board_sign_in import SharedBoardSignIn  # noqa: PLC0415

        d = dict(src_dict)
        status = SharedBoardStatus(d.pop("status"))

        role = AgencyBoardInviteRole(d.pop("role"))

        requires_account = d.pop("requires_account")

        shared_by = d.pop("shared_by")

        sign_in = SharedBoardSignIn.from_dict(d.pop("sign_in"))

        board = SharedAgencyBoardDetail.from_dict(d.pop("board"))

        shared_board = cls(
            status=status,
            role=role,
            requires_account=requires_account,
            shared_by=shared_by,
            sign_in=sign_in,
            board=board,
        )

        shared_board.additional_properties = d
        return shared_board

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
