from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional

from ..base import ApiModel


KnowledgeCollection = Literal["screening", "ppe", "sample_collection", "field_ops"]


@dataclass
class ClassifyRequest(ApiModel):
    text: str


@dataclass
class ClassifyResponse(ApiModel):
    action: Optional[str] = None


@dataclass
class ChatRequest(ApiModel):
    message: str


@dataclass
class ChatCitation(ApiModel):
    id: str
    title: str
    collection: str


@dataclass
class ChatSuggestedAction(ApiModel):
    id: str
    label: str


@dataclass
class ChatResponse(ApiModel):
    answer: str
    citations: List[ChatCitation] = field(default_factory=list)
    suggested_actions: List[ChatSuggestedAction] = field(default_factory=list)
    disclaimer: Optional[str] = None


@dataclass
class OcrRequest(ApiModel):
    #: ``image`` must be a full data URI (``data:image/jpeg;base64,...``).
    image: str


@dataclass
class OcrResponse(ApiModel):
    type: Optional[str] = None
    ok: Optional[bool] = None
    # OCR ``fields`` payload has no published schema; a flat string dict is the
    # documented fallback shape (mirrors the TS SDK ``OcrFields``).
    fields: Optional[Dict[str, str]] = None
    error: Optional[str] = None


@dataclass
class KnowledgeCollectionSummary(ApiModel):
    id: str
    name: str


@dataclass
class KnowledgeEntrySummary(ApiModel):
    id: str
    collection: str
    title: str
    tags: List[str] = field(default_factory=list)


@dataclass
class ListKnowledgeResponse(ApiModel):
    collections: List[KnowledgeCollectionSummary] = field(default_factory=list)
    entries: List[KnowledgeEntrySummary] = field(default_factory=list)
    total: int = 0


@dataclass
class KnowledgeSearchResult(ApiModel):
    id: str
    collection: str
    title: str
    body: str
    tags: List[str] = field(default_factory=list)


@dataclass
class SearchKnowledgeResponse(ApiModel):
    query: str
    results: List[KnowledgeSearchResult] = field(default_factory=list)
    total: int = 0


@dataclass
class AssistantAction(ApiModel):
    id: str
    label: str


@dataclass
class ListAssistantActionsResponse(ApiModel):
    actions: List[AssistantAction] = field(default_factory=list)
    total: int = 0
