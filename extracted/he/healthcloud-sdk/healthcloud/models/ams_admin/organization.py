"""Strict recursive models for the AMS organization hierarchy."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["OrgChart", "OrgChartAgentNode", "OrgChartDepartmentNode", "OrgChartTeamNode"]


class _OrgChartModel(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)


class OrgChartAgentNode(_OrgChartModel):
    id: StrictStr
    name: StrictStr
    type: StrictStr

    @field_validator("id", "name", "type")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("organization agent fields must be nonblank strings")
        return value


class OrgChartTeamNode(_OrgChartModel):
    id: StrictStr
    name: StrictStr
    agents: list[OrgChartAgentNode]

    @field_validator("id", "name")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("organization team fields must be nonblank strings")
        return value


class OrgChartDepartmentNode(_OrgChartModel):
    id: StrictStr
    name: StrictStr
    teams: list[OrgChartTeamNode]
    departments: list[OrgChartDepartmentNode]

    @field_validator("id", "name")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("organization department fields must be nonblank strings")
        return value


class OrgChart(_OrgChartModel):
    departments: list[OrgChartDepartmentNode]


OrgChartDepartmentNode.model_rebuild()
