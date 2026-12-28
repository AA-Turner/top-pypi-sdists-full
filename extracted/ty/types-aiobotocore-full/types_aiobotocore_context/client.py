"""
Type annotations for context service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_context.client import ContextClient

    session = get_session()
    async with session.create_client("context") as client:
        client: ContextClient
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from types import TracebackType
from typing import Any, overload

from aiobotocore.client import AioBaseClient
from botocore.client import ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import (
    ListAgentContextsPaginator,
    ListChangeSetOperationsPaginator,
    ListChangeSetsPaginator,
    ListConnectionsPaginator,
    ListCurationPoliciesPaginator,
    ListCurationProposalsPaginator,
    ListOntologiesPaginator,
    ListOntologyInductionsPaginator,
    ListTasksPaginator,
    SearchAgentContextPaginator,
    TraverseAgentContextPaginator,
)
from .type_defs import (
    AcceptCurationProposalRequestTypeDef,
    AcceptCurationProposalResponseTypeDef,
    AgenticRetrieveRequestTypeDef,
    AgenticRetrieveResponseTypeDef,
    AgenticRetrieveStreamRequestTypeDef,
    AgenticRetrieveStreamResponseTypeDef,
    AssociateCurationPolicyRequestTypeDef,
    AssociateCurationPolicyResponseTypeDef,
    CancelOntologyInductionRequestTypeDef,
    CancelOntologyInductionResponseTypeDef,
    CancelTaskRequestTypeDef,
    CancelTaskResponseTypeDef,
    CreateAgentContextRequestTypeDef,
    CreateAgentContextResponseTypeDef,
    CreateChangeSetRequestTypeDef,
    CreateChangeSetResponseTypeDef,
    CreateConnectionRequestTypeDef,
    CreateConnectionResponseTypeDef,
    CreateCurationPolicyRequestTypeDef,
    CreateCurationPolicyResponseTypeDef,
    CreateCurationPolicyVersionRequestTypeDef,
    CreateCurationPolicyVersionResponseTypeDef,
    CreateOntologyRequestTypeDef,
    CreateOntologyResponseTypeDef,
    DeleteAgentContextRequestTypeDef,
    DeleteConnectionRequestTypeDef,
    DeleteCurationPolicyRequestTypeDef,
    DeleteOntologyInductionRequestTypeDef,
    DeleteOntologyRequestTypeDef,
    DeleteResourcePolicyRequestTypeDef,
    DisassociateCurationPolicyRequestTypeDef,
    ExecuteSqlRequestTypeDef,
    ExecuteSqlResponseTypeDef,
    GetAgentContextRequestTypeDef,
    GetAgentContextResponseTypeDef,
    GetChangeSetRequestTypeDef,
    GetChangeSetResponseTypeDef,
    GetConnectionRequestTypeDef,
    GetConnectionResponseTypeDef,
    GetCurationPolicyRequestTypeDef,
    GetCurationPolicyResponseTypeDef,
    GetCurationProposalRequestTypeDef,
    GetCurationProposalResponseTypeDef,
    GetOntologyInductionRequestTypeDef,
    GetOntologyInductionResponseTypeDef,
    GetOntologyRequestTypeDef,
    GetOntologyResponseTypeDef,
    GetResourcePolicyRequestTypeDef,
    GetResourcePolicyResponseTypeDef,
    GetTaskRequestTypeDef,
    GetTaskResponseTypeDef,
    ListAgentContextsRequestTypeDef,
    ListAgentContextsResponseTypeDef,
    ListChangeSetOperationsRequestTypeDef,
    ListChangeSetOperationsResponseTypeDef,
    ListChangeSetsRequestTypeDef,
    ListChangeSetsResponseTypeDef,
    ListConnectionsRequestTypeDef,
    ListConnectionsResponseTypeDef,
    ListCurationPoliciesRequestTypeDef,
    ListCurationPoliciesResponseTypeDef,
    ListCurationProposalsRequestTypeDef,
    ListCurationProposalsResponseTypeDef,
    ListOntologiesRequestTypeDef,
    ListOntologiesResponseTypeDef,
    ListOntologyInductionsRequestTypeDef,
    ListOntologyInductionsResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    ListTasksRequestTypeDef,
    ListTasksResponseTypeDef,
    PutResourcePolicyRequestTypeDef,
    PutResourcePolicyResponseTypeDef,
    PutTraceRequestTypeDef,
    PutTraceResponseTypeDef,
    RejectCurationProposalRequestTypeDef,
    RejectCurationProposalResponseTypeDef,
    SearchAgentContextRequestTypeDef,
    SearchAgentContextResponseTypeDef,
    StartOntologyInductionRequestTypeDef,
    StartOntologyInductionResponseTypeDef,
    StartTaskRequestTypeDef,
    StartTaskResponseTypeDef,
    TagResourceRequestTypeDef,
    TraverseAgentContextRequestTypeDef,
    TraverseAgentContextResponseTypeDef,
    UntagResourceRequestTypeDef,
    UpdateAgentContextRequestTypeDef,
    UpdateAgentContextResponseTypeDef,
    UpdateChangeSetRequestTypeDef,
    UpdateChangeSetResponseTypeDef,
    UpdateConnectionRequestTypeDef,
    UpdateConnectionResponseTypeDef,
    UpdateCurationPolicyRequestTypeDef,
    UpdateCurationPolicyResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("ContextClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class ContextClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context.html#Context.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        ContextClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context.html#Context.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#generate_presigned_url)
        """

    async def accept_curation_proposal(
        self, **kwargs: Unpack[AcceptCurationProposalRequestTypeDef]
    ) -> AcceptCurationProposalResponseTypeDef:
        """
        Accepts a curation proposal and applies its change to the agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/accept_curation_proposal.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#accept_curation_proposal)
        """

    async def agentic_retrieve(
        self, **kwargs: Unpack[AgenticRetrieveRequestTypeDef]
    ) -> AgenticRetrieveResponseTypeDef:
        """
        Retrieves ranked context from an agent context for a natural-language question,
        in a single response.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/agentic_retrieve.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#agentic_retrieve)
        """

    async def agentic_retrieve_stream(
        self, **kwargs: Unpack[AgenticRetrieveStreamRequestTypeDef]
    ) -> AgenticRetrieveStreamResponseTypeDef:
        """
        Answers a natural-language question against an agent context and streams the
        work as it happens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/agentic_retrieve_stream.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#agentic_retrieve_stream)
        """

    async def associate_curation_policy(
        self, **kwargs: Unpack[AssociateCurationPolicyRequestTypeDef]
    ) -> AssociateCurationPolicyResponseTypeDef:
        """
        Associates a curation policy with an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/associate_curation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#associate_curation_policy)
        """

    async def cancel_ontology_induction(
        self, **kwargs: Unpack[CancelOntologyInductionRequestTypeDef]
    ) -> CancelOntologyInductionResponseTypeDef:
        """
        Cancels an ontology induction that is still <code>INDUCING</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/cancel_ontology_induction.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#cancel_ontology_induction)
        """

    async def cancel_task(
        self, **kwargs: Unpack[CancelTaskRequestTypeDef]
    ) -> CancelTaskResponseTypeDef:
        """
        Cancels a task that is <code>PENDING</code> or <code>IN_PROGRESS</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/cancel_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#cancel_task)
        """

    async def create_agent_context(
        self, **kwargs: Unpack[CreateAgentContextRequestTypeDef]
    ) -> CreateAgentContextResponseTypeDef:
        """
        Creates an agent context over one or more connections.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#create_agent_context)
        """

    async def create_change_set(
        self, **kwargs: Unpack[CreateChangeSetRequestTypeDef]
    ) -> CreateChangeSetResponseTypeDef:
        """
        Proposes a change to an agent context, as ChangeSetOperation items (the same
        items that ListChangeSetOperations returns), each setting one of
        <code>put</code>, <code>update</code>, or <code>delete</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_change_set.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#create_change_set)
        """

    async def create_connection(
        self, **kwargs: Unpack[CreateConnectionRequestTypeDef]
    ) -> CreateConnectionResponseTypeDef:
        """
        Creates a connection to a data source, such as an AWS Glue Data Catalog, an
        Amazon Bedrock knowledge base, or a third-party data catalog through an AWS
        Glue connection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_connection.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#create_connection)
        """

    async def create_curation_policy(
        self, **kwargs: Unpack[CreateCurationPolicyRequestTypeDef]
    ) -> CreateCurationPolicyResponseTypeDef:
        """
        Creates a curation policy, which decides which changes to an agent context are
        held for review as curation proposals instead of applied automatically.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_curation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#create_curation_policy)
        """

    async def create_curation_policy_version(
        self, **kwargs: Unpack[CreateCurationPolicyVersionRequestTypeDef]
    ) -> CreateCurationPolicyVersionResponseTypeDef:
        """
        Publishes a curation policy's working copy as a new, immutable version.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_curation_policy_version.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#create_curation_policy_version)
        """

    async def create_ontology(
        self, **kwargs: Unpack[CreateOntologyRequestTypeDef]
    ) -> CreateOntologyResponseTypeDef:
        """
        Creates an ontology from an OWL ontology document.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_ontology.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#create_ontology)
        """

    async def delete_agent_context(
        self, **kwargs: Unpack[DeleteAgentContextRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#delete_agent_context)
        """

    async def delete_connection(
        self, **kwargs: Unpack[DeleteConnectionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a connection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_connection.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#delete_connection)
        """

    async def delete_curation_policy(
        self, **kwargs: Unpack[DeleteCurationPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a curation policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_curation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#delete_curation_policy)
        """

    async def delete_ontology(
        self, **kwargs: Unpack[DeleteOntologyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an ontology that you own and all of its versions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_ontology.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#delete_ontology)
        """

    async def delete_ontology_induction(
        self, **kwargs: Unpack[DeleteOntologyInductionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_ontology_induction.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#delete_ontology_induction)
        """

    async def delete_resource_policy(
        self, **kwargs: Unpack[DeleteResourcePolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the resource-based policy from an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_resource_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#delete_resource_policy)
        """

    async def disassociate_curation_policy(
        self, **kwargs: Unpack[DisassociateCurationPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates a curation policy from an agent context, so the agent context
        stops enforcing it.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/disassociate_curation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#disassociate_curation_policy)
        """

    async def execute_sql(
        self, **kwargs: Unpack[ExecuteSqlRequestTypeDef]
    ) -> ExecuteSqlResponseTypeDef:
        """
        Runs one read-only SQL query over the tables of a connection in an agent
        context, and returns the result as typed columns and rows.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/execute_sql.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#execute_sql)
        """

    async def get_agent_context(
        self, **kwargs: Unpack[GetAgentContextRequestTypeDef]
    ) -> GetAgentContextResponseTypeDef:
        """
        Returns an agent context's configuration and status.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_agent_context)
        """

    async def get_change_set(
        self, **kwargs: Unpack[GetChangeSetRequestTypeDef]
    ) -> GetChangeSetResponseTypeDef:
        """
        Returns one change set's metadata: its <code>status</code> and the other fields
        of the change set, without its operations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_change_set.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_change_set)
        """

    async def get_connection(
        self, **kwargs: Unpack[GetConnectionRequestTypeDef]
    ) -> GetConnectionResponseTypeDef:
        """
        Returns a connection's configuration and status.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_connection.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_connection)
        """

    async def get_curation_policy(
        self, **kwargs: Unpack[GetCurationPolicyRequestTypeDef]
    ) -> GetCurationPolicyResponseTypeDef:
        """
        Returns a curation policy's configuration, status, and policy document.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_curation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_curation_policy)
        """

    async def get_curation_proposal(
        self, **kwargs: Unpack[GetCurationProposalRequestTypeDef]
    ) -> GetCurationProposalResponseTypeDef:
        """
        Returns a curation proposal and a summary of the change that it holds for
        review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_curation_proposal.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_curation_proposal)
        """

    async def get_ontology(
        self, **kwargs: Unpack[GetOntologyRequestTypeDef]
    ) -> GetOntologyResponseTypeDef:
        """
        Returns an ontology's status and one of its versions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_ontology.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_ontology)
        """

    async def get_ontology_induction(
        self, **kwargs: Unpack[GetOntologyInductionRequestTypeDef]
    ) -> GetOntologyInductionResponseTypeDef:
        """
        Returns an ontology induction's status, and, once it is a draft, the ontology
        it created.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_ontology_induction.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_ontology_induction)
        """

    async def get_resource_policy(
        self, **kwargs: Unpack[GetResourcePolicyRequestTypeDef]
    ) -> GetResourcePolicyResponseTypeDef:
        """
        Returns the resource-based policy attached to an agent context, with its
        revision ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_resource_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_resource_policy)
        """

    async def get_task(self, **kwargs: Unpack[GetTaskRequestTypeDef]) -> GetTaskResponseTypeDef:
        """
        Returns a task's configuration, status, and results.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_task)
        """

    async def list_agent_contexts(
        self, **kwargs: Unpack[ListAgentContextsRequestTypeDef]
    ) -> ListAgentContextsResponseTypeDef:
        """
        Lists the agent contexts in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_agent_contexts.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_agent_contexts)
        """

    async def list_change_set_operations(
        self, **kwargs: Unpack[ListChangeSetOperationsRequestTypeDef]
    ) -> ListChangeSetOperationsResponseTypeDef:
        """
        Returns what one change set wrote: every operation it holds (the nodes and
        relationships it adds, updates, or deletes), one page at a time, in order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_change_set_operations.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_change_set_operations)
        """

    async def list_change_sets(
        self, **kwargs: Unpack[ListChangeSetsRequestTypeDef]
    ) -> ListChangeSetsResponseTypeDef:
        """
        Lists an agent context's change sets that have the specified
        <code>status</code>, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_change_sets.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_change_sets)
        """

    async def list_connections(
        self, **kwargs: Unpack[ListConnectionsRequestTypeDef]
    ) -> ListConnectionsResponseTypeDef:
        """
        Lists the connections in your account, most recently updated first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_connections.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_connections)
        """

    async def list_curation_policies(
        self, **kwargs: Unpack[ListCurationPoliciesRequestTypeDef]
    ) -> ListCurationPoliciesResponseTypeDef:
        """
        Lists the curation policies in your account, or the ones associated with an
        agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_curation_policies.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_curation_policies)
        """

    async def list_curation_proposals(
        self, **kwargs: Unpack[ListCurationProposalsRequestTypeDef]
    ) -> ListCurationProposalsResponseTypeDef:
        """
        Lists an agent context's curation proposals, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_curation_proposals.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_curation_proposals)
        """

    async def list_ontologies(
        self, **kwargs: Unpack[ListOntologiesRequestTypeDef]
    ) -> ListOntologiesResponseTypeDef:
        """
        Lists the ontologies in your account, with the status of each.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_ontologies.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_ontologies)
        """

    async def list_ontology_inductions(
        self, **kwargs: Unpack[ListOntologyInductionsRequestTypeDef]
    ) -> ListOntologyInductionsResponseTypeDef:
        """
        Lists the ontology inductions in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_ontology_inductions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_ontology_inductions)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Returns the tags on an agent context, connection, curation policy,
        customer-owned ontology, or ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_tags_for_resource)
        """

    async def list_tasks(
        self, **kwargs: Unpack[ListTasksRequestTypeDef]
    ) -> ListTasksResponseTypeDef:
        """
        Lists an agent context's tasks, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_tasks.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#list_tasks)
        """

    async def put_resource_policy(
        self, **kwargs: Unpack[PutResourcePolicyRequestTypeDef]
    ) -> PutResourcePolicyResponseTypeDef:
        """
        Attaches a resource-based policy to an agent context, or replaces the one it
        has.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/put_resource_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#put_resource_policy)
        """

    async def put_trace(self, **kwargs: Unpack[PutTraceRequestTypeDef]) -> PutTraceResponseTypeDef:
        """
        Submits an agent's execution traces so that AWS Context can extract reusable
        knowledge and skills from them.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/put_trace.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#put_trace)
        """

    async def reject_curation_proposal(
        self, **kwargs: Unpack[RejectCurationProposalRequestTypeDef]
    ) -> RejectCurationProposalResponseTypeDef:
        """
        Rejects a curation proposal.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/reject_curation_proposal.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#reject_curation_proposal)
        """

    async def search_agent_context(
        self, **kwargs: Unpack[SearchAgentContextRequestTypeDef]
    ) -> SearchAgentContextResponseTypeDef:
        """
        Searches an agent context for entities matching a query.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/search_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#search_agent_context)
        """

    async def start_ontology_induction(
        self, **kwargs: Unpack[StartOntologyInductionRequestTypeDef]
    ) -> StartOntologyInductionResponseTypeDef:
        """
        Starts an ontology induction, which induces a draft ontology from the documents
        that you provide.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/start_ontology_induction.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#start_ontology_induction)
        """

    async def start_task(
        self, **kwargs: Unpack[StartTaskRequestTypeDef]
    ) -> StartTaskResponseTypeDef:
        """
        Starts a task that imports a data dictionary, verified queries, or ontologies
        into an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/start_task.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#start_task)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds tags to an agent context, connection, curation policy, customer-owned
        ontology, or ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#tag_resource)
        """

    async def traverse_agent_context(
        self, **kwargs: Unpack[TraverseAgentContextRequestTypeDef]
    ) -> TraverseAgentContextResponseTypeDef:
        """
        Returns the neighbors of a seed node in an agent context, each with its
        properties, hop distance, and the edges that connect it to the seed.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/traverse_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#traverse_agent_context)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from an agent context, connection, curation policy, customer-owned
        ontology, or ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#untag_resource)
        """

    async def update_agent_context(
        self, **kwargs: Unpack[UpdateAgentContextRequestTypeDef]
    ) -> UpdateAgentContextResponseTypeDef:
        """
        Updates an agent context's configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_agent_context.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#update_agent_context)
        """

    async def update_change_set(
        self, **kwargs: Unpack[UpdateChangeSetRequestTypeDef]
    ) -> UpdateChangeSetResponseTypeDef:
        """
        Drops operations from a change set that is held for curator review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_change_set.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#update_change_set)
        """

    async def update_connection(
        self, **kwargs: Unpack[UpdateConnectionRequestTypeDef]
    ) -> UpdateConnectionResponseTypeDef:
        """
        Updates a connection's configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_connection.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#update_connection)
        """

    async def update_curation_policy(
        self, **kwargs: Unpack[UpdateCurationPolicyRequestTypeDef]
    ) -> UpdateCurationPolicyResponseTypeDef:
        """
        Updates a curation policy's working copy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_curation_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#update_curation_policy)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_contexts"]
    ) -> ListAgentContextsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_change_set_operations"]
    ) -> ListChangeSetOperationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_change_sets"]
    ) -> ListChangeSetsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_connections"]
    ) -> ListConnectionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_curation_policies"]
    ) -> ListCurationPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_curation_proposals"]
    ) -> ListCurationProposalsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_ontologies"]
    ) -> ListOntologiesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_ontology_inductions"]
    ) -> ListOntologyInductionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_tasks"]
    ) -> ListTasksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["search_agent_context"]
    ) -> SearchAgentContextPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["traverse_agent_context"]
    ) -> TraverseAgentContextPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context.html#Context.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context.html#Context.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_context/client/)
        """
