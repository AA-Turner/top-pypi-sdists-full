from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge_capabilities_badge_tone import ForgeCapabilitiesBadgeTone
from ..types import UNSET, Unset
from typing import cast






T = TypeVar("T", bound="ForgeCapabilities")



@_attrs_define
class ForgeCapabilities:
    """ What one forge can do, as facts a client reads instead of testing the forge's name. A forge this service learns to
    talk to is one more set of values here, so a client that reads these needs no change for it.

        Attributes:
            auto_merge_manager (str): Who manages auto-merge on this forge, for wording that has no pull request at hand
                (the group callout, the Settings cards). `app` means this app stores the intent and merges the pull request
                itself. `forge` means the forge's own auto-merge does it. `unknown` says the server has no answer for this
                forge, which is not the same as `forge`: a client keeps cautious wording, never says auto-merge is unavailable,
                and doesn't guess from the forge's identifier. A client treats a value it doesn't know like `unknown`. For one
                pull request, read its `autoMergeManager`.
            advisory_source (str): Where the repository advisories come from. Open-ended, so a new source is not a breaking
                change; today `dependabot` and `osv`. A client keys its advisory wording (notice text, unreadable reasons) by
                this value, not by the forge's name, and says something neutral for a source it has no words for.
            advisory_source_label (str): The advisory source's name as a person reads it, such as `Dependabot` or `OSV`. A
                client names the source with it and needs no change for a new one. Empty when the server does not know the
                forge, which says nothing about its advisories: a client shows no source name and never reads it as no
                advisories.
            advisory_unknown_needs_reason (bool): True when an `unknown` advisory answer is worth showing only if the row
                names a reason. Without one it usually means a repository with nothing to check. False when every `unknown`
                answer is a failure to read.
            status_page_url (str): The forge's public status page, or an empty string when it has none.
            label (str): The forge's name as a person reads it, such as `GitHub`.
            brand_mark (None | str): Which logo the forge has, as a stable slug. Open-ended, so a new mark is not a breaking
                change; today `github` and `forgejo`. A client draws the mark it has for the slug and shows none for a slug it
                doesn't know. Null when the forge has no known mark. It is a different fact from the forge's name, so a client
                keys its logo by this value, not by the forge's id or `label`.
            badge_tone (ForgeCapabilitiesBadgeTone): The tone the forge's badge takes, from a short fixed set. `slate` and
                `orange` are two tones that pass the 4.5:1 contrast floor in light and dark, each with its own text and
                background colour in the client's palette. `none` says the forge takes no tone, so its badge is neutral and
                still names the forge. `unknown` says the server has no answer for this forge, which is not the same as `none`;
                a client treats it like `none` and does not guess from the forge's identifier. A later release may add a tone,
                and a client that doesn't know one shows the neutral badge.
            short_label (str | Unset): The forge's abbreviation for a tight header, such as `GH`. Empty when the server does
                not know the forge: a client then shows `label` and never derives an abbreviation from the forge's identifier.
                Optional so a client written before it still reads the object; the server always sends it.
            notification_marks (bool | Unset): Whether this forge's notifications can mark a pull request or issue as
                needing the account. A client doesn't offer to filter to what needs you when no connected forge says `true`.
                Optional so a client written before it still reads the object; the server always sends it.
            actions_allowance (bool | Unset): Whether accounts on this forge can have a monthly Actions allowance, so that
                `GET /api/v1/actions-allowance` may answer with one. A client holds a place for it while it reads only when a
                connected forge says `true`. Optional so a client written before it still reads the object; the server always
                sends it.
            deployments (bool | Unset): Whether this forge records deployments to environments, which a repository's row in
                `mainBranches` then lists in `environments`. A client offers its view of environments only when a connected
                forge says `true`, even while none has one. Optional so a client written before it still reads the object; the
                server always sends it.
            rate_limit_kind (str | Unset): Whether the forge counts requests. `limited` means it does and reports a budget
                in `rateLimits`; a `limited` forge with no budget in `rateLimits` has not reported one, and a client says so.
                `unlimited` means the forge has no request limit, so there is never a budget to report and a client says it has
                no limit. `unreported` means the server has no answer for this forge, which is not the same as `unlimited`; a
                client says nothing was reported. A client treats a value it doesn't know like `unreported` and doesn't guess
                from the forge's identifier. Optional so a client written before it still reads the object; the server always
                sends it.
     """

    auto_merge_manager: str
    advisory_source: str
    advisory_source_label: str
    advisory_unknown_needs_reason: bool
    status_page_url: str
    label: str
    brand_mark: None | str
    badge_tone: ForgeCapabilitiesBadgeTone
    short_label: str | Unset = UNSET
    notification_marks: bool | Unset = UNSET
    actions_allowance: bool | Unset = UNSET
    deployments: bool | Unset = UNSET
    rate_limit_kind: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        auto_merge_manager = self.auto_merge_manager

        advisory_source = self.advisory_source

        advisory_source_label = self.advisory_source_label

        advisory_unknown_needs_reason = self.advisory_unknown_needs_reason

        status_page_url = self.status_page_url

        label = self.label

        brand_mark: None | str
        brand_mark = self.brand_mark

        badge_tone = self.badge_tone.value

        short_label = self.short_label

        notification_marks = self.notification_marks

        actions_allowance = self.actions_allowance

        deployments = self.deployments

        rate_limit_kind = self.rate_limit_kind


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "autoMergeManager": auto_merge_manager,
            "advisorySource": advisory_source,
            "advisorySourceLabel": advisory_source_label,
            "advisoryUnknownNeedsReason": advisory_unknown_needs_reason,
            "statusPageUrl": status_page_url,
            "label": label,
            "brandMark": brand_mark,
            "badgeTone": badge_tone,
        })
        if short_label is not UNSET:
            field_dict["shortLabel"] = short_label
        if notification_marks is not UNSET:
            field_dict["notificationMarks"] = notification_marks
        if actions_allowance is not UNSET:
            field_dict["actionsAllowance"] = actions_allowance
        if deployments is not UNSET:
            field_dict["deployments"] = deployments
        if rate_limit_kind is not UNSET:
            field_dict["rateLimitKind"] = rate_limit_kind

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_merge_manager = d.pop("autoMergeManager")

        advisory_source = d.pop("advisorySource")

        advisory_source_label = d.pop("advisorySourceLabel")

        advisory_unknown_needs_reason = d.pop("advisoryUnknownNeedsReason")

        status_page_url = d.pop("statusPageUrl")

        label = d.pop("label")

        def _parse_brand_mark(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        brand_mark = _parse_brand_mark(d.pop("brandMark"))


        badge_tone = ForgeCapabilitiesBadgeTone(d.pop("badgeTone"))




        short_label = d.pop("shortLabel", UNSET)

        notification_marks = d.pop("notificationMarks", UNSET)

        actions_allowance = d.pop("actionsAllowance", UNSET)

        deployments = d.pop("deployments", UNSET)

        rate_limit_kind = d.pop("rateLimitKind", UNSET)

        forge_capabilities = cls(
            auto_merge_manager=auto_merge_manager,
            advisory_source=advisory_source,
            advisory_source_label=advisory_source_label,
            advisory_unknown_needs_reason=advisory_unknown_needs_reason,
            status_page_url=status_page_url,
            label=label,
            brand_mark=brand_mark,
            badge_tone=badge_tone,
            short_label=short_label,
            notification_marks=notification_marks,
            actions_allowance=actions_allowance,
            deployments=deployments,
            rate_limit_kind=rate_limit_kind,
        )


        forge_capabilities.additional_properties = d
        return forge_capabilities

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
