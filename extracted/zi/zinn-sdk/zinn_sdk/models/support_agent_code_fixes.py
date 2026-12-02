from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_agent_code_fixes_stage import SupportAgentCodeFixesStage

if TYPE_CHECKING:
    from ..models.support_agent_code_fixes_recent_item import SupportAgentCodeFixesRecentItem


T = TypeVar("T", bound="SupportAgentCodeFixes")


@_attrs_define
class SupportAgentCodeFixes:
    """docs/1001 §6. Platform defects the AI may write a CODE fix for as a pull request on an
    `ai/` branch. Since owner decision D93 the AI merges its own pull request once the
    fast check is green, waits for the deploy, live-checks it and opens a revert when the
    live check fails — `state` follows that walk (`opened` → `merged` → `live`, or
    `rolling_back` → `rolled_back`; `blocked` waits on a person). `stage` is the staged
    authority (`propose`: session brief only; `canary`: PRs only for defects found on our
    own test org; `fleet`). Workflows, migrations, money / auth / tenancy code,
    infrastructure, scripts and CLAUDE.md are refused in code. `refusal` is the stored
    English text; `refusal_key` + `refusal_params` name it for the console's catalogue
    (`supportAgent.codeFix.reason.<key>`), empty when the engine did not write it.

        Attributes:
            stage (SupportAgentCodeFixesStage):
            recent (list[SupportAgentCodeFixesRecentItem]):
    """

    stage: SupportAgentCodeFixesStage
    recent: list[SupportAgentCodeFixesRecentItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stage = self.stage.value

        recent = []
        for recent_item_data in self.recent:
            recent_item = recent_item_data.to_dict()
            recent.append(recent_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "stage": stage,
                "recent": recent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_agent_code_fixes_recent_item import SupportAgentCodeFixesRecentItem  # noqa: PLC0415

        d = dict(src_dict)
        stage = SupportAgentCodeFixesStage(d.pop("stage"))

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = SupportAgentCodeFixesRecentItem.from_dict(recent_item_data)

            recent.append(recent_item)

        support_agent_code_fixes = cls(
            stage=stage,
            recent=recent,
        )

        support_agent_code_fixes.additional_properties = d
        return support_agent_code_fixes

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
