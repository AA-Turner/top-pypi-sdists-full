from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_recipe_run_state import AiRecipeRunState
from ..models.ai_recipe_run_trigger import AiRecipeRunTrigger
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiRecipeRun")


@_attrs_define
class AiRecipeRun:
    """One execution of a recipe.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        recipe_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        trigger (AiRecipeRunTrigger):
        state (AiRecipeRunState): ⛔ `partial` is a real state, not a rounding of failure: some posts were written and a
            later step failed. Telling the customer the run failed would make them run it again and pay twice for content
            they already have.
        created_at (datetime.datetime):
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
        posts_created (int | Unset):
        post_ids (list[str] | Unset):
        anchor_warnings (list[str] | Unset): Anchors the model did not place verbatim, aggregated across the run so the
            customer sees it once instead of opening ten drafts to find out.
        funding (str | Unset): Who paid. `byo` means the article was written on the customer's own key and we charged
            nothing.
        model (str | Unset):
        workflow_id (str | Unset): The durable execution, when there is one.
        error_code (str | Unset): A stable machine code for what went wrong, empty on a clean run. ⛔ Set on a `partial`
            run as well as a `failed` one — `no_target_sites` (the recipe schedules but names no site) and
            `placement_refused` (its sites cannot receive a post). A `partial` run carrying no code told the customer an
            outcome and no remedy, which is what D12060 measured on production.
        error (str | Unset): The engine's own English sentence, for a code a client does not recognise. ⛔ A client
            SHOULD render its own translated copy from `error_code` and fall back to this only for an unknown code:
            rendering this verbatim puts English prose beside a translated status in all 58 languages (D12061).
    """

    id: UUID
    recipe_id: UUID
    trigger: AiRecipeRunTrigger
    state: AiRecipeRunState
    created_at: datetime.datetime
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    posts_created: int | Unset = UNSET
    post_ids: list[str] | Unset = UNSET
    anchor_warnings: list[str] | Unset = UNSET
    funding: str | Unset = UNSET
    model: str | Unset = UNSET
    workflow_id: str | Unset = UNSET
    error_code: str | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        recipe_id = str(self.recipe_id)

        trigger = self.trigger.value

        state = self.state.value

        created_at = self.created_at.isoformat()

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

        posts_created = self.posts_created

        post_ids: list[str] | Unset = UNSET
        if not isinstance(self.post_ids, Unset):
            post_ids = self.post_ids

        anchor_warnings: list[str] | Unset = UNSET
        if not isinstance(self.anchor_warnings, Unset):
            anchor_warnings = self.anchor_warnings

        funding = self.funding

        model = self.model

        workflow_id = self.workflow_id

        error_code = self.error_code

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "recipe_id": recipe_id,
                "trigger": trigger,
                "state": state,
                "created_at": created_at,
            }
        )
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if posts_created is not UNSET:
            field_dict["posts_created"] = posts_created
        if post_ids is not UNSET:
            field_dict["post_ids"] = post_ids
        if anchor_warnings is not UNSET:
            field_dict["anchor_warnings"] = anchor_warnings
        if funding is not UNSET:
            field_dict["funding"] = funding
        if model is not UNSET:
            field_dict["model"] = model
        if workflow_id is not UNSET:
            field_dict["workflow_id"] = workflow_id
        if error_code is not UNSET:
            field_dict["error_code"] = error_code
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        recipe_id = UUID(d.pop("recipe_id"))

        trigger = AiRecipeRunTrigger(d.pop("trigger"))

        state = AiRecipeRunState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        posts_created = d.pop("posts_created", UNSET)

        post_ids = cast(list[str], d.pop("post_ids", UNSET))

        anchor_warnings = cast(list[str], d.pop("anchor_warnings", UNSET))

        funding = d.pop("funding", UNSET)

        model = d.pop("model", UNSET)

        workflow_id = d.pop("workflow_id", UNSET)

        error_code = d.pop("error_code", UNSET)

        error = d.pop("error", UNSET)

        ai_recipe_run = cls(
            id=id,
            recipe_id=recipe_id,
            trigger=trigger,
            state=state,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
            posts_created=posts_created,
            post_ids=post_ids,
            anchor_warnings=anchor_warnings,
            funding=funding,
            model=model,
            workflow_id=workflow_id,
            error_code=error_code,
            error=error,
        )

        ai_recipe_run.additional_properties = d
        return ai_recipe_run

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
