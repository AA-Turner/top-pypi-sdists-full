from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_word_press_activity_entry_actor_kind import SiteWordPressActivityEntryActorKind

if TYPE_CHECKING:
    from ..models.site_word_press_activity_entry_detail import SiteWordPressActivityEntryDetail


T = TypeVar("T", bound="SiteWordPressActivityEntry")


@_attrs_define
class SiteWordPressActivityEntry:
    """One recorded change to a site's WordPress.

    Attributes:
        id (UUID): The audit row's identifier.
        at (datetime.datetime): When it happened.
        actor (str): `user:<id>`, `apikey:<id>`, `mcp:<id>` or a platform tag, carried verbatim from the audit trail
            (the client compares it with the signed-in user to say "You"). ⛔ Never shown to the customer as text:
            `actor_kind` and `actor_name` say who it was. Example: user:019fb8a6-0000-7000-8000-000000000000.
        actor_kind (SiteWordPressActivityEntryActorKind): Who made the change, as the card words it: a person, one of
            the account's API keys, the AI assistant (MCP), the scheduled automatic plugin update, or the platform. Example:
            person.
        actor_name (str): The person's name (or, when they set none, their sign-in address) when they are a member of
            the site's organisation; the API key's name; else empty. ⛔ Empty for anyone outside the organisation (support
            staff, a reseller), so the card says "a team member" and never names them. Resolved for the whole page in a
            fixed number of queries (P3-096). Example: Alex.
        action (str): A stable code — `theme.install`, `plugin.delete`, `user.role`, `cli.run`, `update-policy.set`, … ⛔
            Never a sentence: the client owns the wording, in every locale. Example: theme.install.
        detail (SiteWordPressActivityEntryDetail): What changed — the site's domain and the name of the affected
            component. ⛔ Never a password, console output or an uploaded archive.
    """

    id: UUID
    at: datetime.datetime
    actor: str
    actor_kind: SiteWordPressActivityEntryActorKind
    actor_name: str
    action: str
    detail: SiteWordPressActivityEntryDetail

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        at = self.at.isoformat()

        actor = self.actor

        actor_kind = self.actor_kind.value

        actor_name = self.actor_name

        action = self.action

        detail = self.detail.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "at": at,
                "actor": actor,
                "actor_kind": actor_kind,
                "actor_name": actor_name,
                "action": action,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_activity_entry_detail import SiteWordPressActivityEntryDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        actor = d.pop("actor")

        actor_kind = SiteWordPressActivityEntryActorKind(d.pop("actor_kind"))

        actor_name = d.pop("actor_name")

        action = d.pop("action")

        detail = SiteWordPressActivityEntryDetail.from_dict(d.pop("detail"))

        site_word_press_activity_entry = cls(
            id=id,
            at=at,
            actor=actor,
            actor_kind=actor_kind,
            actor_name=actor_name,
            action=action,
            detail=detail,
        )

        return site_word_press_activity_entry
