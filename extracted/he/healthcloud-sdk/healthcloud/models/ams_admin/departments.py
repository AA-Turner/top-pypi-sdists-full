"""Strict read models for the AMS department contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictBool, StrictStr, field_validator

__all__ = ["Department", "DepartmentEvaluation"]


class _DepartmentModel(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)


class DepartmentEvaluation(_DepartmentModel):
    required_eval_suite_ids: list[StrictStr]

    @field_validator("required_eval_suite_ids")
    @classmethod
    def _nonblank_suite_ids(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("required evaluation suite IDs must be nonblank strings")
        return value


class Department(_DepartmentModel):
    id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    created_date: StrictStr
    name: StrictStr
    description: StrictStr | None = None
    active: StrictBool
    parent_department_id: StrictStr | None = None
    key: StrictStr | None = None
    evaluation: DepartmentEvaluation

    @field_validator("id", "tenant_id", "created_by_user_id", "created_at", "updated_at", "created_date", "name")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required department fields must be nonblank strings")
        return value
