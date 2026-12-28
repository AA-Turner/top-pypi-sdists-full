"""
Main interface for quicksight service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_quicksight/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_quicksight import (
        Client,
        DescribeFolderPermissionsPaginator,
        DescribeFolderResolvedPermissionsPaginator,
        ListAccessControlApplicationsPaginator,
        ListActionConnectorsPaginator,
        ListAnalysesPaginator,
        ListApprovalPoliciesPaginator,
        ListAppsPaginator,
        ListAssetBundleExportJobsPaginator,
        ListAssetBundleImportJobsPaginator,
        ListBrandsPaginator,
        ListCustomPermissionsPaginator,
        ListDashboardVersionsPaginator,
        ListDashboardsPaginator,
        ListDataSetsPaginator,
        ListDataSourcesPaginator,
        ListDlpSettingsPaginator,
        ListFlowsPaginator,
        ListFolderMembersPaginator,
        ListFoldersForResourcePaginator,
        ListFoldersPaginator,
        ListGroupMembershipsPaginator,
        ListGroupsPaginator,
        ListIAMPolicyAssignmentsForUserPaginator,
        ListIAMPolicyAssignmentsPaginator,
        ListInboundConnectorApplicationAssociationsPaginator,
        ListInboundConnectorsPaginator,
        ListIngestionsPaginator,
        ListKnowledgeBaseRefreshSchedulesPaginator,
        ListKnowledgeBasesPaginator,
        ListLimitsProfilesPaginator,
        ListNamespacesPaginator,
        ListOAuthClientApplicationsPaginator,
        ListPrincipalsForPolicyPaginator,
        ListRoleMembershipsPaginator,
        ListTemplateAliasesPaginator,
        ListTemplateVersionsPaginator,
        ListTemplatesPaginator,
        ListThemeVersionsPaginator,
        ListThemesPaginator,
        ListTopicsV2Paginator,
        ListUserGroupsPaginator,
        ListUsersPaginator,
        QuickSightClient,
        SearchActionConnectorsPaginator,
        SearchAnalysesPaginator,
        SearchAppsPaginator,
        SearchDashboardsPaginator,
        SearchDataSetsPaginator,
        SearchDataSourcesPaginator,
        SearchFlowsPaginator,
        SearchFoldersPaginator,
        SearchGroupsPaginator,
        SearchKnowledgeBasesPaginator,
        SearchTopicsPaginator,
        SearchTopicsV2Paginator,
    )

    session = get_session()
    async with session.create_client("quicksight") as client:
        client: QuickSightClient
        ...


    describe_folder_permissions_paginator: DescribeFolderPermissionsPaginator = client.get_paginator("describe_folder_permissions")
    describe_folder_resolved_permissions_paginator: DescribeFolderResolvedPermissionsPaginator = client.get_paginator("describe_folder_resolved_permissions")
    list_access_control_applications_paginator: ListAccessControlApplicationsPaginator = client.get_paginator("list_access_control_applications")
    list_action_connectors_paginator: ListActionConnectorsPaginator = client.get_paginator("list_action_connectors")
    list_analyses_paginator: ListAnalysesPaginator = client.get_paginator("list_analyses")
    list_approval_policies_paginator: ListApprovalPoliciesPaginator = client.get_paginator("list_approval_policies")
    list_apps_paginator: ListAppsPaginator = client.get_paginator("list_apps")
    list_asset_bundle_export_jobs_paginator: ListAssetBundleExportJobsPaginator = client.get_paginator("list_asset_bundle_export_jobs")
    list_asset_bundle_import_jobs_paginator: ListAssetBundleImportJobsPaginator = client.get_paginator("list_asset_bundle_import_jobs")
    list_brands_paginator: ListBrandsPaginator = client.get_paginator("list_brands")
    list_custom_permissions_paginator: ListCustomPermissionsPaginator = client.get_paginator("list_custom_permissions")
    list_dashboard_versions_paginator: ListDashboardVersionsPaginator = client.get_paginator("list_dashboard_versions")
    list_dashboards_paginator: ListDashboardsPaginator = client.get_paginator("list_dashboards")
    list_data_sets_paginator: ListDataSetsPaginator = client.get_paginator("list_data_sets")
    list_data_sources_paginator: ListDataSourcesPaginator = client.get_paginator("list_data_sources")
    list_dlp_settings_paginator: ListDlpSettingsPaginator = client.get_paginator("list_dlp_settings")
    list_flows_paginator: ListFlowsPaginator = client.get_paginator("list_flows")
    list_folder_members_paginator: ListFolderMembersPaginator = client.get_paginator("list_folder_members")
    list_folders_for_resource_paginator: ListFoldersForResourcePaginator = client.get_paginator("list_folders_for_resource")
    list_folders_paginator: ListFoldersPaginator = client.get_paginator("list_folders")
    list_group_memberships_paginator: ListGroupMembershipsPaginator = client.get_paginator("list_group_memberships")
    list_groups_paginator: ListGroupsPaginator = client.get_paginator("list_groups")
    list_iam_policy_assignments_for_user_paginator: ListIAMPolicyAssignmentsForUserPaginator = client.get_paginator("list_iam_policy_assignments_for_user")
    list_iam_policy_assignments_paginator: ListIAMPolicyAssignmentsPaginator = client.get_paginator("list_iam_policy_assignments")
    list_inbound_connector_application_associations_paginator: ListInboundConnectorApplicationAssociationsPaginator = client.get_paginator("list_inbound_connector_application_associations")
    list_inbound_connectors_paginator: ListInboundConnectorsPaginator = client.get_paginator("list_inbound_connectors")
    list_ingestions_paginator: ListIngestionsPaginator = client.get_paginator("list_ingestions")
    list_knowledge_base_refresh_schedules_paginator: ListKnowledgeBaseRefreshSchedulesPaginator = client.get_paginator("list_knowledge_base_refresh_schedules")
    list_knowledge_bases_paginator: ListKnowledgeBasesPaginator = client.get_paginator("list_knowledge_bases")
    list_limits_profiles_paginator: ListLimitsProfilesPaginator = client.get_paginator("list_limits_profiles")
    list_namespaces_paginator: ListNamespacesPaginator = client.get_paginator("list_namespaces")
    list_o_auth_client_applications_paginator: ListOAuthClientApplicationsPaginator = client.get_paginator("list_o_auth_client_applications")
    list_principals_for_policy_paginator: ListPrincipalsForPolicyPaginator = client.get_paginator("list_principals_for_policy")
    list_role_memberships_paginator: ListRoleMembershipsPaginator = client.get_paginator("list_role_memberships")
    list_template_aliases_paginator: ListTemplateAliasesPaginator = client.get_paginator("list_template_aliases")
    list_template_versions_paginator: ListTemplateVersionsPaginator = client.get_paginator("list_template_versions")
    list_templates_paginator: ListTemplatesPaginator = client.get_paginator("list_templates")
    list_theme_versions_paginator: ListThemeVersionsPaginator = client.get_paginator("list_theme_versions")
    list_themes_paginator: ListThemesPaginator = client.get_paginator("list_themes")
    list_topics_v2_paginator: ListTopicsV2Paginator = client.get_paginator("list_topics_v2")
    list_user_groups_paginator: ListUserGroupsPaginator = client.get_paginator("list_user_groups")
    list_users_paginator: ListUsersPaginator = client.get_paginator("list_users")
    search_action_connectors_paginator: SearchActionConnectorsPaginator = client.get_paginator("search_action_connectors")
    search_analyses_paginator: SearchAnalysesPaginator = client.get_paginator("search_analyses")
    search_apps_paginator: SearchAppsPaginator = client.get_paginator("search_apps")
    search_dashboards_paginator: SearchDashboardsPaginator = client.get_paginator("search_dashboards")
    search_data_sets_paginator: SearchDataSetsPaginator = client.get_paginator("search_data_sets")
    search_data_sources_paginator: SearchDataSourcesPaginator = client.get_paginator("search_data_sources")
    search_flows_paginator: SearchFlowsPaginator = client.get_paginator("search_flows")
    search_folders_paginator: SearchFoldersPaginator = client.get_paginator("search_folders")
    search_groups_paginator: SearchGroupsPaginator = client.get_paginator("search_groups")
    search_knowledge_bases_paginator: SearchKnowledgeBasesPaginator = client.get_paginator("search_knowledge_bases")
    search_topics_paginator: SearchTopicsPaginator = client.get_paginator("search_topics")
    search_topics_v2_paginator: SearchTopicsV2Paginator = client.get_paginator("search_topics_v2")
    ```
"""

