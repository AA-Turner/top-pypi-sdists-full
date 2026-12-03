"""
Type annotations for context service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_context.client import ContextClient

    session = Session()
    client: ContextClient = session.client("context")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any, overload

from botocore.client import BaseClient, ClientMeta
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
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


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


class ContextClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context.html#Context.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        ContextClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context.html#Context.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#generate_presigned_url)
        """

    def accept_curation_proposal(
        self, **kwargs: Unpack[AcceptCurationProposalRequestTypeDef]
    ) -> AcceptCurationProposalResponseTypeDef:
        """
        Accepts a curation proposal and applies its change to the agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/accept_curation_proposal.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#accept_curation_proposal)
        """

    def agentic_retrieve(
        self, **kwargs: Unpack[AgenticRetrieveRequestTypeDef]
    ) -> AgenticRetrieveResponseTypeDef:
        """
        Retrieves ranked context from an agent context for a natural-language question,
        in a single response.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/agentic_retrieve.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#agentic_retrieve)
        """

    def agentic_retrieve_stream(
        self, **kwargs: Unpack[AgenticRetrieveStreamRequestTypeDef]
    ) -> AgenticRetrieveStreamResponseTypeDef:
        """
        Answers a natural-language question against an agent context and streams the
        work as it happens.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/agentic_retrieve_stream.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#agentic_retrieve_stream)
        """

    def associate_curation_policy(
        self, **kwargs: Unpack[AssociateCurationPolicyRequestTypeDef]
    ) -> AssociateCurationPolicyResponseTypeDef:
        """
        Associates a curation policy with an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/associate_curation_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#associate_curation_policy)
        """

    def cancel_ontology_induction(
        self, **kwargs: Unpack[CancelOntologyInductionRequestTypeDef]
    ) -> CancelOntologyInductionResponseTypeDef:
        """
        Cancels an ontology induction that is still <code>INDUCING</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/cancel_ontology_induction.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#cancel_ontology_induction)
        """

    def cancel_task(self, **kwargs: Unpack[CancelTaskRequestTypeDef]) -> CancelTaskResponseTypeDef:
        """
        Cancels a task that is <code>PENDING</code> or <code>IN_PROGRESS</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/cancel_task.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#cancel_task)
        """

    def create_agent_context(
        self, **kwargs: Unpack[CreateAgentContextRequestTypeDef]
    ) -> CreateAgentContextResponseTypeDef:
        """
        Creates an agent context over one or more connections.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_agent_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#create_agent_context)
        """

    def create_change_set(
        self, **kwargs: Unpack[CreateChangeSetRequestTypeDef]
    ) -> CreateChangeSetResponseTypeDef:
        """
        Proposes a change to an agent context, as ChangeSetOperation items (the same
        items that ListChangeSetOperations returns), each setting one of
        <code>put</code>, <code>update</code>, or <code>delete</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_change_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#create_change_set)
        """

    def create_connection(
        self, **kwargs: Unpack[CreateConnectionRequestTypeDef]
    ) -> CreateConnectionResponseTypeDef:
        """
        Creates a connection to a data source, such as an AWS Glue Data Catalog, an
        Amazon Bedrock knowledge base, or a third-party data catalog through an AWS
        Glue connection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#create_connection)
        """

    def create_curation_policy(
        self, **kwargs: Unpack[CreateCurationPolicyRequestTypeDef]
    ) -> CreateCurationPolicyResponseTypeDef:
        """
        Creates a curation policy, which decides which changes to an agent context are
        held for review as curation proposals instead of applied automatically.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_curation_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#create_curation_policy)
        """

    def create_curation_policy_version(
        self, **kwargs: Unpack[CreateCurationPolicyVersionRequestTypeDef]
    ) -> CreateCurationPolicyVersionResponseTypeDef:
        """
        Publishes a curation policy's working copy as a new, immutable version.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_curation_policy_version.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#create_curation_policy_version)
        """

    def create_ontology(
        self, **kwargs: Unpack[CreateOntologyRequestTypeDef]
    ) -> CreateOntologyResponseTypeDef:
        """
        Creates an ontology from an OWL ontology document.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/create_ontology.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#create_ontology)
        """

    def delete_agent_context(
        self, **kwargs: Unpack[DeleteAgentContextRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_agent_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#delete_agent_context)
        """

    def delete_connection(self, **kwargs: Unpack[DeleteConnectionRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes a connection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#delete_connection)
        """

    def delete_curation_policy(
        self, **kwargs: Unpack[DeleteCurationPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a curation policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_curation_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#delete_curation_policy)
        """

    def delete_ontology(self, **kwargs: Unpack[DeleteOntologyRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes an ontology that you own and all of its versions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_ontology.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#delete_ontology)
        """

    def delete_ontology_induction(
        self, **kwargs: Unpack[DeleteOntologyInductionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes an ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_ontology_induction.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#delete_ontology_induction)
        """

    def delete_resource_policy(
        self, **kwargs: Unpack[DeleteResourcePolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Removes the resource-based policy from an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/delete_resource_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#delete_resource_policy)
        """

    def disassociate_curation_policy(
        self, **kwargs: Unpack[DisassociateCurationPolicyRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Disassociates a curation policy from an agent context, so the agent context
        stops enforcing it.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/disassociate_curation_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#disassociate_curation_policy)
        """

    def execute_sql(self, **kwargs: Unpack[ExecuteSqlRequestTypeDef]) -> ExecuteSqlResponseTypeDef:
        """
        Runs one read-only SQL query over the tables of a connection in an agent
        context, and returns the result as typed columns and rows.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/execute_sql.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#execute_sql)
        """

    def get_agent_context(
        self, **kwargs: Unpack[GetAgentContextRequestTypeDef]
    ) -> GetAgentContextResponseTypeDef:
        """
        Returns an agent context's configuration and status.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_agent_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_agent_context)
        """

    def get_change_set(
        self, **kwargs: Unpack[GetChangeSetRequestTypeDef]
    ) -> GetChangeSetResponseTypeDef:
        """
        Returns one change set's metadata: its <code>status</code> and the other fields
        of the change set, without its operations.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_change_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_change_set)
        """

    def get_connection(
        self, **kwargs: Unpack[GetConnectionRequestTypeDef]
    ) -> GetConnectionResponseTypeDef:
        """
        Returns a connection's configuration and status.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_connection)
        """

    def get_curation_policy(
        self, **kwargs: Unpack[GetCurationPolicyRequestTypeDef]
    ) -> GetCurationPolicyResponseTypeDef:
        """
        Returns a curation policy's configuration, status, and policy document.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_curation_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_curation_policy)
        """

    def get_curation_proposal(
        self, **kwargs: Unpack[GetCurationProposalRequestTypeDef]
    ) -> GetCurationProposalResponseTypeDef:
        """
        Returns a curation proposal and a summary of the change that it holds for
        review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_curation_proposal.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_curation_proposal)
        """

    def get_ontology(
        self, **kwargs: Unpack[GetOntologyRequestTypeDef]
    ) -> GetOntologyResponseTypeDef:
        """
        Returns an ontology's status and one of its versions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_ontology.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_ontology)
        """

    def get_ontology_induction(
        self, **kwargs: Unpack[GetOntologyInductionRequestTypeDef]
    ) -> GetOntologyInductionResponseTypeDef:
        """
        Returns an ontology induction's status, and, once it is a draft, the ontology
        it created.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_ontology_induction.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_ontology_induction)
        """

    def get_resource_policy(
        self, **kwargs: Unpack[GetResourcePolicyRequestTypeDef]
    ) -> GetResourcePolicyResponseTypeDef:
        """
        Returns the resource-based policy attached to an agent context, with its
        revision ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_resource_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_resource_policy)
        """

    def get_task(self, **kwargs: Unpack[GetTaskRequestTypeDef]) -> GetTaskResponseTypeDef:
        """
        Returns a task's configuration, status, and results.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_task.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_task)
        """

    def list_agent_contexts(
        self, **kwargs: Unpack[ListAgentContextsRequestTypeDef]
    ) -> ListAgentContextsResponseTypeDef:
        """
        Lists the agent contexts in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_agent_contexts.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_agent_contexts)
        """

    def list_change_set_operations(
        self, **kwargs: Unpack[ListChangeSetOperationsRequestTypeDef]
    ) -> ListChangeSetOperationsResponseTypeDef:
        """
        Returns what one change set wrote: every operation it holds (the nodes and
        relationships it adds, updates, or deletes), one page at a time, in order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_change_set_operations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_change_set_operations)
        """

    def list_change_sets(
        self, **kwargs: Unpack[ListChangeSetsRequestTypeDef]
    ) -> ListChangeSetsResponseTypeDef:
        """
        Lists an agent context's change sets that have the specified
        <code>status</code>, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_change_sets.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_change_sets)
        """

    def list_connections(
        self, **kwargs: Unpack[ListConnectionsRequestTypeDef]
    ) -> ListConnectionsResponseTypeDef:
        """
        Lists the connections in your account, most recently updated first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_connections.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_connections)
        """

    def list_curation_policies(
        self, **kwargs: Unpack[ListCurationPoliciesRequestTypeDef]
    ) -> ListCurationPoliciesResponseTypeDef:
        """
        Lists the curation policies in your account, or the ones associated with an
        agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_curation_policies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_curation_policies)
        """

    def list_curation_proposals(
        self, **kwargs: Unpack[ListCurationProposalsRequestTypeDef]
    ) -> ListCurationProposalsResponseTypeDef:
        """
        Lists an agent context's curation proposals, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_curation_proposals.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_curation_proposals)
        """

    def list_ontologies(
        self, **kwargs: Unpack[ListOntologiesRequestTypeDef]
    ) -> ListOntologiesResponseTypeDef:
        """
        Lists the ontologies in your account, with the status of each.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_ontologies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_ontologies)
        """

    def list_ontology_inductions(
        self, **kwargs: Unpack[ListOntologyInductionsRequestTypeDef]
    ) -> ListOntologyInductionsResponseTypeDef:
        """
        Lists the ontology inductions in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_ontology_inductions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_ontology_inductions)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Returns the tags on an agent context, connection, curation policy,
        customer-owned ontology, or ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_tags_for_resource)
        """

    def list_tasks(self, **kwargs: Unpack[ListTasksRequestTypeDef]) -> ListTasksResponseTypeDef:
        """
        Lists an agent context's tasks, newest first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/list_tasks.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#list_tasks)
        """

    def put_resource_policy(
        self, **kwargs: Unpack[PutResourcePolicyRequestTypeDef]
    ) -> PutResourcePolicyResponseTypeDef:
        """
        Attaches a resource-based policy to an agent context, or replaces the one it
        has.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/put_resource_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#put_resource_policy)
        """

    def put_trace(self, **kwargs: Unpack[PutTraceRequestTypeDef]) -> PutTraceResponseTypeDef:
        """
        Submits an agent's execution traces so that AWS Context can extract reusable
        knowledge and skills from them.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/put_trace.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#put_trace)
        """

    def reject_curation_proposal(
        self, **kwargs: Unpack[RejectCurationProposalRequestTypeDef]
    ) -> RejectCurationProposalResponseTypeDef:
        """
        Rejects a curation proposal.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/reject_curation_proposal.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#reject_curation_proposal)
        """

    def search_agent_context(
        self, **kwargs: Unpack[SearchAgentContextRequestTypeDef]
    ) -> SearchAgentContextResponseTypeDef:
        """
        Searches an agent context for entities matching a query.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/search_agent_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#search_agent_context)
        """

    def start_ontology_induction(
        self, **kwargs: Unpack[StartOntologyInductionRequestTypeDef]
    ) -> StartOntologyInductionResponseTypeDef:
        """
        Starts an ontology induction, which induces a draft ontology from the documents
        that you provide.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/start_ontology_induction.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#start_ontology_induction)
        """

    def start_task(self, **kwargs: Unpack[StartTaskRequestTypeDef]) -> StartTaskResponseTypeDef:
        """
        Starts a task that imports a data dictionary, verified queries, or ontologies
        into an agent context.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/start_task.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#start_task)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds tags to an agent context, connection, curation policy, customer-owned
        ontology, or ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#tag_resource)
        """

    def traverse_agent_context(
        self, **kwargs: Unpack[TraverseAgentContextRequestTypeDef]
    ) -> TraverseAgentContextResponseTypeDef:
        """
        Returns the neighbors of a seed node in an agent context, each with its
        properties, hop distance, and the edges that connect it to the seed.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/traverse_agent_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#traverse_agent_context)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from an agent context, connection, curation policy, customer-owned
        ontology, or ontology induction.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#untag_resource)
        """

    def update_agent_context(
        self, **kwargs: Unpack[UpdateAgentContextRequestTypeDef]
    ) -> UpdateAgentContextResponseTypeDef:
        """
        Updates an agent context's configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_agent_context.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#update_agent_context)
        """

    def update_change_set(
        self, **kwargs: Unpack[UpdateChangeSetRequestTypeDef]
    ) -> UpdateChangeSetResponseTypeDef:
        """
        Drops operations from a change set that is held for curator review.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_change_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#update_change_set)
        """

    def update_connection(
        self, **kwargs: Unpack[UpdateConnectionRequestTypeDef]
    ) -> UpdateConnectionResponseTypeDef:
        """
        Updates a connection's configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#update_connection)
        """

    def update_curation_policy(
        self, **kwargs: Unpack[UpdateCurationPolicyRequestTypeDef]
    ) -> UpdateCurationPolicyResponseTypeDef:
        """
        Updates a curation policy's working copy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/update_curation_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#update_curation_policy)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_agent_contexts"]
    ) -> ListAgentContextsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_change_set_operations"]
    ) -> ListChangeSetOperationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_change_sets"]
    ) -> ListChangeSetsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_connections"]
    ) -> ListConnectionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_curation_policies"]
    ) -> ListCurationPoliciesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_curation_proposals"]
    ) -> ListCurationProposalsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_ontologies"]
    ) -> ListOntologiesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_ontology_inductions"]
    ) -> ListOntologyInductionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_tasks"]
    ) -> ListTasksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["search_agent_context"]
    ) -> SearchAgentContextPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["traverse_agent_context"]
    ) -> TraverseAgentContextPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/context/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_context/client/#get_paginator)
        """
