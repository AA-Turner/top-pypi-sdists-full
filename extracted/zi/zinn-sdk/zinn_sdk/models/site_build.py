from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_build_status import SiteBuildStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_build_files import SiteBuildFiles
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="SiteBuild")


@_attrs_define
class SiteBuild:
    """One "describe a site and we build it" run.

    `files` is present on the **detail** and create responses and absent from the **list**, deliberately: a generated
    tree can be a hundred kilobytes, and a list of thirty drafts that inlined every one would be a response no client
    can render. `file_count` is always present so a list can still say something true.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            title (str): The builder's own name for the site, so a customer can tell drafts apart.
            brief (str): What the customer asked for, verbatim. Kept so a re-build can start from it.
            status (SiteBuildStatus): Where a build got to. `failed` is a settled state carrying a reason in `error`, never
                an absent row — a build that could not run and a build nobody started are different facts and only one of them
                is the customer's to fix.

                `held` is **not** a failure and must not be rendered as one. It means the publish reached the site and declined
                to act: a site on our own fleet already held files we did not put there, so applying the generated site would
                have destroyed the customer's own work. The reason is in `hold_reason`, the generated files are safe in the
                repository, and the customer resolves it on the site's sync screen. A client that retries a `held` build
                automatically is retrying an overwrite.

                `generating` is the row's first state: `createSiteBuild` and `rebuildSiteBuild` return it at once, with no
                files, and a durable workflow fills it in — a real multi-page site takes one to three minutes to write, which no
                request can hold (D20191). Poll `listSiteBuilds` or `getSiteBuild` until it reads `drafted` or `failed`; `error`
                carries the reason for the latter.
            file_count (int):
            created_at (datetime.datetime):
            summary (str | Unset): The builder's one-sentence account of what it made. ⛔ Not translated, and that is not an
                i18n gap: it is customer content, written in whatever language the brief was, exactly like the site's own copy.
            files (SiteBuildFiles | Unset): The generated site, as relative path to file text. Paths are validated on the
                way **in** against an allow-list of extensions a static host can serve, so a stored path is already safe and a
                client need not re-check one.
            model (str | Unset): Which model wrote it.
            cost_usd_micros (int | Unset): What this build cost the customer, USD micros, at actual token usage.
            funding (str | Unset): `byo` when the customer's own provider key paid, `credit` when their Zinn® balance did.
                The same vocabulary the usage meter records.
            deploy_target (str | Unset):
            site_id (None | Unset | UUID):
            repo_url (str | Unset): The git repository the files were pushed to, when one was asked for. Empty when the
                organization has no source-control connection — the repository is the optional half of a publish and its absence
                never blocks one.
            live_url (str | Unset): Where the published site is serving. Empty until it is published.
            error (str | Unset): Why a `failed` build failed, in the customer's terms. Never an exception or a stack trace.
            failure (None | Unset | VendorFailure): The classified §2.57 failure behind `error` — whose key was refused,
                which vendor, and the one door to fix it. Null when the failure was not classified (D25029).
            hold_reason (str | Unset): Why a `held` publish stopped and what the customer can do about it. Blank in every
                other state.

                A separate field from `error` on purpose: a client keying "did this go wrong?" off a non-empty `error` would
                paint a hold red and, worse, retry it — and the retry is an attempt to overwrite the customer's own files.
            published_at (datetime.datetime | None | Unset):
    """

    id: UUID
    title: str
    brief: str
    status: SiteBuildStatus
    file_count: int
    created_at: datetime.datetime
    summary: str | Unset = UNSET
    files: SiteBuildFiles | Unset = UNSET
    model: str | Unset = UNSET
    cost_usd_micros: int | Unset = UNSET
    funding: str | Unset = UNSET
    deploy_target: str | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    repo_url: str | Unset = UNSET
    live_url: str | Unset = UNSET
    error: str | Unset = UNSET
    failure: None | Unset | VendorFailure = UNSET
    hold_reason: str | Unset = UNSET
    published_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        id = str(self.id)

        title = self.title

        brief = self.brief

        status = self.status.value

        file_count = self.file_count

        created_at = self.created_at.isoformat()

        summary = self.summary

        files: dict[str, Any] | Unset = UNSET
        if not isinstance(self.files, Unset):
            files = self.files.to_dict()

        model = self.model

        cost_usd_micros = self.cost_usd_micros

        funding = self.funding

        deploy_target = self.deploy_target

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        repo_url = self.repo_url

        live_url = self.live_url

        error = self.error

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        hold_reason = self.hold_reason

        published_at: None | str | Unset
        if isinstance(self.published_at, Unset):
            published_at = UNSET
        elif isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "brief": brief,
                "status": status,
                "file_count": file_count,
                "created_at": created_at,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary
        if files is not UNSET:
            field_dict["files"] = files
        if model is not UNSET:
            field_dict["model"] = model
        if cost_usd_micros is not UNSET:
            field_dict["cost_usd_micros"] = cost_usd_micros
        if funding is not UNSET:
            field_dict["funding"] = funding
        if deploy_target is not UNSET:
            field_dict["deploy_target"] = deploy_target
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if repo_url is not UNSET:
            field_dict["repo_url"] = repo_url
        if live_url is not UNSET:
            field_dict["live_url"] = live_url
        if error is not UNSET:
            field_dict["error"] = error
        if failure is not UNSET:
            field_dict["failure"] = failure
        if hold_reason is not UNSET:
            field_dict["hold_reason"] = hold_reason
        if published_at is not UNSET:
            field_dict["published_at"] = published_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_build_files import SiteBuildFiles  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        brief = d.pop("brief")

        status = SiteBuildStatus(d.pop("status"))

        file_count = d.pop("file_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        summary = d.pop("summary", UNSET)

        _files = d.pop("files", UNSET)
        files: SiteBuildFiles | Unset
        if isinstance(_files, Unset):
            files = UNSET
        else:
            files = SiteBuildFiles.from_dict(_files)

        model = d.pop("model", UNSET)

        cost_usd_micros = d.pop("cost_usd_micros", UNSET)

        funding = d.pop("funding", UNSET)

        deploy_target = d.pop("deploy_target", UNSET)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        repo_url = d.pop("repo_url", UNSET)

        live_url = d.pop("live_url", UNSET)

        error = d.pop("error", UNSET)

        def _parse_failure(data: object) -> None | Unset | VendorFailure:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = VendorFailure.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VendorFailure, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        hold_reason = d.pop("hold_reason", UNSET)

        def _parse_published_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        published_at = _parse_published_at(d.pop("published_at", UNSET))

        site_build = cls(
            id=id,
            title=title,
            brief=brief,
            status=status,
            file_count=file_count,
            created_at=created_at,
            summary=summary,
            files=files,
            model=model,
            cost_usd_micros=cost_usd_micros,
            funding=funding,
            deploy_target=deploy_target,
            site_id=site_id,
            repo_url=repo_url,
            live_url=live_url,
            error=error,
            failure=failure,
            hold_reason=hold_reason,
            published_at=published_at,
        )

        site_build.additional_properties = d
        return site_build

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
