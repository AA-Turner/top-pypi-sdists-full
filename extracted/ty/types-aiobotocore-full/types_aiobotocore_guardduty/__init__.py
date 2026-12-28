"""
Main interface for guardduty service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_guardduty/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_guardduty import (
        Client,
        DescribeMalwareScansPaginator,
        GuardDutyClient,
        ListCoveragePaginator,
        ListCustomDetectionRuleAssociationsPaginator,
        ListCustomDetectionRuleOrgConfigurationsPaginator,
        ListCustomDetectionRulesPaginator,
        ListDetectorsPaginator,
        ListFiltersPaginator,
        ListFindingsPaginator,
        ListIPSetsPaginator,
        ListInvestigationRecordsPaginator,
        ListInvestigationsPaginator,
        ListInvitationsPaginator,
        ListMalwareScansPaginator,
        ListMembersPaginator,
        ListOrganizationAdminAccountsPaginator,
        ListThreatEntitySetsPaginator,
        ListThreatIntelSetsPaginator,
        ListTrustedEntitySetsPaginator,
    )

    session = get_session()
    async with session.create_client("guardduty") as client:
        client: GuardDutyClient
        ...


    describe_malware_scans_paginator: DescribeMalwareScansPaginator = client.get_paginator("describe_malware_scans")
    list_coverage_paginator: ListCoveragePaginator = client.get_paginator("list_coverage")
    list_custom_detection_rule_associations_paginator: ListCustomDetectionRuleAssociationsPaginator = client.get_paginator("list_custom_detection_rule_associations")
    list_custom_detection_rule_org_configurations_paginator: ListCustomDetectionRuleOrgConfigurationsPaginator = client.get_paginator("list_custom_detection_rule_org_configurations")
    list_custom_detection_rules_paginator: ListCustomDetectionRulesPaginator = client.get_paginator("list_custom_detection_rules")
    list_detectors_paginator: ListDetectorsPaginator = client.get_paginator("list_detectors")
    list_filters_paginator: ListFiltersPaginator = client.get_paginator("list_filters")
    list_findings_paginator: ListFindingsPaginator = client.get_paginator("list_findings")
    list_ip_sets_paginator: ListIPSetsPaginator = client.get_paginator("list_ip_sets")
    list_investigation_records_paginator: ListInvestigationRecordsPaginator = client.get_paginator("list_investigation_records")
    list_investigations_paginator: ListInvestigationsPaginator = client.get_paginator("list_investigations")
    list_invitations_paginator: ListInvitationsPaginator = client.get_paginator("list_invitations")
    list_malware_scans_paginator: ListMalwareScansPaginator = client.get_paginator("list_malware_scans")
    list_members_paginator: ListMembersPaginator = client.get_paginator("list_members")
    list_organization_admin_accounts_paginator: ListOrganizationAdminAccountsPaginator = client.get_paginator("list_organization_admin_accounts")
    list_threat_entity_sets_paginator: ListThreatEntitySetsPaginator = client.get_paginator("list_threat_entity_sets")
    list_threat_intel_sets_paginator: ListThreatIntelSetsPaginator = client.get_paginator("list_threat_intel_sets")
    list_trusted_entity_sets_paginator: ListTrustedEntitySetsPaginator = client.get_paginator("list_trusted_entity_sets")
    ```
"""

from .client import GuardDutyClient
from .paginator import (
    DescribeMalwareScansPaginator,
    ListCoveragePaginator,
    ListCustomDetectionRuleAssociationsPaginator,
    ListCustomDetectionRuleOrgConfigurationsPaginator,
    ListCustomDetectionRulesPaginator,
    ListDetectorsPaginator,
    ListFiltersPaginator,
    ListFindingsPaginator,
    ListInvestigationRecordsPaginator,
    ListInvestigationsPaginator,
    ListInvitationsPaginator,
    ListIPSetsPaginator,
    ListMalwareScansPaginator,
    ListMembersPaginator,
    ListOrganizationAdminAccountsPaginator,
    ListThreatEntitySetsPaginator,
    ListThreatIntelSetsPaginator,
    ListTrustedEntitySetsPaginator,
)

Client = GuardDutyClient


__all__ = (
    "Client",
    "DescribeMalwareScansPaginator",
    "GuardDutyClient",
    "ListCoveragePaginator",
    "ListCustomDetectionRuleAssociationsPaginator",
    "ListCustomDetectionRuleOrgConfigurationsPaginator",
    "ListCustomDetectionRulesPaginator",
    "ListDetectorsPaginator",
    "ListFiltersPaginator",
    "ListFindingsPaginator",
    "ListIPSetsPaginator",
    "ListInvestigationRecordsPaginator",
    "ListInvestigationsPaginator",
    "ListInvitationsPaginator",
    "ListMalwareScansPaginator",
    "ListMembersPaginator",
    "ListOrganizationAdminAccountsPaginator",
    "ListThreatEntitySetsPaginator",
    "ListThreatIntelSetsPaginator",
    "ListTrustedEntitySetsPaginator",
)
