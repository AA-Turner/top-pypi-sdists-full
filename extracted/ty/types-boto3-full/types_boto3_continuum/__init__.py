"""
Main interface for continuum service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_continuum/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_continuum import (
        Client,
        CodeScanSucceededWaiter,
        ContinuumClient,
        ListAssociatedCollectorsPaginator,
        ListAssociatedEnvironmentsPaginator,
        ListCodeFindingsPaginator,
        ListCodeIssueArtifactsPaginator,
        ListCodeIssuesPaginator,
        ListCodeScansPaginator,
        ListDecisionEvidencePaginator,
        ListEnvironmentsPaginator,
        ListIntegrationsPaginator,
        ListPackageDecisionsPaginator,
        ListPentestActorMessagesPaginator,
        ListPentestDiscoveredEndpointsPaginator,
        ListPentestFindingsPaginator,
        ListPentestIntegratedResourcesPaginator,
        ListPentestJobTasksPaginator,
        ListPentestJobsPaginator,
        ListPentestThreatModelRunsPaginator,
        ListPentestThreatsPaginator,
        ListPentestsPaginator,
        ListSupplyChainPoliciesPaginator,
        ListSupplyChainPolicyExceptionsPaginator,
        ListTargetDomainsPaginator,
    )

    session = Session()
    client: ContinuumClient = session.client("continuum")

    code_scan_succeeded_waiter: CodeScanSucceededWaiter = client.get_waiter("code_scan_succeeded")

    list_associated_collectors_paginator: ListAssociatedCollectorsPaginator = client.get_paginator("list_associated_collectors")
    list_associated_environments_paginator: ListAssociatedEnvironmentsPaginator = client.get_paginator("list_associated_environments")
    list_code_findings_paginator: ListCodeFindingsPaginator = client.get_paginator("list_code_findings")
    list_code_issue_artifacts_paginator: ListCodeIssueArtifactsPaginator = client.get_paginator("list_code_issue_artifacts")
    list_code_issues_paginator: ListCodeIssuesPaginator = client.get_paginator("list_code_issues")
    list_code_scans_paginator: ListCodeScansPaginator = client.get_paginator("list_code_scans")
    list_decision_evidence_paginator: ListDecisionEvidencePaginator = client.get_paginator("list_decision_evidence")
    list_environments_paginator: ListEnvironmentsPaginator = client.get_paginator("list_environments")
    list_integrations_paginator: ListIntegrationsPaginator = client.get_paginator("list_integrations")
    list_package_decisions_paginator: ListPackageDecisionsPaginator = client.get_paginator("list_package_decisions")
    list_pentest_actor_messages_paginator: ListPentestActorMessagesPaginator = client.get_paginator("list_pentest_actor_messages")
    list_pentest_discovered_endpoints_paginator: ListPentestDiscoveredEndpointsPaginator = client.get_paginator("list_pentest_discovered_endpoints")
    list_pentest_findings_paginator: ListPentestFindingsPaginator = client.get_paginator("list_pentest_findings")
    list_pentest_integrated_resources_paginator: ListPentestIntegratedResourcesPaginator = client.get_paginator("list_pentest_integrated_resources")
    list_pentest_job_tasks_paginator: ListPentestJobTasksPaginator = client.get_paginator("list_pentest_job_tasks")
    list_pentest_jobs_paginator: ListPentestJobsPaginator = client.get_paginator("list_pentest_jobs")
    list_pentest_threat_model_runs_paginator: ListPentestThreatModelRunsPaginator = client.get_paginator("list_pentest_threat_model_runs")
    list_pentest_threats_paginator: ListPentestThreatsPaginator = client.get_paginator("list_pentest_threats")
    list_pentests_paginator: ListPentestsPaginator = client.get_paginator("list_pentests")
    list_supply_chain_policies_paginator: ListSupplyChainPoliciesPaginator = client.get_paginator("list_supply_chain_policies")
    list_supply_chain_policy_exceptions_paginator: ListSupplyChainPolicyExceptionsPaginator = client.get_paginator("list_supply_chain_policy_exceptions")
    list_target_domains_paginator: ListTargetDomainsPaginator = client.get_paginator("list_target_domains")
    ```
"""

from .client import ContinuumClient
from .paginator import (
    ListAssociatedCollectorsPaginator,
    ListAssociatedEnvironmentsPaginator,
    ListCodeFindingsPaginator,
    ListCodeIssueArtifactsPaginator,
    ListCodeIssuesPaginator,
    ListCodeScansPaginator,
    ListDecisionEvidencePaginator,
    ListEnvironmentsPaginator,
    ListIntegrationsPaginator,
    ListPackageDecisionsPaginator,
    ListPentestActorMessagesPaginator,
    ListPentestDiscoveredEndpointsPaginator,
    ListPentestFindingsPaginator,
    ListPentestIntegratedResourcesPaginator,
    ListPentestJobsPaginator,
    ListPentestJobTasksPaginator,
    ListPentestsPaginator,
    ListPentestThreatModelRunsPaginator,
    ListPentestThreatsPaginator,
    ListSupplyChainPoliciesPaginator,
    ListSupplyChainPolicyExceptionsPaginator,
    ListTargetDomainsPaginator,
)
from .waiter import CodeScanSucceededWaiter

Client = ContinuumClient


__all__ = (
    "Client",
    "CodeScanSucceededWaiter",
    "ContinuumClient",
    "ListAssociatedCollectorsPaginator",
    "ListAssociatedEnvironmentsPaginator",
    "ListCodeFindingsPaginator",
    "ListCodeIssueArtifactsPaginator",
    "ListCodeIssuesPaginator",
    "ListCodeScansPaginator",
    "ListDecisionEvidencePaginator",
    "ListEnvironmentsPaginator",
    "ListIntegrationsPaginator",
    "ListPackageDecisionsPaginator",
    "ListPentestActorMessagesPaginator",
    "ListPentestDiscoveredEndpointsPaginator",
    "ListPentestFindingsPaginator",
    "ListPentestIntegratedResourcesPaginator",
    "ListPentestJobTasksPaginator",
    "ListPentestJobsPaginator",
    "ListPentestThreatModelRunsPaginator",
    "ListPentestThreatsPaginator",
    "ListPentestsPaginator",
    "ListSupplyChainPoliciesPaginator",
    "ListSupplyChainPolicyExceptionsPaginator",
    "ListTargetDomainsPaginator",
)
