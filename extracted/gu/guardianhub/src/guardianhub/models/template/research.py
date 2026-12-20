"""Answers validated by name (response_model_name), so aura-llm checks them against the real model, validators
included, instead of a schema-built copy without them."""
from typing import Any, List

from pydantic import BaseModel, Field, field_validator

from ..registry.registry import register_model


@register_model
class ResearchFindings(BaseModel):
    """What the LLM returns for a research question (research-service: research, consult)."""
    answer: str = Field(..., description="Direct answer to the question, grounded only in the sources.")
    confidence: float = Field(..., ge=0.0, le=1.0,
                              description="0-1: how well the sources support the answer (0.2 or less if they barely do).")
    cited_urls: List[str] = Field(default_factory=list, description="URLs of the sources the answer relies on.")
    gaps: List[str] = Field(default_factory=list, description="What the sources did not settle.")

    @field_validator("cited_urls", "gaps", mode="before")
    @classmethod
    def _none_is_empty(cls, v: Any) -> Any:
        """Models write null for an empty list (19 Dec, testing3, YO_Mission__SFLV561G2: every answer failed)."""
        return [] if v is None else v
