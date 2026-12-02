from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_run_failure_reason import ContentRunFailureReason
from ..models.content_run_publish_policy import ContentRunPublishPolicy
from ..models.content_run_state import ContentRunState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.content_run_item import ContentRunItem
    from ..models.content_run_totals import ContentRunTotals


T = TypeVar("T", bound="ContentRun")


@_attrs_define
class ContentRun:
    """
    Attributes:
        id (UUID):
        state (ContentRunState): Where a run got to. `partial` is a real, honest, terminal answer and not a euphemism:
            some sites published and some did not, nothing is left to try, and the failures can be resumed without touching
            the successes.
        publish_policy (ContentRunPublishPolicy): How far a run may go on its own. `draft_only` is the default and puts
            nothing live.
        brief (str):
        attempt (int): Which pass over the failures this is. 0 is the original run.
        totals (ContentRunTotals):
        resumable (bool): Whether a resume would actually do anything. False on a paused run with nothing failed — do
            not offer the button when this is false.
        created_at (datetime.datetime):
        items (list[ContentRunItem]):
        recipe_id (None | Unset | UUID):
        category (str | Unset):
        post_id (None | Unset | UUID): The article this run wrote. Written once and reused for every site, so a resumed
            run places the SAME copy rather than paying for a second generation.
        workflow_id (str | Unset):
        reason (ContentRunFailureReason | None | Unset):
        provider (None | str | Unset):
        message (None | str | Unset): An English sentence for the customer. Clients should render their own localised
            text from `reason` and fall back to this only for a code they do not know.
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    state: ContentRunState
    publish_policy: ContentRunPublishPolicy
    brief: str
    attempt: int
    totals: ContentRunTotals
    resumable: bool
    created_at: datetime.datetime
    items: list[ContentRunItem]
    recipe_id: None | Unset | UUID = UNSET
    category: str | Unset = UNSET
    post_id: None | Unset | UUID = UNSET
    workflow_id: str | Unset = UNSET
    reason: ContentRunFailureReason | None | Unset = UNSET
    provider: None | str | Unset = UNSET
    message: None | str | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        publish_policy = self.publish_policy.value

        brief = self.brief

        attempt = self.attempt

        totals = self.totals.to_dict()

        resumable = self.resumable

        created_at = self.created_at.isoformat()

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        recipe_id: None | str | Unset
        if isinstance(self.recipe_id, Unset):
            recipe_id = UNSET
        elif isinstance(self.recipe_id, UUID):
            recipe_id = str(self.recipe_id)
        else:
            recipe_id = self.recipe_id

        category = self.category

        post_id: None | str | Unset
        if isinstance(self.post_id, Unset):
            post_id = UNSET
        elif isinstance(self.post_id, UUID):
            post_id = str(self.post_id)
        else:
            post_id = self.post_id

        workflow_id = self.workflow_id

        reason: None | str | Unset
        if isinstance(self.reason, Unset):
            reason = UNSET
        elif isinstance(self.reason, ContentRunFailureReason):
            reason = self.reason.value
        else:
            reason = self.reason

        provider: None | str | Unset
        if isinstance(self.provider, Unset):
            provider = UNSET
        else:
            provider = self.provider

        message: None | str | Unset
        if isinstance(self.message, Unset):
            message = UNSET
        else:
            message = self.message

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "state": state,
                "publish_policy": publish_policy,
                "brief": brief,
                "attempt": attempt,
                "totals": totals,
                "resumable": resumable,
                "created_at": created_at,
                "items": items,
            }
        )
        if recipe_id is not UNSET:
            field_dict["recipe_id"] = recipe_id
        if category is not UNSET:
            field_dict["category"] = category
        if post_id is not UNSET:
            field_dict["post_id"] = post_id
        if workflow_id is not UNSET:
            field_dict["workflow_id"] = workflow_id
        if reason is not UNSET:
            field_dict["reason"] = reason
        if provider is not UNSET:
            field_dict["provider"] = provider
        if message is not UNSET:
            field_dict["message"] = message
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_run_item import ContentRunItem  # noqa: PLC0415
        from ..models.content_run_totals import ContentRunTotals  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = ContentRunState(d.pop("state"))

        publish_policy = ContentRunPublishPolicy(d.pop("publish_policy"))

        brief = d.pop("brief")

        attempt = d.pop("attempt")

        totals = ContentRunTotals.from_dict(d.pop("totals"))

        resumable = d.pop("resumable")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ContentRunItem.from_dict(items_item_data)

            items.append(items_item)

        def _parse_recipe_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recipe_id_type_0 = UUID(data)

                return recipe_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        recipe_id = _parse_recipe_id(d.pop("recipe_id", UNSET))

        category = d.pop("category", UNSET)

        def _parse_post_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                post_id_type_0 = UUID(data)

                return post_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        post_id = _parse_post_id(d.pop("post_id", UNSET))

        workflow_id = d.pop("workflow_id", UNSET)

        def _parse_reason(data: object) -> ContentRunFailureReason | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ContentRunFailureReason(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContentRunFailureReason | None | Unset, data)

        reason = _parse_reason(d.pop("reason", UNSET))

        def _parse_provider(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        provider = _parse_provider(d.pop("provider", UNSET))

        def _parse_message(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        message = _parse_message(d.pop("message", UNSET))

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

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

        content_run = cls(
            id=id,
            state=state,
            publish_policy=publish_policy,
            brief=brief,
            attempt=attempt,
            totals=totals,
            resumable=resumable,
            created_at=created_at,
            items=items,
            recipe_id=recipe_id,
            category=category,
            post_id=post_id,
            workflow_id=workflow_id,
            reason=reason,
            provider=provider,
            message=message,
            started_at=started_at,
            finished_at=finished_at,
        )

        content_run.additional_properties = d
        return content_run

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
