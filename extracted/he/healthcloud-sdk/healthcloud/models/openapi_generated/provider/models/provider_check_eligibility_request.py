"""Source-owned compatibility for a canonical closed empty-object schema.

OpenAPI Generator 7.24 omits this model. Do not edit generated copies.
"""

from pydantic import BaseModel, ConfigDict


class ProviderCheckEligibilityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    def to_dict(self):
        return self.model_dump()

    @classmethod
    def from_dict(cls, value):
        return cls.model_validate(value)
