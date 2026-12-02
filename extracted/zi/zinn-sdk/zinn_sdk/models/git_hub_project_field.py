from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_project_field_type import GitHubProjectFieldType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.git_hub_project_field_options_item import GitHubProjectFieldOptionsItem
    from ..models.git_hub_project_field_wip_limits import GitHubProjectFieldWipLimits


T = TypeVar("T", bound="GitHubProjectField")


@_attrs_define
class GitHubProjectField:
    """
    Attributes:
        id (UUID | Unset):
        field_node_id (str | Unset):
        name (str | Unset):
        data_type (GitHubProjectFieldType | Unset): Every field type Projects v2 exposes, spelled as GitHub spells it.
            The full set, not the four that are easy: a board that rendered TEXT/NUMBER/DATE/SELECT and silently dropped
            ITERATION would show an agency a sprint board with no sprint on it, and the omission is invisible because the
            column simply is not there to be missed.
        position (int | Unset):
        options (list[GitHubProjectFieldOptionsItem] | Unset): The select's options, or the iteration's sprints.
            Completed iterations are kept and marked rather than dropped — a sprint board whose finished sprints vanish
            cannot show a burn-down or a roadmap.
        wip_limits (GitHubProjectFieldWipLimits | Unset): Advisory cap per single-select option, keyed by option id.
            Ours, not GitHub's.
        writable (bool | Unset): Computed server-side from the type, so the UI never keeps its own copy of which types
            GitHub will accept. Two lists would drift, and the drift shows up as an editable control whose save silently
            does nothing.
    """

    id: UUID | Unset = UNSET
    field_node_id: str | Unset = UNSET
    name: str | Unset = UNSET
    data_type: GitHubProjectFieldType | Unset = UNSET
    position: int | Unset = UNSET
    options: list[GitHubProjectFieldOptionsItem] | Unset = UNSET
    wip_limits: GitHubProjectFieldWipLimits | Unset = UNSET
    writable: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        field_node_id = self.field_node_id

        name = self.name

        data_type: str | Unset = UNSET
        if not isinstance(self.data_type, Unset):
            data_type = self.data_type.value

        position = self.position

        options: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = []
            for options_item_data in self.options:
                options_item = options_item_data.to_dict()
                options.append(options_item)

        wip_limits: dict[str, Any] | Unset = UNSET
        if not isinstance(self.wip_limits, Unset):
            wip_limits = self.wip_limits.to_dict()

        writable = self.writable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if field_node_id is not UNSET:
            field_dict["field_node_id"] = field_node_id
        if name is not UNSET:
            field_dict["name"] = name
        if data_type is not UNSET:
            field_dict["data_type"] = data_type
        if position is not UNSET:
            field_dict["position"] = position
        if options is not UNSET:
            field_dict["options"] = options
        if wip_limits is not UNSET:
            field_dict["wip_limits"] = wip_limits
        if writable is not UNSET:
            field_dict["writable"] = writable

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_project_field_options_item import GitHubProjectFieldOptionsItem  # noqa: PLC0415
        from ..models.git_hub_project_field_wip_limits import GitHubProjectFieldWipLimits  # noqa: PLC0415

        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        field_node_id = d.pop("field_node_id", UNSET)

        name = d.pop("name", UNSET)

        _data_type = d.pop("data_type", UNSET)
        data_type: GitHubProjectFieldType | Unset
        if isinstance(_data_type, Unset):
            data_type = UNSET
        else:
            data_type = GitHubProjectFieldType(_data_type)

        position = d.pop("position", UNSET)

        _options = d.pop("options", UNSET)
        options: list[GitHubProjectFieldOptionsItem] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = GitHubProjectFieldOptionsItem.from_dict(options_item_data)

                options.append(options_item)

        _wip_limits = d.pop("wip_limits", UNSET)
        wip_limits: GitHubProjectFieldWipLimits | Unset
        if isinstance(_wip_limits, Unset):
            wip_limits = UNSET
        else:
            wip_limits = GitHubProjectFieldWipLimits.from_dict(_wip_limits)

        writable = d.pop("writable", UNSET)

        git_hub_project_field = cls(
            id=id,
            field_node_id=field_node_id,
            name=name,
            data_type=data_type,
            position=position,
            options=options,
            wip_limits=wip_limits,
            writable=writable,
        )

        git_hub_project_field.additional_properties = d
        return git_hub_project_field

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
