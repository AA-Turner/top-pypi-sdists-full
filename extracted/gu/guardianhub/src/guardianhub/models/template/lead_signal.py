"""The judge's verdict on lead signals: is a post a real person buying, selling or renting the topic's item?

Registered by name (response_model_name="LeadSignalVerdicts"), so aura-llm validates the judge's answer against this
model, validators included. Kobra (king-of-bots) asks it about the posts its keyword rules let through, and about a
channel's sample before joining it. 20 Dec: keyword rules read username sales, USDT laundering ads, "flash coin"
scams and group welcome bots as buyers and sellers; this is the judgement they could not make.
"""
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from ..registry.registry import register_model

LeadIntent = Literal["buy", "sell", "rent", "none"]
LeadKind = Literal["genuine", "ad", "scam", "bot", "dealer", "news", "off_topic", "other"]


@register_model
class LeadSignalVerdict(BaseModel):
    """The judge's reading of one post."""
    index: int = Field(..., description="The post's number in the list it was given.")
    intent: LeadIntent = Field(
        ..., description="buy, sell or rent when the author wants to trade the topic's item; none otherwise.")
    kind: LeadKind = Field(
        ..., description="genuine: a person or business with a real, specific need or offer for the topic's item. "
                         "ad: a promotion or repeated advertisement. scam: fraud markers (flash coins, laundering, "
                         "guaranteed profit, too-good rates). bot: automated messages (welcomes, price feeds, "
                         "stock alerts). dealer: an exchange desk or shop advertising its service. news: reporting "
                         "or commentary. off_topic: about something else. other: none of these.")
    genuine: bool = Field(
        ..., description="True only when kind is genuine and intent is buy, sell or rent: worth a salesperson's time.")
    confidence: float = Field(..., ge=0.0, le=1.0, description="0-1: how sure the judge is.")
    item: Optional[str] = Field(None, description="What is being traded, as the post says it (e.g. 'RTX 3090 24GB').")
    price: Optional[str] = Field(None, description="The price or rate the post gives, as written.")
    location: Optional[str] = Field(None, description="Where, if the post says.")
    reason: str = Field("", description="One short sentence: why this verdict.")

    @field_validator("intent", "kind", mode="before")
    @classmethod
    def _lower(cls, v: Any, info) -> Any:
        """Models write 'Buy', 'SCAM' or null."""
        if v is None or not str(v).strip():
            return "none" if info.field_name == "intent" else "other"
        return str(v).strip().lower()

    @field_validator("item", "price", "location", "reason", mode="before")
    @classmethod
    def _strings(cls, v: Any, info) -> Any:
        """Numbers as text (a price of 55000); a null reason is empty."""
        if v is None:
            return "" if info.field_name == "reason" else None
        return v if isinstance(v, str) else str(v)

    @field_validator("genuine")
    @classmethod
    def _genuine_needs_trade(cls, v: bool, info) -> bool:
        """A post is genuine only as a real trade: a 'genuine' bot or a genuine post with no intent is not a lead."""
        return bool(v) and info.data.get("kind") == "genuine" and info.data.get("intent") in ("buy", "sell", "rent")


@register_model
class LeadSignalVerdicts(BaseModel):
    """The judge's verdicts on a numbered list of posts, one per post."""
    verdicts: List[LeadSignalVerdict] = Field(default_factory=list, description="One verdict per post, by index.")

    @field_validator("verdicts", mode="before")
    @classmethod
    def _none_is_empty(cls, v: Any) -> Any:
        return [] if v is None else v
