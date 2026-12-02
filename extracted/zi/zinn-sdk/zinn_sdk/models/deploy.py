from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.deploy_verdict import DeployVerdict
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.deploy_image import DeployImage


T = TypeVar("T", bound="Deploy")


@_attrs_define
class Deploy:
    """One commit that reached `deploy/**` on the default branch - that is, one deploy. Carries no secrets, no kubeconfig,
    no rendered manifests and no customer hostnames (docs/68 section 1).

        Attributes:
            id (UUID):
            commit_sha (str):
            short_sha (str): The first 8 characters, for display and for linking to GitHub.
            committed_at (datetime.datetime): When the commit was authored, from git - not when the row was written. A
                verification run that retried an hour later must not make the deploy look an hour late.
            verdict (DeployVerdict): What the post-deploy verification concluded. `unverified` is a real answer, not a
                missing one: a deploy that predates this feature, or one whose verification run was cancelled, genuinely has no
                verdict - and a blank cell reads as "fine". `pending` means the probes were still running when this was last
                reported; a row stuck there means the run died before judging, which is itself worth seeing.
            rolled_back (bool): Whether `auto-rollback.yml` reverted this deploy.
            is_revert (bool): Whether THIS commit is itself a revert. The rollback workflow refuses to revert a revert
                (otherwise a failure the old images cannot fix loops for ever), so `broken` on one of these means a person is
                needed, not that it was undone.
            needs_attention (bool): Broken and NOT reverted. A broken-and-reverted deploy is resolved - the cluster is back
                on the previous images; a broken-and-not-reverted one is an outage that is still running.
            commit_subject (str | Unset):
            images (list[DeployImage] | Unset):
            verdict_detail (str | Unset): Why the verification could not judge, when it could not - for example "commit is
                itself a revert". Authored copy, never an exception string.
            verified_at (datetime.datetime | None | Unset):
            revert_sha (str | Unset):
            workflow_run_url (str | Unset):
            reported_at (datetime.datetime | Unset):
    """

    id: UUID
    commit_sha: str
    short_sha: str
    committed_at: datetime.datetime
    verdict: DeployVerdict
    rolled_back: bool
    is_revert: bool
    needs_attention: bool
    commit_subject: str | Unset = UNSET
    images: list[DeployImage] | Unset = UNSET
    verdict_detail: str | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    revert_sha: str | Unset = UNSET
    workflow_run_url: str | Unset = UNSET
    reported_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        commit_sha = self.commit_sha

        short_sha = self.short_sha

        committed_at = self.committed_at.isoformat()

        verdict = self.verdict.value

        rolled_back = self.rolled_back

        is_revert = self.is_revert

        needs_attention = self.needs_attention

        commit_subject = self.commit_subject

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        verdict_detail = self.verdict_detail

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        revert_sha = self.revert_sha

        workflow_run_url = self.workflow_run_url

        reported_at: str | Unset = UNSET
        if not isinstance(self.reported_at, Unset):
            reported_at = self.reported_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "commit_sha": commit_sha,
                "short_sha": short_sha,
                "committed_at": committed_at,
                "verdict": verdict,
                "rolled_back": rolled_back,
                "is_revert": is_revert,
                "needs_attention": needs_attention,
            }
        )
        if commit_subject is not UNSET:
            field_dict["commit_subject"] = commit_subject
        if images is not UNSET:
            field_dict["images"] = images
        if verdict_detail is not UNSET:
            field_dict["verdict_detail"] = verdict_detail
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if revert_sha is not UNSET:
            field_dict["revert_sha"] = revert_sha
        if workflow_run_url is not UNSET:
            field_dict["workflow_run_url"] = workflow_run_url
        if reported_at is not UNSET:
            field_dict["reported_at"] = reported_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deploy_image import DeployImage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        commit_sha = d.pop("commit_sha")

        short_sha = d.pop("short_sha")

        committed_at = datetime.datetime.fromisoformat(d.pop("committed_at"))

        verdict = DeployVerdict(d.pop("verdict"))

        rolled_back = d.pop("rolled_back")

        is_revert = d.pop("is_revert")

        needs_attention = d.pop("needs_attention")

        commit_subject = d.pop("commit_subject", UNSET)

        _images = d.pop("images", UNSET)
        images: list[DeployImage] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = DeployImage.from_dict(images_item_data)

                images.append(images_item)

        verdict_detail = d.pop("verdict_detail", UNSET)

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        revert_sha = d.pop("revert_sha", UNSET)

        workflow_run_url = d.pop("workflow_run_url", UNSET)

        _reported_at = d.pop("reported_at", UNSET)
        reported_at: datetime.datetime | Unset
        if isinstance(_reported_at, Unset):
            reported_at = UNSET
        else:
            reported_at = datetime.datetime.fromisoformat(_reported_at)

        deploy = cls(
            id=id,
            commit_sha=commit_sha,
            short_sha=short_sha,
            committed_at=committed_at,
            verdict=verdict,
            rolled_back=rolled_back,
            is_revert=is_revert,
            needs_attention=needs_attention,
            commit_subject=commit_subject,
            images=images,
            verdict_detail=verdict_detail,
            verified_at=verified_at,
            revert_sha=revert_sha,
            workflow_run_url=workflow_run_url,
            reported_at=reported_at,
        )

        deploy.additional_properties = d
        return deploy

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
