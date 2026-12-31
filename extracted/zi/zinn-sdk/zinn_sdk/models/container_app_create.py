from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_app_create_plan import ContainerAppCreatePlan
from ..models.container_app_create_source import ContainerAppCreateSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_app_create_env import ContainerAppCreateEnv


T = TypeVar("T", bound="ContainerAppCreate")


@_attrs_define
class ContainerAppCreate:
    """
    Attributes:
        name (str):
        plan (ContainerAppCreatePlan):
        device_id (str | Unset): The random id our dashboard keeps in this browser. Only a free app uses it, to keep the
            free plan at one app per person; stored as a keyed hash. Leave it out elsewhere.
        location (str | Unset): A `code` of `listContainers`' `locations`; Nuremberg (`nbg1`) without it.
        port (int | Unset):
        health_path (str | Unset):
        volume (bool | Unset):
        custom_domains (list[str] | Unset):
        git_url (str | Unset): The repository to host. Its git website is asked first, and the request is refused with
            400 before the app exists when the repository cannot be read, is empty or has no such branch. Named together
            with `dockerfile`, its first build starts by itself, once; the same request to `createContainerBuild` within 2
            minutes answers with that build. Without `dockerfile`, send `createContainerBuild` next: we start the build with
            `zinn:auto` only when that request has not arrived after 2 minutes.
        dockerfile (str | Unset): How to build `git_url` - a path in the repository, or `zinn:auto`.
        image (str | Unset): A container image to run instead of a repository. Its first release starts by itself, once;
            the same request to the deploy call within 2 minutes answers with that release.
        git_ref (str | Unset): The branch, tag or commit to look for in `git_url`; without it, the main branch.
        env (ContainerAppCreateEnv | Unset):
        source (ContainerAppCreateSource | Unset): How the app came to exist. The dashboard sends `readme_button` when
            the create form was opened by a "Deploy to Zinn®" README button, and `builder_<tool>` when the app came from an
            AI app builder.
    """

    name: str
    plan: ContainerAppCreatePlan
    device_id: str | Unset = UNSET
    location: str | Unset = UNSET
    port: int | Unset = UNSET
    health_path: str | Unset = UNSET
    volume: bool | Unset = UNSET
    custom_domains: list[str] | Unset = UNSET
    git_url: str | Unset = UNSET
    dockerfile: str | Unset = UNSET
    image: str | Unset = UNSET
    git_ref: str | Unset = UNSET
    env: ContainerAppCreateEnv | Unset = UNSET
    source: ContainerAppCreateSource | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        plan = self.plan.value

        device_id = self.device_id

        location = self.location

        port = self.port

        health_path = self.health_path

        volume = self.volume

        custom_domains: list[str] | Unset = UNSET
        if not isinstance(self.custom_domains, Unset):
            custom_domains = self.custom_domains

        git_url = self.git_url

        dockerfile = self.dockerfile

        image = self.image

        git_ref = self.git_ref

        env: dict[str, Any] | Unset = UNSET
        if not isinstance(self.env, Unset):
            env = self.env.to_dict()

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "plan": plan,
            }
        )
        if device_id is not UNSET:
            field_dict["device_id"] = device_id
        if location is not UNSET:
            field_dict["location"] = location
        if port is not UNSET:
            field_dict["port"] = port
        if health_path is not UNSET:
            field_dict["health_path"] = health_path
        if volume is not UNSET:
            field_dict["volume"] = volume
        if custom_domains is not UNSET:
            field_dict["custom_domains"] = custom_domains
        if git_url is not UNSET:
            field_dict["git_url"] = git_url
        if dockerfile is not UNSET:
            field_dict["dockerfile"] = dockerfile
        if image is not UNSET:
            field_dict["image"] = image
        if git_ref is not UNSET:
            field_dict["git_ref"] = git_ref
        if env is not UNSET:
            field_dict["env"] = env
        if source is not UNSET:
            field_dict["source"] = source

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app_create_env import ContainerAppCreateEnv  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        plan = ContainerAppCreatePlan(d.pop("plan"))

        device_id = d.pop("device_id", UNSET)

        location = d.pop("location", UNSET)

        port = d.pop("port", UNSET)

        health_path = d.pop("health_path", UNSET)

        volume = d.pop("volume", UNSET)

        custom_domains = cast(list[str], d.pop("custom_domains", UNSET))

        git_url = d.pop("git_url", UNSET)

        dockerfile = d.pop("dockerfile", UNSET)

        image = d.pop("image", UNSET)

        git_ref = d.pop("git_ref", UNSET)

        _env = d.pop("env", UNSET)
        env: ContainerAppCreateEnv | Unset
        if isinstance(_env, Unset):
            env = UNSET
        else:
            env = ContainerAppCreateEnv.from_dict(_env)

        _source = d.pop("source", UNSET)
        source: ContainerAppCreateSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = ContainerAppCreateSource(_source)

        container_app_create = cls(
            name=name,
            plan=plan,
            device_id=device_id,
            location=location,
            port=port,
            health_path=health_path,
            volume=volume,
            custom_domains=custom_domains,
            git_url=git_url,
            dockerfile=dockerfile,
            image=image,
            git_ref=git_ref,
            env=env,
            source=source,
        )

        container_app_create.additional_properties = d
        return container_app_create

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
