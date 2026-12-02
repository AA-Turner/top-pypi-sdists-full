from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_app_kind import AgentAppKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgentApp")


@_attrs_define
class AgentApp:
    """
    Attributes:
        code (str):
        name (str):
        version (str):
        licence (str):
        upstream (str):
        min_memory_mb (int):
        has_login_secret (bool): Whether `revealAgentLogin` has a token or password to show for this app.
        kind (AgentAppKind | Unset): `agent` runs on a Zinn® Agents plan; `environment` is a one-click AI environment
            (JupyterLab with Python and PyTorch on CPU) that runs only on a Zinn® AI Hosting plan granting
            `ai_environments`. A slot runs only apps whose `kind` equals its `app_kind`.
    """

    code: str
    name: str
    version: str
    licence: str
    upstream: str
    min_memory_mb: int
    has_login_secret: bool
    kind: AgentAppKind | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        version = self.version

        licence = self.licence

        upstream = self.upstream

        min_memory_mb = self.min_memory_mb

        has_login_secret = self.has_login_secret

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "version": version,
                "licence": licence,
                "upstream": upstream,
                "min_memory_mb": min_memory_mb,
                "has_login_secret": has_login_secret,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        version = d.pop("version")

        licence = d.pop("licence")

        upstream = d.pop("upstream")

        min_memory_mb = d.pop("min_memory_mb")

        has_login_secret = d.pop("has_login_secret")

        _kind = d.pop("kind", UNSET)
        kind: AgentAppKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AgentAppKind(_kind)

        agent_app = cls(
            code=code,
            name=name,
            version=version,
            licence=licence,
            upstream=upstream,
            min_memory_mb=min_memory_mb,
            has_login_secret=has_login_secret,
            kind=kind,
        )

        agent_app.additional_properties = d
        return agent_app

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
