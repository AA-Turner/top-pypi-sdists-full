from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_auth_kind import GitHubAuthKind
from ..models.git_hub_notice_delivery import GitHubNoticeDelivery
from ..models.git_hub_sync_direction import GitHubSyncDirection
from ..models.git_hub_webhook_state import GitHubWebhookState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.git_hub_project_field import GitHubProjectField
    from ..models.git_hub_project_link_views_item import GitHubProjectLinkViewsItem
    from ..models.git_hub_project_notice import GitHubProjectNotice
    from ..models.git_hub_project_status_count import GitHubProjectStatusCount


T = TypeVar("T", bound="GitHubProjectLinkDetail")


@_attrs_define
class GitHubProjectLinkDetail:
    """
    Attributes:
        id (UUID | Unset):
        board_id (None | Unset | UUID):
        auth_kind (GitHubAuthKind | Unset): `app` is the Zinn® GitHub App installation — per-repository scope the
            customer chooses on GitHub's own screen, revocable by them in one click, belonging to their organisation rather
            than to whichever person minted a token. `pat` is a fine-grained personal access token, kept only because a
            customer whose organisation forbids app installs otherwise has no way in at all.
        installation_id (str | Unset): Public — it appears in the customer's own install URL — and showing it is what
            lets them confirm on GitHub that they are looking at the right installation.
        has_stored_token (bool | Unset): Whether a token is held in Vault for this connection. The token itself is never
            returned.
        project_node_id (str | Unset):
        project_number (int | Unset):
        owner_login (str | Unset):
        owner_type (str | Unset):
        title (str | Unset):
        short_description (str | Unset):
        closed (bool | Unset):
        public (bool | Unset):
        direction (GitHubSyncDirection | Unset): `both` is the default (owner ruling, 2026-09-03: a new connection is
            read-write immediately). `pull` is the honest remedy when a push keeps being refused.
        notice_delivery (GitHubNoticeDelivery | Unset): Where a connection's overdue / gone-quiet / over-WIP notices are
            allowed to go. Both values raise the same notices and both render them on the board — the difference is
            delivery, never detection. `in_app` is the default: connecting a project must not mail anybody, because a busy
            project linked on a Monday can be a fortnight behind on twenty items, and twenty e-mails on the strength of *"I
            linked a board"* is how a customer turns notifications off altogether.
        views (list[GitHubProjectLinkViewsItem] | Unset): The project's saved views on GitHub, replaced whole on every
            read so a view deleted there disappears here rather than lingering as a link GitHub answers with a 404. Rendered
            as links built from the project number and the view number, which is the shape GitHub's own browsable URLs use.
        url (str | Unset):
        webhook_state (GitHubWebhookState | Unset): Whether GitHub pushes changes at us, and if not, whose move it is.
            **Three outcomes and not a boolean.** `automatic` — we created the organisation webhook. `manual` — GitHub would
            not let us (creating one needs `admin:org_hook`, which most customers do not grant), so the customer creates it
            and `GET .../webhook` hands them the URL and the secret; this is the commonest outcome and is an instruction,
            not an error. `failed` — we tried and GitHub answered something unexpected; the reason is on `last_error`.
            `pending` — nothing has tried yet. The reconciliation sweep covers a connection in **every** state, so this
            decides how fast a change appears and never whether it appears.
        last_synced_at (datetime.datetime | None | Unset): When a sync last SUCCEEDED. What the staleness alarm fires
            off.
        last_attempted_at (datetime.datetime | None | Unset): When a sync was last ATTEMPTED, stamped for every
            connection the sweep reaches before the result is read. Two columns rather than one: a cursor only a successful
            pass advanced would re-select a failing connection first on every fire for ever, and advancing the success
            column instead would silence the alarm.
        last_error (str | Unset):
        created_at (datetime.datetime | Unset):
        fields (list[GitHubProjectField] | Unset): The project's fields, with their single-select options and any work-
            in-progress limits set on them. Returned with the connection rather than fetched separately, because a board
            cannot lay out a single column without them and a second round trip before the first paint is a second chance to
            render an empty board.
        wip (list[GitHubProjectStatusCount] | Unset):
        notices (list[GitHubProjectNotice] | Unset):
    """

    id: UUID | Unset = UNSET
    board_id: None | Unset | UUID = UNSET
    auth_kind: GitHubAuthKind | Unset = UNSET
    installation_id: str | Unset = UNSET
    has_stored_token: bool | Unset = UNSET
    project_node_id: str | Unset = UNSET
    project_number: int | Unset = UNSET
    owner_login: str | Unset = UNSET
    owner_type: str | Unset = UNSET
    title: str | Unset = UNSET
    short_description: str | Unset = UNSET
    closed: bool | Unset = UNSET
    public: bool | Unset = UNSET
    direction: GitHubSyncDirection | Unset = UNSET
    notice_delivery: GitHubNoticeDelivery | Unset = UNSET
    views: list[GitHubProjectLinkViewsItem] | Unset = UNSET
    url: str | Unset = UNSET
    webhook_state: GitHubWebhookState | Unset = UNSET
    last_synced_at: datetime.datetime | None | Unset = UNSET
    last_attempted_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    fields: list[GitHubProjectField] | Unset = UNSET
    wip: list[GitHubProjectStatusCount] | Unset = UNSET
    notices: list[GitHubProjectNotice] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        board_id: None | str | Unset
        if isinstance(self.board_id, Unset):
            board_id = UNSET
        elif isinstance(self.board_id, UUID):
            board_id = str(self.board_id)
        else:
            board_id = self.board_id

        auth_kind: str | Unset = UNSET
        if not isinstance(self.auth_kind, Unset):
            auth_kind = self.auth_kind.value

        installation_id = self.installation_id

        has_stored_token = self.has_stored_token

        project_node_id = self.project_node_id

        project_number = self.project_number

        owner_login = self.owner_login

        owner_type = self.owner_type

        title = self.title

        short_description = self.short_description

        closed = self.closed

        public = self.public

        direction: str | Unset = UNSET
        if not isinstance(self.direction, Unset):
            direction = self.direction.value

        notice_delivery: str | Unset = UNSET
        if not isinstance(self.notice_delivery, Unset):
            notice_delivery = self.notice_delivery.value

        views: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.views, Unset):
            views = []
            for views_item_data in self.views:
                views_item = views_item_data.to_dict()
                views.append(views_item)

        url = self.url

        webhook_state: str | Unset = UNSET
        if not isinstance(self.webhook_state, Unset):
            webhook_state = self.webhook_state.value

        last_synced_at: None | str | Unset
        if isinstance(self.last_synced_at, Unset):
            last_synced_at = UNSET
        elif isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_attempted_at: None | str | Unset
        if isinstance(self.last_attempted_at, Unset):
            last_attempted_at = UNSET
        elif isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_error = self.last_error

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        wip: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.wip, Unset):
            wip = []
            for wip_item_data in self.wip:
                wip_item = wip_item_data.to_dict()
                wip.append(wip_item)

        notices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.notices, Unset):
            notices = []
            for notices_item_data in self.notices:
                notices_item = notices_item_data.to_dict()
                notices.append(notices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if board_id is not UNSET:
            field_dict["board_id"] = board_id
        if auth_kind is not UNSET:
            field_dict["auth_kind"] = auth_kind
        if installation_id is not UNSET:
            field_dict["installation_id"] = installation_id
        if has_stored_token is not UNSET:
            field_dict["has_stored_token"] = has_stored_token
        if project_node_id is not UNSET:
            field_dict["project_node_id"] = project_node_id
        if project_number is not UNSET:
            field_dict["project_number"] = project_number
        if owner_login is not UNSET:
            field_dict["owner_login"] = owner_login
        if owner_type is not UNSET:
            field_dict["owner_type"] = owner_type
        if title is not UNSET:
            field_dict["title"] = title
        if short_description is not UNSET:
            field_dict["short_description"] = short_description
        if closed is not UNSET:
            field_dict["closed"] = closed
        if public is not UNSET:
            field_dict["public"] = public
        if direction is not UNSET:
            field_dict["direction"] = direction
        if notice_delivery is not UNSET:
            field_dict["notice_delivery"] = notice_delivery
        if views is not UNSET:
            field_dict["views"] = views
        if url is not UNSET:
            field_dict["url"] = url
        if webhook_state is not UNSET:
            field_dict["webhook_state"] = webhook_state
        if last_synced_at is not UNSET:
            field_dict["last_synced_at"] = last_synced_at
        if last_attempted_at is not UNSET:
            field_dict["last_attempted_at"] = last_attempted_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if fields is not UNSET:
            field_dict["fields"] = fields
        if wip is not UNSET:
            field_dict["wip"] = wip
        if notices is not UNSET:
            field_dict["notices"] = notices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_project_field import GitHubProjectField  # noqa: PLC0415
        from ..models.git_hub_project_link_views_item import GitHubProjectLinkViewsItem  # noqa: PLC0415
        from ..models.git_hub_project_notice import GitHubProjectNotice  # noqa: PLC0415
        from ..models.git_hub_project_status_count import GitHubProjectStatusCount  # noqa: PLC0415

        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        def _parse_board_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_id_type_0 = UUID(data)

                return board_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        board_id = _parse_board_id(d.pop("board_id", UNSET))

        _auth_kind = d.pop("auth_kind", UNSET)
        auth_kind: GitHubAuthKind | Unset
        if isinstance(_auth_kind, Unset):
            auth_kind = UNSET
        else:
            auth_kind = GitHubAuthKind(_auth_kind)

        installation_id = d.pop("installation_id", UNSET)

        has_stored_token = d.pop("has_stored_token", UNSET)

        project_node_id = d.pop("project_node_id", UNSET)

        project_number = d.pop("project_number", UNSET)

        owner_login = d.pop("owner_login", UNSET)

        owner_type = d.pop("owner_type", UNSET)

        title = d.pop("title", UNSET)

        short_description = d.pop("short_description", UNSET)

        closed = d.pop("closed", UNSET)

        public = d.pop("public", UNSET)

        _direction = d.pop("direction", UNSET)
        direction: GitHubSyncDirection | Unset
        if isinstance(_direction, Unset):
            direction = UNSET
        else:
            direction = GitHubSyncDirection(_direction)

        _notice_delivery = d.pop("notice_delivery", UNSET)
        notice_delivery: GitHubNoticeDelivery | Unset
        if isinstance(_notice_delivery, Unset):
            notice_delivery = UNSET
        else:
            notice_delivery = GitHubNoticeDelivery(_notice_delivery)

        _views = d.pop("views", UNSET)
        views: list[GitHubProjectLinkViewsItem] | Unset = UNSET
        if _views is not UNSET:
            views = []
            for views_item_data in _views:
                views_item = GitHubProjectLinkViewsItem.from_dict(views_item_data)

                views.append(views_item)

        url = d.pop("url", UNSET)

        _webhook_state = d.pop("webhook_state", UNSET)
        webhook_state: GitHubWebhookState | Unset
        if isinstance(_webhook_state, Unset):
            webhook_state = UNSET
        else:
            webhook_state = GitHubWebhookState(_webhook_state)

        def _parse_last_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at", UNSET))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _fields = d.pop("fields", UNSET)
        fields: list[GitHubProjectField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = GitHubProjectField.from_dict(fields_item_data)

                fields.append(fields_item)

        _wip = d.pop("wip", UNSET)
        wip: list[GitHubProjectStatusCount] | Unset = UNSET
        if _wip is not UNSET:
            wip = []
            for wip_item_data in _wip:
                wip_item = GitHubProjectStatusCount.from_dict(wip_item_data)

                wip.append(wip_item)

        _notices = d.pop("notices", UNSET)
        notices: list[GitHubProjectNotice] | Unset = UNSET
        if _notices is not UNSET:
            notices = []
            for notices_item_data in _notices:
                notices_item = GitHubProjectNotice.from_dict(notices_item_data)

                notices.append(notices_item)

        git_hub_project_link_detail = cls(
            id=id,
            board_id=board_id,
            auth_kind=auth_kind,
            installation_id=installation_id,
            has_stored_token=has_stored_token,
            project_node_id=project_node_id,
            project_number=project_number,
            owner_login=owner_login,
            owner_type=owner_type,
            title=title,
            short_description=short_description,
            closed=closed,
            public=public,
            direction=direction,
            notice_delivery=notice_delivery,
            views=views,
            url=url,
            webhook_state=webhook_state,
            last_synced_at=last_synced_at,
            last_attempted_at=last_attempted_at,
            last_error=last_error,
            created_at=created_at,
            fields=fields,
            wip=wip,
            notices=notices,
        )

        git_hub_project_link_detail.additional_properties = d
        return git_hub_project_link_detail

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
