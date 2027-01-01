from __future__ import annotations

from ..config import Environment
from ..models.generated.assistant import (
    ChatRequest,
    ChatResponse,
    ClassifyRequest,
    ClassifyResponse,
    ListAssistantActionsResponse,
    ListKnowledgeResponse,
    OcrRequest,
    OcrResponse,
    SearchKnowledgeResponse,
)
from .base import TypedClient


class AssistantClient(TypedClient):
    def __init__(self, environment: Environment, timeout: float = 30.0, *, base_url_override: str | None = None):
        super().__init__(environment, "patient", None, timeout, base_url_override=base_url_override)

    def classify(self, text: str) -> ClassifyResponse | None:
        request = ClassifyRequest(text=text)
        return self.model(ClassifyResponse, self.post("/assistant/classify", auth=False, json=request.to_dict()))

    def chat(self, message: str) -> ChatResponse | None:
        request = ChatRequest(message=message)
        return self.model(ChatResponse, self.post("/assistant/chat", auth=False, json=request.to_dict()))

    def ocr(self, image: str) -> OcrResponse | None:
        request = OcrRequest(image=image)
        return self.model(OcrResponse, self.post("/assistant/ocr", auth=False, json=request.to_dict()))

    def ocr_insurance(self, image: str) -> OcrResponse | None:
        """OCR an insurance card (front of card).

        Mirrors :meth:`ocr` but targets the dedicated
        ``POST /assistant/ocr-insurance`` route, which returns a 10-key
        insurance-card schema (``MemberID``, ``GroupNumber``, ``PlanName``,
        ``InsurerName``, ``FirstName``, ``LastName``, ``EffectiveDate``,
        ``RxBIN``, ``RxPCN``, ``RxGRP``). Same wire envelope as :meth:`ocr`.
        """
        request = OcrRequest(image=image)
        return self.model(OcrResponse, self.post("/assistant/ocr-insurance", auth=False, json=request.to_dict()))

    def knowledge(self, collection: str | None = None) -> ListKnowledgeResponse | None:
        return self.model(
            ListKnowledgeResponse,
            self.get("/assistant/knowledge", auth=False, params={"collection": collection} if collection else None),
        )

    def knowledge_search(self, q: str, limit: int = 5) -> SearchKnowledgeResponse | None:
        return self.model(
            SearchKnowledgeResponse,
            self.get("/assistant/knowledge/search", auth=False, params={"q": q, "limit": limit}),
        )

    def actions(self) -> ListAssistantActionsResponse | None:
        return self.model(ListAssistantActionsResponse, self.get("/assistant/actions", auth=False))
