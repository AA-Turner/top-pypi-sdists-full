"""
API routes configuration for the xpander.ai SDK.

This module defines all API endpoint paths used by the xpander.ai SDK for
autonomous agent management, task operations, and knowledge base interactions.
"""

from enum import Enum


class APIRoute(str, Enum):
    """
        Enumeration of API endpoints for xpander.ai services.

        This class defines the paths for interacting with various APIs, including
        agents, tasks, and knowledge bases, standardizing route management across
    the SDK.

        Attributes include paths for listing, retrieving, creating, updating,
    and deleting resources.

        Example:
            >>> route = APIRoute.ListAgent
            >>> print(route)  # Outputs: /agents/list
    """

    # Agents Endpoints
    ListAgent = "/agents/list"
    GetAgent = "/agents/{agent_id}"
    CheckAgentLLMEligibility = "/agents/{agent_id}/llm_preflight"
    GetTurnCustomLLMEndpoint = "/agents/{agent_id}/custom-llm-endpoint/{task_id}"
    TakeLLMGatewayRoute = "/agents/{agent_id}/llm-gateway-route/{task_id}"
    TakeRunFetchKey = "/agents/{agent_id}/sso-fetch/{task_id}"
    GetStreamingSpec = "/agents/{agent_id}/streaming_spec"
    SyncLocalTools = "/agents/{agent_id}/sync_local_tools"
    GetAgentConnectionString = "/agents/{agent_id}/db"
    InvokeTool = "/agents/{agent_id}/operations/{tool_id}"
    ToolApprovalCheck = "/agents/{agent_id}/tool-approvals/check"
    ToolApprovalStatus = "/agents/{agent_id}/tool-approvals/{request_id}"
    A2ATool = "/agents/{agent_id}/a2a/{registry_id}"
    A2ACall = "/agents/{agent_id}/a2a/{registry_id}/call"

    # Tasks Endpoints
    ListTasks = "/agent-execution/executions/history/{agent_id}"
    ListUserTasks = "/agent-execution/executions/history/user/{user_id}"
    GetTask = "/agent-execution/{task_id}/status"
    GetTaskActivityLog = "/activity/{agent_id}/{task_id}"
    TaskCrud = "/agent-execution/{agent_or_task_id}"
    UpdateTask = "/agent-execution/{task_id}/update"
    ReportExternalTask = "/agent-execution/{agent_id}/report_task"
    ReportExecutionMetrics = "/agents-metrics/{agent_id}/execution"
    PushExecutionEventToQueue = "/agent-execution/{task_id}/events/push"
    TaskPendingToolApprovals = "/agent-execution/{task_id}/tool-approvals"
    TaskToolApprovalDecision = (
        "/agent-execution/{task_id}/tool-approvals/{request_id}/decision"
    )

    # Workflow run records and signed approvals (the engine's own calls, platform key only)
    WorkflowRunRecords = "/workflow-runs/records"
    WorkflowRunRecord = "/workflow-runs/records/{record_id}"
    WorkflowApprovals = "/workflow-runs/approvals"
    WorkflowApprovalCancel = "/workflow-runs/approvals/{approval_id}/cancel"

    # Knowledge Bases Endpoints
    ListKnowledgeBases = "/knowledge_bases"
    CreateKnowledgeBase = "/knowledge_bases/create"
    DeleteKnowledgeBase = "/knowledge_bases/{knowledge_base_id}/erase"
    ListKnowledgeBaseDocuments = "/knowledge_bases/{knowledge_base_id}/list"
    KnowledgeBaseDocumentsCrud = "/knowledge_bases/{knowledge_base_id}"
    GetKnowledgeBaseDetails = "/knowledge_bases/{knowledge_base_id}/details"

    # Company Brain Endpoints (served relative to the brain's base URL, see
    # modules/brain/utils/endpoint.py)
    BrainAsk = "/brain/ask"
    BrainRead = "/brain/read"
    BrainVisibility = "/brain/visibility"
    BrainMe = "/brain/me"
    BrainSettings = "/brain/settings"
    BrainCollections = "/brain/collections"
    BrainCollection = "/brain/collections/{collection_id}"
    BrainCollectionDocuments = "/brain/collections/{collection_id}/documents"
    BrainDocument = "/brain/documents/{document_id}"
    BrainDocumentVersions = "/brain/documents/{document_id}/versions"
    BrainDocumentCurrentVersion = (
        "/brain/documents/{document_id}/versions/{version_id}/current"
    )
    BrainDocumentChunks = "/brain/documents/{document_id}/chunks"
    BrainBrains = "/brain/brains"
    BrainBrain = "/brain/brains/{brain_id}"
    BrainBrainContents = "/brain/brains/{brain_id}/contents"
    BrainBrainContent = "/brain/brains/{brain_id}/contents/{content_id}"
    BrainAgentBrains = "/brain/agents/{agent_id}/brains"
    BrainFacts = "/brain/facts"
    BrainFact = "/brain/facts/{fact_id}"
    BrainFactApprove = "/brain/facts/{fact_id}/approve"
    BrainFactReject = "/brain/facts/{fact_id}/reject"
    BrainSources = "/brain/sources"
    BrainSource = "/brain/sources/{source_id}"
    BrainSourceConnection = "/brain/sources/{source_id}/connection"

    # MCP Auth
    GetUserMCPAuthToken = "/mcp_auth/{agent_id}/{user_id}/get_token"
    GetMCPExtCredentials = "/mcp_auth/{agent_id}/{user_id}/ext_credentials"

    # Tools
    GetOrInvokeToolById = "/tools/{tool_id}"
    GetOrInvokeToolByUUID = "/tools/{connector_id}_{tool_id}"
    ExecuteCodeInWorkspace = "/tools/{task_id}/xp-code-executor"
    ResolveDynamicPrompt = "/tools/{agent_id}/dynamic-prompt"
    ResolveChannelPresence = "/tools/{agent_id}/channel-presence"
    # Org segment is appended by Configuration.get_full_url, same as the routes above.
    MediaExtract = "/media/extract"

    # HITL (Human-in-the-Loop)
    HITLRequest = "/hitl/request"
    HITLApprove = "/hitl/{task_id}/approve"
    HITLReject = "/hitl/{task_id}/reject"

    # Metadata
    GetOrgDefaultLLMExtraHeaders = "/metadata/default_llm_extra_headers"
    GetAPIKeyAllowance = "/metadata/api_key_allowance"

    # Agentic context
    GetOrSetAgenticContext = "/agentic_context/{agent_id}"

    # User/agent memories
    UserMemories = "/memories/{agent_id}"

    # Workspace
    WorkspaceToolInvoke = "/workspace/{agent_id}/tools/{tool_name}"

    # Summarizer
    RunSummarizer = "/summarizer/run"

    def __str__(self) -> str:
        return str(self.value)

    def __repr__(self) -> str:
        return str(self.value)
