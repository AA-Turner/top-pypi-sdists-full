from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.deploy_verdict import DeployVerdict
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.deploy_image import DeployImage


T = TypeVar("T", bound="DeployReport")


@_attrs_define
class DeployReport:
    """What `auto-rollback.yml` posts. Idempotent on `commit_sha`.

    Attributes:
        commit_sha (str):
        committed_at (datetime.datetime):
        verdict (DeployVerdict): What the post-deploy verification concluded. `unverified` is a real answer, not a
            missing one: a deploy that predates this feature, or one whose verification run was cancelled, genuinely has no
            verdict - and a blank cell reads as "fine". `pending` means the probes were still running when this was last
            reported; a row stuck there means the run died before judging, which is itself worth seeing.
        commit_subject (str | Unset):
        images (list[DeployImage] | Unset):
        verdict_detail (str | Unset):
        rolled_back (bool | Unset):  Default: False.
        revert_sha (str | Unset):
        is_revert (bool | Unset):  Default: False.
        workflow_run_url (str | Unset):
    """

    commit_sha: str
    committed_at: datetime.datetime
    verdict: DeployVerdict
    commit_subject: str | Unset = UNSET
    images: list[DeployImage] | Unset = UNSET
    verdict_detail: str | Unset = UNSET
    rolled_back: bool | Unset = False
    revert_sha: str | Unset = UNSET
    is_revert: bool | Unset = False
    workflow_run_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        commit_sha = self.commit_sha

        committed_at = self.committed_at.isoformat()

        verdict = self.verdict.value

        commit_subject = self.commit_subject

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        verdict_detail = self.verdict_detail

        rolled_back = self.rolled_back

        revert_sha = self.revert_sha

        is_revert = self.is_revert

        workflow_run_url = self.workflow_run_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "commit_sha": commit_sha,
                "committed_at": committed_at,
                "verdict": verdict,
            }
        )
        if commit_subject is not UNSET:
            field_dict["commit_subject"] = commit_subject
        if images is not UNSET:
            field_dict["images"] = images
        if verdict_detail is not UNSET:
            field_dict["verdict_detail"] = verdict_detail
        if rolled_back is not UNSET:
            field_dict["rolled_back"] = rolled_back
        if revert_sha is not UNSET:
            field_dict["revert_sha"] = revert_sha
        if is_revert is not UNSET:
            field_dict["is_revert"] = is_revert
        if workflow_run_url is not UNSET:
            field_dict["workflow_run_url"] = workflow_run_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deploy_image import DeployImage  # noqa: PLC0415

        d = dict(src_dict)
        commit_sha = d.pop("commit_sha")

        committed_at = datetime.datetime.fromisoformat(d.pop("committed_at"))

        verdict = DeployVerdict(d.pop("verdict"))

        commit_subject = d.pop("commit_subject", UNSET)

        _images = d.pop("images", UNSET)
        images: list[DeployImage] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = DeployImage.from_dict(images_item_data)

                images.append(images_item)

        verdict_detail = d.pop("verdict_detail", UNSET)

        rolled_back = d.pop("rolled_back", UNSET)

        revert_sha = d.pop("revert_sha", UNSET)

        is_revert = d.pop("is_revert", UNSET)

        workflow_run_url = d.pop("workflow_run_url", UNSET)

        deploy_report = cls(
            commit_sha=commit_sha,
            committed_at=committed_at,
            verdict=verdict,
            commit_subject=commit_subject,
            images=images,
            verdict_detail=verdict_detail,
            rolled_back=rolled_back,
            revert_sha=revert_sha,
            is_revert=is_revert,
            workflow_run_url=workflow_run_url,
        )

        deploy_report.additional_properties = d
        return deploy_report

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
