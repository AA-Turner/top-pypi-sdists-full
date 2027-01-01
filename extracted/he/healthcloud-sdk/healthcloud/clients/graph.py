from __future__ import annotations

from ..config import Environment
from ..models.base import JsonValue
from ..models.generated.graph import (
    CypherQueryRequest,
    CypherQueryResponse,
    DiagnosticAnalyteDetailsResponse,
    DiagnosticDimensionQuery,
    DiagnosticSpecialtyCount,
    DiagnosticTest,
    DiagnosticTestListQuery,
    DiagnosticTestRelationship,
    DiagnosticTestRelationshipsQuery,
    DiagnosticTestSearchQuery,
    DiagnosticTestSearchResponse,
    DiagnosticTestSystemDetailsResponse,
    DocumentSummarySearchRequest,
    DocumentSummarySearchResponse,
    GetVectorDocumentChunksResponse,
    GraphRagResponse,
    HealthPlanSearchRequest,
    HealthPlanSearchResponse,
    ListVectorCollectionsResponse,
    MedicalConcept,
    MedicalConceptDetailsResponse,
    MedicalConceptFacetedSearchQuery,
    MedicalConceptHierarchyNode,
    MedicalConceptHierarchyQuery,
    MedicalConceptListQuery,
    MedicalConceptRelationship,
    MedicalConceptRelationshipsQuery,
    MedicalConceptSearchRequest,
    MedicalConceptSearchResponse,
    MedicalConceptVocabularyCount,
    PolicyDocument,
    ProviderSearchRequest,
    ProviderSearchResponse,
    VectorDocumentChunksQuery,
    VectorSearchRequest,
    VectorSearchResponse,
)
from .base import TypedClient


