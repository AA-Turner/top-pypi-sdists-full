import uuid
import datetime
from pydantic import BaseModel, Field, AliasChoices
from typing import Dict, Any, List, Optional


class VectorQueryRequest(BaseModel):
    """Unified Semantic Request - The 'Ask'."""
    query: str = Field(..., description="The semantic intent (e.g., 'Check for DB throttling').")
    n_results: int = Field(5, description="Limit for the top-k nearest neighbors.")
    collection: str = Field("episodes", description="The domain (tools, episodes, lessons).")
    filters: Optional[Dict[str, Any]] = Field(None, description="Metadata filters (e.g., template_id=xyz).")


class VectorQueryResult(BaseModel):
    """The Sovereign Discovery - A single fact/tool from memory."""
    id: str = Field(..., description="The vector store UID.")
    # 🟢 FIX: Accepts document, document_text, or content seamlessly
    content: str = Field(
        ...,
        validation_alias=AliasChoices("document", "document_text", "content"),
        description="The factual text/dossier."
    )
    # 🟢 FIX: Accepts similarity, similarity_score, or distance
    similarity: float = Field(
        0.0,
        validation_alias=AliasChoices("similarity", "similarity_score", "score", "distance"),
        description="Similarity or distance score"
    )
    metadata: Dict[str, Any] = Field(default_factory=dict, description="The 'Why' and 'Where'.")

    @property
    def source_agent(self) -> str:
        return self.metadata.get("agent_id", "system")


class VectorQueryResponse(BaseModel):
    """The High-Fidelity Result Set."""
    results: List[VectorQueryResult] = Field(default_factory=list)
    query_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.datetime.utcnow().isoformat())