from .client import QuickSightClient
from .paginator import (
    DescribeFolderPermissionsPaginator,
    DescribeFolderResolvedPermissionsPaginator,
    ListAccessControlApplicationsPaginator,
    ListActionConnectorsPaginator,
    ListAnalysesPaginator,
    ListApprovalPoliciesPaginator,
    ListAppsPaginator,
    ListAssetBundleExportJobsPaginator,
    ListAssetBundleImportJobsPaginator,
    ListBrandsPaginator,
    ListCustomPermissionsPaginator,
    ListDashboardsPaginator,
    ListDashboardVersionsPaginator,
    ListDataSetsPaginator,
    ListDataSourcesPaginator,
    ListDlpSettingsPaginator,
    ListFlowsPaginator,
    ListFolderMembersPaginator,
    ListFoldersForResourcePaginator,
    ListFoldersPaginator,
    ListGroupMembershipsPaginator,
    ListGroupsPaginator,
    ListIAMPolicyAssignmentsForUserPaginator,
    ListIAMPolicyAssignmentsPaginator,
    ListInboundConnectorApplicationAssociationsPaginator,
    ListInboundConnectorsPaginator,
    ListIngestionsPaginator,
    ListKnowledgeBaseRefreshSchedulesPaginator,
    ListKnowledgeBasesPaginator,
    ListLimitsProfilesPaginator,
    ListNamespacesPaginator,
    ListOAuthClientApplicationsPaginator,
    ListPrincipalsForPolicyPaginator,
    ListRoleMembershipsPaginator,
    ListTemplateAliasesPaginator,
    ListTemplatesPaginator,
    ListTemplateVersionsPaginator,
    ListThemesPaginator,
    ListThemeVersionsPaginator,
    ListTopicsV2Paginator,
    ListUserGroupsPaginator,
    ListUsersPaginator,
    SearchActionConnectorsPaginator,
    SearchAnalysesPaginator,
    SearchAppsPaginator,
    SearchDashboardsPaginator,
    SearchDataSetsPaginator,
    SearchDataSourcesPaginator,
    SearchFlowsPaginator,
    SearchFoldersPaginator,
    SearchGroupsPaginator,
    SearchKnowledgeBasesPaginator,
    SearchTopicsPaginator,
    SearchTopicsV2Paginator,
)