class GraphClient(TypedClient):
    """Service client for the HC Graph API.

    Covers the same Graph operations as the npm GraphClient: structured
    search, Cypher, Graph-RAG, medical concepts, policy documents, and
    diagnostic tests.
    """

    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "graph", access_token, timeout, base_url_override=base_url_override)

    def connect(self) -> dict[str, JsonValue]:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    # ─── Providers ──────────────────────────────────────────────────────

    def search_providers(self, request: ProviderSearchRequest) -> ProviderSearchResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else ProviderSearchResponse
        return self.model(response_model, self.post("/graph/providers/search", json=request.to_dict()))

    def search_providers_cypher(self, request: CypherQueryRequest) -> CypherQueryResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else CypherQueryResponse
        return self.model(response_model, self.post("/graph/providers/cypher", json=request.to_dict()))

    # ─── Health Plans ───────────────────────────────────────────────────

    def search_health_plans(self, request: HealthPlanSearchRequest) -> HealthPlanSearchResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else HealthPlanSearchResponse
        return self.model(
            response_model,
            self.post("/graph/health-plans/search", json=request.to_dict()),
        )

    def search_health_plans_cypher(self, request: CypherQueryRequest) -> CypherQueryResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else CypherQueryResponse
        return self.model(response_model, self.post("/graph/health-plans/cypher", json=request.to_dict()))

    # ─── Document Summaries ─────────────────────────────────────────────

    def search_document_summaries(
        self, request: DocumentSummarySearchRequest
    ) -> DocumentSummarySearchResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else DocumentSummarySearchResponse
        return self.model(
            response_model,
            self.post("/graph/document-summaries/search", json=request.to_dict()),
        )

    def search_document_summaries_cypher(self, request: CypherQueryRequest) -> CypherQueryResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else CypherQueryResponse
        return self.model(
            response_model,
            self.post("/graph/document-summaries/cypher", json=request.to_dict()),
        )

    # ─── Medical Concepts ───────────────────────────────────────────────

    def search_medical_concepts(
        self, request: MedicalConceptSearchRequest
    ) -> MedicalConceptSearchResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else MedicalConceptSearchResponse
        return self.model(
            response_model,
            self.post("/graph/medical-concepts/search", json=request.to_dict()),
        )

    def search_medical_concepts_cypher(self, request: CypherQueryRequest) -> CypherQueryResponse | GraphRagResponse:
        response_model = GraphRagResponse if request.rag else CypherQueryResponse
        return self.model(
            response_model,
            self.post("/graph/medical-concepts/cypher", json=request.to_dict()),
        )

    def search_medical_concepts_faceted(
        self,
        query: MedicalConceptFacetedSearchQuery | None = None,
    ) -> MedicalConceptSearchResponse:
        return self.model(
            MedicalConceptSearchResponse,
            self.get("/medical-concepts/search", params=query.to_dict() if query else None),
        )

    def list_medical_concept_vocabularies(self) -> list[MedicalConceptVocabularyCount]:
        result = self.get("/medical-concepts/vocabularies") or []
        return [MedicalConceptVocabularyCount.from_dict(item) for item in result]

    def list_medical_concepts(
        self,
        query: MedicalConceptListQuery | None = None,
    ) -> list[MedicalConcept]:
        result = self.get("/medical-concepts", params=query.to_dict() if query else None) or []
        return [MedicalConcept.from_dict(item) for item in result]

    def get_medical_concept(self, concept_id: str) -> MedicalConceptDetailsResponse:
        return self.model(
            MedicalConceptDetailsResponse,
            self.get(f"/medical-concepts/{concept_id}"),
        )

    def list_medical_concept_relationships(
        self,
        concept_id: str,
        query: MedicalConceptRelationshipsQuery | None = None,
    ) -> list[MedicalConceptRelationship]:
        result = (
            self.get(
                f"/medical-concepts/{concept_id}/relationships",
                params=query.to_dict() if query else None,
            )
            or []
        )
        return [MedicalConceptRelationship.from_dict(item) for item in result]

    def list_medical_concept_ancestors(
        self,
        concept_id: str,
        query: MedicalConceptHierarchyQuery | None = None,
    ) -> list[MedicalConceptHierarchyNode]:
        result = (
            self.get(
                f"/medical-concepts/{concept_id}/ancestors",
                params=query.to_dict() if query else None,
            )
            or []
        )
        return [MedicalConceptHierarchyNode.from_dict(item) for item in result]

    def list_medical_concept_descendants(
        self,
        concept_id: str,
        query: MedicalConceptHierarchyQuery | None = None,
    ) -> list[MedicalConceptHierarchyNode]:
        result = (
            self.get(
                f"/medical-concepts/{concept_id}/descendants",
                params=query.to_dict() if query else None,
            )
            or []
        )
        return [MedicalConceptHierarchyNode.from_dict(item) for item in result]

    # ─── Policy Documents ───────────────────────────────────────────────

    def list_policy_documents(
        self,
        network_id: str | None = None,
        title: str | None = None,
        type: str | None = None,
        payer_key: str | None = None,
        policy_type: str | None = None,
        include_content: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[PolicyDocument]:
        params: dict[str, JsonValue] = {}
        if network_id is not None:
            params["network_id"] = network_id
        if title is not None:
            params["title"] = title
        if type is not None:
            params["type"] = type
        if payer_key is not None:
            params["payer_key"] = payer_key
        if policy_type is not None:
            params["policy_type"] = policy_type
        if include_content:
            params["include_content"] = "true"
        params["limit"] = limit
        params["offset"] = offset
        result = self.get("/documents", params=params)
        if not result:
            return []
        return [PolicyDocument.from_dict(d) for d in result]

    def search_policy_documents(
        self,
        q: str,
        network_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[PolicyDocument]:
        params: dict[str, JsonValue] = {"q": q, "limit": limit, "offset": offset}
        if network_id is not None:
            params["network_id"] = network_id
        result = self.get("/documents/search", params=params)
        if not result:
            return []
        return [PolicyDocument.from_dict(d) for d in result]

    def get_policy_document(self, doc_id: str) -> PolicyDocument | None:
        return self.model(PolicyDocument, self.get(f"/documents/{doc_id}"))

    # ─── Diagnostic Tests ───────────────────────────────────────────────

    def search_diagnostic_tests(self, query: DiagnosticTestSearchQuery | None = None) -> DiagnosticTestSearchResponse:
        return self.model(
            DiagnosticTestSearchResponse,
            self.get("/diagnostic-tests/search", params=query.to_dict() if query else None),
        )

    def list_diagnostic_specialties(self) -> list[DiagnosticSpecialtyCount]:
        result = self.get("/diagnostic-tests/specialties") or []
        return [DiagnosticSpecialtyCount.from_dict(item) for item in result]

    def get_diagnostic_analyte(
        self, analyte_id: str, query: DiagnosticDimensionQuery | None = None
    ) -> DiagnosticAnalyteDetailsResponse:
        return self.model(
            DiagnosticAnalyteDetailsResponse,
            self.get(
                f"/diagnostic-tests/analytes/{analyte_id}",
                params=query.to_dict() if query else None,
            ),
        )

    def get_diagnostic_test_system(
        self, test_system_id: str, query: DiagnosticDimensionQuery | None = None
    ) -> DiagnosticTestSystemDetailsResponse:
        return self.model(
            DiagnosticTestSystemDetailsResponse,
            self.get(
                f"/diagnostic-tests/test-systems/{test_system_id}",
                params=query.to_dict() if query else None,
            ),
        )

    def list_diagnostic_tests(self, query: DiagnosticTestListQuery | None = None) -> list[DiagnosticTest]:
        result = self.get("/diagnostic-tests", params=query.to_dict() if query else None) or []
        return [DiagnosticTest.from_dict(item) for item in result]

    def get_diagnostic_test(self, test_id: str) -> DiagnosticTest:
        return self.model(DiagnosticTest, self.get(f"/diagnostic-tests/{test_id}"))

    def list_diagnostic_test_relationships(
        self,
        test_id: str,
        query: DiagnosticTestRelationshipsQuery | None = None,
    ) -> list[DiagnosticTestRelationship]:
        result = (
            self.get(
                f"/diagnostic-tests/{test_id}/relationships",
                params=query.to_dict() if query else None,
            )
            or []
        )
        return [DiagnosticTestRelationship.from_dict(item) for item in result]

    # ─── Vector search (Milvus) ───────────────────────────────────────────
    #
    # The semantic tier, alongside the keyword (Algolia) and graph (Neo4j)
    # reads above. Searching the payer-policy collection requires
    # ``payer_key``: that corpus is partitioned by payer, so one search only
    # ever returns one payer's policies.

    def vector_search_documents(self, request: VectorSearchRequest) -> VectorSearchResponse:
        return self.model(VectorSearchResponse, self.post("/graph/vector/search", json=request.to_dict()))

    def list_vector_collections(self) -> ListVectorCollectionsResponse:
        return self.model(ListVectorCollectionsResponse, self.get("/graph/vector/collections"))

    def get_vector_document_chunks(
        self,
        doc_id: str,
        query: VectorDocumentChunksQuery | None = None,
    ) -> GetVectorDocumentChunksResponse:
        return self.model(
            GetVectorDocumentChunksResponse,
            self.get(
                f"/graph/vector/documents/{doc_id}",
                params=query.to_dict() if query else None,
            ),
        )
