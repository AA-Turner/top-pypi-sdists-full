"""
Main interface for continuum service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_continuum import (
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
        ListSupplyChainPoliciesPaginator,
        ListSupplyChainPolicyExceptionsPaginator,
    )

    session = get_session()
    async with session.create_client("continuum") as client:
        client: ContinuumClient
        ...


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
    list_supply_chain_policies_paginator: ListSupplyChainPoliciesPaginator = client.get_paginator("list_supply_chain_policies")
    list_supply_chain_policy_exceptions_paginator: ListSupplyChainPolicyExceptionsPaginator = client.get_paginator("list_supply_chain_policy_exceptions")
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
    ListSupplyChainPoliciesPaginator,
    ListSupplyChainPolicyExceptionsPaginator,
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
    "ListSupplyChainPoliciesPaginator",
    "ListSupplyChainPolicyExceptionsPaginator",
)
