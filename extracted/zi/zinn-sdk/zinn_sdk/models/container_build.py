from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_build_failure_code import ContainerBuildFailureCode
from ..models.container_build_queue_state import ContainerBuildQueueState
from ..models.container_build_status import ContainerBuildStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerBuild")


@_attrs_define
class ContainerBuild:
    """
    Attributes:
        id (UUID):
        number (int):
        git_url (str):
        git_ref (str):
        dockerfile (str):
        deploy (bool):
        status (ContainerBuildStatus):
        detail (str):
        image (str):
        release (int | None):
        created_at (datetime.datetime):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        failure_code (ContainerBuildFailureCode | Unset): A failed build's cause in a form the dashboard explains in the
            customer's language: `web_page` (the link fetched a web page, not a repository), `no_dockerfile` (no Dockerfile
            at the given path), `not_in_context` (a COPY/ADD source is not in the repository), `syntax_frontend` (the
            Dockerfile's `# syntax=` frontend failed to start in our builder: our fault, fixed, build again),
            `missing_library` (a program the Dockerfile runs needs a system library the base image lacks; `failure_file`
            names it, for example `libatomic.so.1`), `branch_not_found` (the branch, tag or commit is not in the repository;
            `failure_file` names it), `secrets_found` (the secret guard stopped the build before anything was built or
            deployed because keys were pasted into the code; `failure_file` lists them as `path:line rule` joined by `, `,
            never the key itself; a `.zinn-secret-allow` file at the repository root lists paths to skip), `unknown_stack`
            (no file at the repository's root names a language we can build), `folder_missing` (the link names a folder the
            repository does not have; `failure_file` names it), `repo_private` (we may not read the repository, or it does
            not exist), `repo_empty` (it has no commit), `branch_needed` (it names no default branch), `upload_unusable`
            (the uploaded folder expired or is no archive), `build_memory` (a step ran out of memory), `build_disk` (the
            build used more disk than a build gets), `lockfile` (the lock file does not match the package list),
            `package_conflict` (two packages want versions that do not go together), `package_missing` (a package or version
            does not exist), `script_missing` (the build calls a script the app does not have), `base_image` (the
            Dockerfile's FROM image does not exist or is private), `module_missing` (the code imports something that is not
            there), `code_error` (the compiler refused the code), `network` (a download did not answer: build again),
            `step_failed` (a step stopped with an error only the log names), `timed_out`, `unpaid` (the app's plan is not
            paid up), `replaced` (a newer build finished first), `our_side` (our builder or image store stopped it: build
            again). `failure_file` names the package, script, image or import where the log does. Empty when the cause is
            not one of these.
        failure_file (str | Unset): The Dockerfile path, COPY/ADD source, missing library or missing branch the failure
            names, or empty.
        log_tail (str | Unset): The last lines of the build log; only on `getContainerBuild`.
        queue_state (ContainerBuildQueueState | Unset): Why a build waits. While it is `queued`: `waiting` (its turn has
            not come), `restarting` (a running app needed its room; it starts again by itself), `held` (that happened more
            than three times; it tries again every 30 minutes). While it is `building`: `no_room` (no server has a free
            place for it yet; it starts by itself and no build minutes are counted). Otherwise empty.
        queue_position (int | None | Unset): Its place in line over all builds, 1 = next; null when not queued or held.
        restarts (int | Unset): How often a running app needed this build's room and it was queued again.
    """

    id: UUID
    number: int
    git_url: str
    git_ref: str
    dockerfile: str
    deploy: bool
    status: ContainerBuildStatus
    detail: str
    image: str
    release: int | None
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    failure_code: ContainerBuildFailureCode | Unset = UNSET
    failure_file: str | Unset = UNSET
    log_tail: str | Unset = UNSET
    queue_state: ContainerBuildQueueState | Unset = UNSET
    queue_position: int | None | Unset = UNSET
    restarts: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        number = self.number

        git_url = self.git_url

        git_ref = self.git_ref

        dockerfile = self.dockerfile

        deploy = self.deploy

        status = self.status.value

        detail = self.detail

        image = self.image

        release: int | None
        release = self.release

        created_at = self.created_at.isoformat()

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        failure_code: str | Unset = UNSET
        if not isinstance(self.failure_code, Unset):
            failure_code = self.failure_code.value

        failure_file = self.failure_file

        log_tail = self.log_tail

        queue_state: str | Unset = UNSET
        if not isinstance(self.queue_state, Unset):
            queue_state = self.queue_state.value

        queue_position: int | None | Unset
        if isinstance(self.queue_position, Unset):
            queue_position = UNSET
        else:
            queue_position = self.queue_position

        restarts = self.restarts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "number": number,
                "git_url": git_url,
                "git_ref": git_ref,
                "dockerfile": dockerfile,
                "deploy": deploy,
                "status": status,
                "detail": detail,
                "image": image,
                "release": release,
                "created_at": created_at,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )
        if failure_code is not UNSET:
            field_dict["failure_code"] = failure_code
        if failure_file is not UNSET:
            field_dict["failure_file"] = failure_file
        if log_tail is not UNSET:
            field_dict["log_tail"] = log_tail
        if queue_state is not UNSET:
            field_dict["queue_state"] = queue_state
        if queue_position is not UNSET:
            field_dict["queue_position"] = queue_position
        if restarts is not UNSET:
            field_dict["restarts"] = restarts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        number = d.pop("number")

        git_url = d.pop("git_url")

        git_ref = d.pop("git_ref")

        dockerfile = d.pop("dockerfile")

        deploy = d.pop("deploy")

        status = ContainerBuildStatus(d.pop("status"))

        detail = d.pop("detail")

        image = d.pop("image")

        def _parse_release(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        release = _parse_release(d.pop("release"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        _failure_code = d.pop("failure_code", UNSET)
        failure_code: ContainerBuildFailureCode | Unset
        if isinstance(_failure_code, Unset):
            failure_code = UNSET
        else:
            failure_code = ContainerBuildFailureCode(_failure_code)

        failure_file = d.pop("failure_file", UNSET)

        log_tail = d.pop("log_tail", UNSET)

        _queue_state = d.pop("queue_state", UNSET)
        queue_state: ContainerBuildQueueState | Unset
        if isinstance(_queue_state, Unset):
            queue_state = UNSET
        else:
            queue_state = ContainerBuildQueueState(_queue_state)

        def _parse_queue_position(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        queue_position = _parse_queue_position(d.pop("queue_position", UNSET))

        restarts = d.pop("restarts", UNSET)

        container_build = cls(
            id=id,
            number=number,
            git_url=git_url,
            git_ref=git_ref,
            dockerfile=dockerfile,
            deploy=deploy,
            status=status,
            detail=detail,
            image=image,
            release=release,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
            failure_code=failure_code,
            failure_file=failure_file,
            log_tail=log_tail,
            queue_state=queue_state,
            queue_position=queue_position,
            restarts=restarts,
        )

        container_build.additional_properties = d
        return container_build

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
