from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ide_assist_ask_action import IdeAssistAskAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="IdeAssistAsk")


@_attrs_define
class IdeAssistAsk:
    """One request about one file, made from inside the site's web editor.

    Attributes:
        context (str): The file, or the selected region of it. Truncated to 24,000 characters for a read-only action,
            and the answer says so rather than silently answering about a fragment. An **editing** action on a file longer
            than that is refused outright: a partial answer is merely less useful, while a partial *replacement*, applied,
            would delete everything after the cut.
        action (IdeAssistAskAction | Unset): What to do. `ask` and `explain` are read-only and answer in prose. `fix`,
            `refactor`, `complete` and `generate` return a `proposal` the editor shows as a diff for the customer to approve
            — nothing is ever applied without that. Default: IdeAssistAskAction.ASK.
        question (str | Unset): What the developer wants. Required for `ask` and `generate`; optional for the rest.
            Longer than 4,000 characters is a `422` asking them to select the part of the file they mean.
        path (str | Unset): The file's path relative to the site, shown to the model so it can reason about what kind of
            file it is. Optional — an unsaved buffer has none.
        model (str | Unset): A model from `/ide-assist/models`. Omit for the automatic choice, which is the cheapest
            model that can do the job, computed from our price list.
    """

    context: str
    action: IdeAssistAskAction | Unset = IdeAssistAskAction.ASK
    question: str | Unset = UNSET
    path: str | Unset = UNSET
    model: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        context = self.context

        action: str | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.value

        question = self.question

        path = self.path

        model = self.model

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "context": context,
            }
        )
        if action is not UNSET:
            field_dict["action"] = action
        if question is not UNSET:
            field_dict["question"] = question
        if path is not UNSET:
            field_dict["path"] = path
        if model is not UNSET:
            field_dict["model"] = model

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        context = d.pop("context")

        _action = d.pop("action", UNSET)
        action: IdeAssistAskAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = IdeAssistAskAction(_action)

        question = d.pop("question", UNSET)

        path = d.pop("path", UNSET)

        model = d.pop("model", UNSET)

        ide_assist_ask = cls(
            context=context,
            action=action,
            question=question,
            path=path,
            model=model,
        )

        ide_assist_ask.additional_properties = d
        return ide_assist_ask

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