Client = QuickSightClient


__all__ = (
    "Client",
    "DescribeFolderPermissionsPaginator",
    "DescribeFolderResolvedPermissionsPaginator",
    "ListAccessControlApplicationsPaginator",
    "ListActionConnectorsPaginator",
    "ListAnalysesPaginator",
    "ListApprovalPoliciesPaginator",
    "ListAppsPaginator",
    "ListAssetBundleExportJobsPaginator",
    "ListAssetBundleImportJobsPaginator",
    "ListBrandsPaginator",
    "ListCustomPermissionsPaginator",
    "ListDashboardVersionsPaginator",
    "ListDashboardsPaginator",
    "ListDataSetsPaginator",
    "ListDataSourcesPaginator",
    "ListDlpSettingsPaginator",
    "ListFlowsPaginator",
    "ListFolderMembersPaginator",
    "ListFoldersForResourcePaginator",
    "ListFoldersPaginator",
    "ListGroupMembershipsPaginator",
    "ListGroupsPaginator",
    "ListIAMPolicyAssignmentsForUserPaginator",
    "ListIAMPolicyAssignmentsPaginator",
    "ListInboundConnectorApplicationAssociationsPaginator",
    "ListInboundConnectorsPaginator",
    "ListIngestionsPaginator",
    "ListKnowledgeBaseRefreshSchedulesPaginator",
    "ListKnowledgeBasesPaginator",
    "ListLimitsProfilesPaginator",
    "ListNamespacesPaginator",
    "ListOAuthClientApplicationsPaginator",
    "ListPrincipalsForPolicyPaginator",
    "ListRoleMembershipsPaginator",
    "ListTemplateAliasesPaginator",
    "ListTemplateVersionsPaginator",
    "ListTemplatesPaginator",
    "ListThemeVersionsPaginator",
    "ListThemesPaginator",
    "ListTopicsV2Paginator",
    "ListUserGroupsPaginator",
    "ListUsersPaginator",
    "QuickSightClient",
    "SearchActionConnectorsPaginator",
    "SearchAnalysesPaginator",
    "SearchAppsPaginator",
    "SearchDashboardsPaginator",
    "SearchDataSetsPaginator",
    "SearchDataSourcesPaginator",
    "SearchFlowsPaginator",
    "SearchFoldersPaginator",
    "SearchGroupsPaginator",
    "SearchKnowledgeBasesPaginator",
    "SearchTopicsPaginator",
    "SearchTopicsV2Paginator",
)
