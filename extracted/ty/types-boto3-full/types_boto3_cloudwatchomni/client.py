"""
Type annotations for cloudwatchomni service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_cloudwatchomni.client import CloudWatchOmniClient

    session = Session()
    client: CloudWatchOmniClient = session.client("cloudwatchomni")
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
    GetContextGraphPaginator,
    GetTelemetryQueryResultsPaginator,
    ListAccessGrantsPaginator,
    ListAccessProfilesPaginator,
    ListAlertsPaginator,
    ListAnomaliesPaginator,
    ListDomainAccessGrantsForOrganizationPaginator,
    ListDomainsPaginator,
    ListExperimentRunsPaginator,
    ListExperimentsPaginator,
    ListIntegrationsPaginator,
    ListLookupsPaginator,
    ListObservationsPaginator,
    ListOmniDashboardsPaginator,
    ListOmniSlosPaginator,
    ListSpacesForOrganizationPaginator,
    ListSpacesPaginator,
    ListTelemetryFieldsPaginator,
    ListTelemetryQuerySessionsPaginator,
    ListViewsPaginator,
    SearchPrincipalsPaginator,
)
from .type_defs import (
    BatchGetOmniSloReportInputTypeDef,
    BatchGetOmniSloReportOutputTypeDef,
    CompleteExperimentRunInputTypeDef,
    CompleteExperimentRunOutputTypeDef,
    CreateAccessGrantInputTypeDef,
    CreateAccessGrantOutputTypeDef,
    CreateAccessProfileInputTypeDef,
    CreateAccessProfileOutputTypeDef,
    CreateAlertInputTypeDef,
    CreateAlertOutputTypeDef,
    CreateDomainAccessGrantForOrganizationInputTypeDef,
    CreateDomainAccessGrantForOrganizationOutputTypeDef,
    CreateDomainForOrganizationInputTypeDef,
    CreateDomainForOrganizationOutputTypeDef,
    CreateDomainInputTypeDef,
    CreateDomainOutputTypeDef,
    CreateExperimentInputTypeDef,
    CreateExperimentOutputTypeDef,
    CreateIntegrationInputTypeDef,
    CreateIntegrationOutputTypeDef,
    CreateLookupRequestTypeDef,
    CreateLookupResponseTypeDef,
    CreateOmniDashboardInputTypeDef,
    CreateOmniDashboardOutputTypeDef,
    CreateOmniSloInputTypeDef,
    CreateOmniSloOutputTypeDef,
    CreateOneTimeDeepLinkCodeInputTypeDef,
    CreateOneTimeDeepLinkCodeOutputTypeDef,
    CreateProvisioningRolesForOrganizationInputTypeDef,
    CreateProvisioningRolesForOrganizationOutputTypeDef,
    CreateSpaceInputTypeDef,
    CreateSpaceOutputTypeDef,
    CreateViewRequestTypeDef,
    CreateViewResponseTypeDef,
    DeleteAccessGrantInputTypeDef,
    DeleteAccessProfileInputTypeDef,
    DeleteAlertInputTypeDef,
    DeleteDomainAccessGrantForOrganizationInputTypeDef,
    DeleteDomainForOrganizationInputTypeDef,
    DeleteDomainInputTypeDef,
    DeleteExperimentInputTypeDef,
    DeleteExperimentRunInputTypeDef,
    DeleteIntegrationInputTypeDef,
    DeleteLookupRequestTypeDef,
    DeleteOmniDashboardInputTypeDef,
    DeleteOmniSloInputTypeDef,
    DeleteSpaceInputTypeDef,
    DeleteViewRequestTypeDef,
    GetAccessGrantInputTypeDef,
    GetAccessGrantOutputTypeDef,
    GetAccessProfileInputTypeDef,
    GetAccessProfileOutputTypeDef,
    GetAlertInputTypeDef,
    GetAlertOutputTypeDef,
    GetContextGraphInputTypeDef,
    GetContextGraphOutputTypeDef,
    GetDomainAccessGrantForOrganizationInputTypeDef,
    GetDomainAccessGrantForOrganizationOutputTypeDef,
    GetDomainForOrganizationInputTypeDef,
    GetDomainForOrganizationOutputTypeDef,
    GetDomainInputTypeDef,
    GetDomainOutputTypeDef,
    GetExperimentInputTypeDef,
    GetExperimentOutputTypeDef,
    GetExperimentRunInputTypeDef,
    GetExperimentRunOutputTypeDef,
    GetIntegrationInputTypeDef,
    GetIntegrationOutputTypeDef,
    GetIntelligenceConfigurationOutputTypeDef,
    GetLookupDataRequestTypeDef,
    GetLookupDataResponseTypeDef,
    GetLookupRequestTypeDef,
    GetLookupResponseTypeDef,
    GetOmniDashboardInputTypeDef,
    GetOmniDashboardOutputTypeDef,
    GetOmniSloInputTypeDef,
    GetOmniSloOutputTypeDef,
    GetSpaceCredentialsForOrganizationInputTypeDef,
    GetSpaceCredentialsForOrganizationOutputTypeDef,
    GetSpaceDataAccessInputTypeDef,
    GetSpaceDataAccessOutputTypeDef,
    GetSpaceInputTypeDef,
    GetSpaceOutputTypeDef,
    GetTelemetryQueryResultsRequestTypeDef,
    GetTelemetryQueryResultsResponseTypeDef,
    GetViewRequestTypeDef,
    GetViewResponseTypeDef,
    ListAccessGrantsInputTypeDef,
    ListAccessGrantsOutputTypeDef,
    ListAccessProfilesInputTypeDef,
    ListAccessProfilesOutputTypeDef,
    ListAlertsInputTypeDef,
    ListAlertsOutputTypeDef,
    ListAnomaliesInputTypeDef,
    ListAnomaliesOutputTypeDef,
    ListDomainAccessGrantsForOrganizationInputTypeDef,
    ListDomainAccessGrantsForOrganizationOutputTypeDef,
    ListDomainsInputTypeDef,
    ListDomainsOutputTypeDef,
    ListExperimentRunsInputTypeDef,
    ListExperimentRunsOutputTypeDef,
    ListExperimentsInputTypeDef,
    ListExperimentsOutputTypeDef,
    ListIntegrationsInputTypeDef,
    ListIntegrationsOutputTypeDef,
    ListLookupsRequestTypeDef,
    ListLookupsResponseTypeDef,
    ListObservationsInputTypeDef,
    ListObservationsOutputTypeDef,
    ListOmniDashboardsInputTypeDef,
    ListOmniDashboardsOutputTypeDef,
    ListOmniSlosInputTypeDef,
    ListOmniSlosOutputTypeDef,
    ListSpacesForOrganizationInputTypeDef,
    ListSpacesForOrganizationOutputTypeDef,
    ListSpacesInputTypeDef,
    ListSpacesOutputTypeDef,
    ListTelemetryFieldsRequestTypeDef,
    ListTelemetryFieldsResponseTypeDef,
    ListTelemetryQuerySessionsRequestTypeDef,
    ListTelemetryQuerySessionsResponseTypeDef,
    ListViewsRequestTypeDef,
    ListViewsResponseTypeDef,
    PutExperimentRunResultsInputTypeDef,
    PutExperimentRunResultsOutputTypeDef,
    PutIntelligenceConfigurationInputTypeDef,
    PutIntelligenceConfigurationOutputTypeDef,
    SearchPrincipalsInputTypeDef,
    SearchPrincipalsOutputTypeDef,
    StartExperimentRunInputTypeDef,
    StartExperimentRunOutputTypeDef,
    StartTelemetryQueryRequestTypeDef,
    StartTelemetryQueryResponseTypeDef,
    StartTelemetryQuerySessionRequestTypeDef,
    StartTelemetryQuerySessionResponseTypeDef,
    StopExperimentRunInputTypeDef,
    StopExperimentRunOutputTypeDef,
    StopTelemetryQueryRequestTypeDef,
    StopTelemetryQuerySessionRequestTypeDef,
    SubmitFeedbackInputTypeDef,
    UpdateAccessProfileInputTypeDef,
    UpdateAccessProfileOutputTypeDef,
    UpdateAlertInputTypeDef,
    UpdateDomainForOrganizationInputTypeDef,
    UpdateDomainForOrganizationOutputTypeDef,
    UpdateDomainInputTypeDef,
    UpdateDomainOutputTypeDef,
    UpdateExperimentInputTypeDef,
    UpdateExperimentOutputTypeDef,
    UpdateIntegrationInputTypeDef,
    UpdateIntegrationOutputTypeDef,
    UpdateLookupRequestTypeDef,
    UpdateLookupResponseTypeDef,
    UpdateOmniDashboardInputTypeDef,
    UpdateOmniDashboardOutputTypeDef,
    UpdateOmniSloInputTypeDef,
    UpdateSpaceInputTypeDef,
    UpdateSpaceOutputTypeDef,
    UpdateViewRequestTypeDef,
    UpdateViewResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


__all__ = ("CloudWatchOmniClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    PolicyTooLargeException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class CloudWatchOmniClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni.html#CloudWatchOmni.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        CloudWatchOmniClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni.html#CloudWatchOmni.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#generate_presigned_url)
        """

    def batch_get_omni_slo_report(
        self, **kwargs: Unpack[BatchGetOmniSloReportInputTypeDef]
    ) -> BatchGetOmniSloReportOutputTypeDef:
        """
        Returns the current measurements of up to 50 SLOs in one space: state,
        attainment, error budget consumed, burn rate over one recent window, and the
        estimated time the budget runs out.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/batch_get_omni_slo_report.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#batch_get_omni_slo_report)
        """

    def complete_experiment_run(
        self, **kwargs: Unpack[CompleteExperimentRunInputTypeDef]
    ) -> CompleteExperimentRunOutputTypeDef:
        """
        Completes a run that is reported from the caller's code.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/complete_experiment_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#complete_experiment_run)
        """

    def create_access_grant(
        self, **kwargs: Unpack[CreateAccessGrantInputTypeDef]
    ) -> CreateAccessGrantOutputTypeDef:
        """
        Creates an AccessGrant that authorizes a principal to perform a set of actions
        on resources in a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_access_grant.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_access_grant)
        """

    def create_access_profile(
        self, **kwargs: Unpack[CreateAccessProfileInputTypeDef]
    ) -> CreateAccessProfileOutputTypeDef:
        """
        Creates an access profile in a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_access_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_access_profile)
        """

    def create_alert(self, **kwargs: Unpack[CreateAlertInputTypeDef]) -> CreateAlertOutputTypeDef:
        """
        Creates a new alert within a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_alert.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_alert)
        """

    def create_domain(
        self, **kwargs: Unpack[CreateDomainInputTypeDef]
    ) -> CreateDomainOutputTypeDef:
        """
        Creates a domain with identity provider configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_domain)
        """

    def create_domain_access_grant_for_organization(
        self, **kwargs: Unpack[CreateDomainAccessGrantForOrganizationInputTypeDef]
    ) -> CreateDomainAccessGrantForOrganizationOutputTypeDef:
        """
        Creates an AccessGrant that authorizes a principal to administer an
        organization domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_domain_access_grant_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_domain_access_grant_for_organization)
        """

    def create_domain_for_organization(
        self, **kwargs: Unpack[CreateDomainForOrganizationInputTypeDef]
    ) -> CreateDomainForOrganizationOutputTypeDef:
        """
        Creates an organization-scoped domain for the caller's AWS Organization.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_domain_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_domain_for_organization)
        """

    def create_experiment(
        self, **kwargs: Unpack[CreateExperimentInputTypeDef]
    ) -> CreateExperimentOutputTypeDef:
        """
        Creates an experiment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_experiment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_experiment)
        """

    def create_integration(
        self, **kwargs: Unpack[CreateIntegrationInputTypeDef]
    ) -> CreateIntegrationOutputTypeDef:
        """
        Creates an integration with a third-party provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_integration)
        """

    def create_lookup(
        self, **kwargs: Unpack[CreateLookupRequestTypeDef]
    ) -> CreateLookupResponseTypeDef:
        """
        Creates a lookup table from CSV content.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_lookup.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_lookup)
        """

    def create_omni_dashboard(
        self, **kwargs: Unpack[CreateOmniDashboardInputTypeDef]
    ) -> CreateOmniDashboardOutputTypeDef:
        """
        Creates a new dashboard within a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_omni_dashboard.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_omni_dashboard)
        """

    def create_omni_slo(
        self, **kwargs: Unpack[CreateOmniSloInputTypeDef]
    ) -> CreateOmniSloOutputTypeDef:
        """
        Creates a service level objective (SLO) within a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_omni_slo.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_omni_slo)
        """

    def create_one_time_deep_link_code(
        self, **kwargs: Unpack[CreateOneTimeDeepLinkCodeInputTypeDef]
    ) -> CreateOneTimeDeepLinkCodeOutputTypeDef:
        """
        Generates a one-time code for deep-link authentication.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_one_time_deep_link_code.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_one_time_deep_link_code)
        """

    def create_provisioning_roles_for_organization(
        self, **kwargs: Unpack[CreateProvisioningRolesForOrganizationInputTypeDef]
    ) -> CreateProvisioningRolesForOrganizationOutputTypeDef:
        """
        Creates the IAM roles that an organization member account needs before a space
        can be set up in it: the provisioning role, the space data access role, and the
        dataset integration role.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_provisioning_roles_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_provisioning_roles_for_organization)
        """

    def create_space(self, **kwargs: Unpack[CreateSpaceInputTypeDef]) -> CreateSpaceOutputTypeDef:
        """
        Creates a space in a domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_space.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_space)
        """

    def create_view(self, **kwargs: Unpack[CreateViewRequestTypeDef]) -> CreateViewResponseTypeDef:
        """
        Creates a new SQL view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/create_view.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#create_view)
        """

    def delete_access_grant(
        self, **kwargs: Unpack[DeleteAccessGrantInputTypeDef]
    ) -> dict[str, Any]:
        """
        Removes an existing AccessGrant, revoking the access it granted.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_access_grant.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_access_grant)
        """

    def delete_access_profile(
        self, **kwargs: Unpack[DeleteAccessProfileInputTypeDef]
    ) -> dict[str, Any]:
        """
        Removes an access profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_access_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_access_profile)
        """

    def delete_alert(self, **kwargs: Unpack[DeleteAlertInputTypeDef]) -> dict[str, Any]:
        """
        Deletes an alert by its identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_alert.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_alert)
        """

    def delete_domain(self, **kwargs: Unpack[DeleteDomainInputTypeDef]) -> dict[str, Any]:
        """
        Removes a domain and all of its resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_domain)
        """

    def delete_domain_access_grant_for_organization(
        self, **kwargs: Unpack[DeleteDomainAccessGrantForOrganizationInputTypeDef]
    ) -> dict[str, Any]:
        """
        Removes an existing organization access grant, revoking the access it granted.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_domain_access_grant_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_domain_access_grant_for_organization)
        """

    def delete_domain_for_organization(
        self, **kwargs: Unpack[DeleteDomainForOrganizationInputTypeDef]
    ) -> dict[str, Any]:
        """
        Removes an organization domain and all of its resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_domain_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_domain_for_organization)
        """

    def delete_experiment(self, **kwargs: Unpack[DeleteExperimentInputTypeDef]) -> dict[str, Any]:
        """
        Deletes an experiment and its runs.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_experiment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_experiment)
        """

    def delete_experiment_run(
        self, **kwargs: Unpack[DeleteExperimentRunInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a run that has ended.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_experiment_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_experiment_run)
        """

    def delete_integration(self, **kwargs: Unpack[DeleteIntegrationInputTypeDef]) -> dict[str, Any]:
        """
        Deletes an integration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_integration)
        """

    def delete_lookup(self, **kwargs: Unpack[DeleteLookupRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes the specified lookup table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_lookup.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_lookup)
        """

    def delete_omni_dashboard(
        self, **kwargs: Unpack[DeleteOmniDashboardInputTypeDef]
    ) -> dict[str, Any]:
        """
        Removes a dashboard from a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_omni_dashboard.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_omni_dashboard)
        """

    def delete_omni_slo(self, **kwargs: Unpack[DeleteOmniSloInputTypeDef]) -> dict[str, Any]:
        """
        Deletes an SLO by its identifier and stops its evaluation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_omni_slo.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_omni_slo)
        """

    def delete_space(self, **kwargs: Unpack[DeleteSpaceInputTypeDef]) -> dict[str, Any]:
        """
        Removes a space and all of its resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_space.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_space)
        """

    def delete_view(self, **kwargs: Unpack[DeleteViewRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes the specified view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/delete_view.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#delete_view)
        """

    def get_access_grant(
        self, **kwargs: Unpack[GetAccessGrantInputTypeDef]
    ) -> GetAccessGrantOutputTypeDef:
        """
        Retrieves the full detail of a single AccessGrant by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_access_grant.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_access_grant)
        """

    def get_access_profile(
        self, **kwargs: Unpack[GetAccessProfileInputTypeDef]
    ) -> GetAccessProfileOutputTypeDef:
        """
        Retrieves an access profile by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_access_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_access_profile)
        """

    def get_alert(self, **kwargs: Unpack[GetAlertInputTypeDef]) -> GetAlertOutputTypeDef:
        """
        Retrieves a single alert by its identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_alert.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_alert)
        """

    def get_context_graph(
        self, **kwargs: Unpack[GetContextGraphInputTypeDef]
    ) -> GetContextGraphOutputTypeDef:
        """
        Queries the context graph with filtering, traversal, and pagination support.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_context_graph.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_context_graph)
        """

    def get_domain(self, **kwargs: Unpack[GetDomainInputTypeDef]) -> GetDomainOutputTypeDef:
        """
        Retrieves the details of a domain by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_domain)
        """

    def get_domain_access_grant_for_organization(
        self, **kwargs: Unpack[GetDomainAccessGrantForOrganizationInputTypeDef]
    ) -> GetDomainAccessGrantForOrganizationOutputTypeDef:
        """
        Retrieves the full detail of a single organization access grant by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_domain_access_grant_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_domain_access_grant_for_organization)
        """

    def get_domain_for_organization(
        self, **kwargs: Unpack[GetDomainForOrganizationInputTypeDef]
    ) -> GetDomainForOrganizationOutputTypeDef:
        """
        Retrieves the details of an organization domain by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_domain_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_domain_for_organization)
        """

    def get_experiment(
        self, **kwargs: Unpack[GetExperimentInputTypeDef]
    ) -> GetExperimentOutputTypeDef:
        """
        Retrieves the details of an experiment by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_experiment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_experiment)
        """

    def get_experiment_run(
        self, **kwargs: Unpack[GetExperimentRunInputTypeDef]
    ) -> GetExperimentRunOutputTypeDef:
        """
        Retrieves the details of a run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_experiment_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_experiment_run)
        """

    def get_integration(
        self, **kwargs: Unpack[GetIntegrationInputTypeDef]
    ) -> GetIntegrationOutputTypeDef:
        """
        Returns the details of a single integration, identified by its identifier,
        Amazon Resource Name, or name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_integration)
        """

    def get_intelligence_configuration(self) -> GetIntelligenceConfigurationOutputTypeDef:
        """
        Retrieves the intelligence configuration for the calling account in the current
        Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_intelligence_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_intelligence_configuration)
        """

    def get_lookup(self, **kwargs: Unpack[GetLookupRequestTypeDef]) -> GetLookupResponseTypeDef:
        """
        Returns the metadata of the specified lookup table.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_lookup.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_lookup)
        """

    def get_lookup_data(
        self, **kwargs: Unpack[GetLookupDataRequestTypeDef]
    ) -> GetLookupDataResponseTypeDef:
        """
        Returns the content of the specified lookup table as CSV.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_lookup_data.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_lookup_data)
        """

    def get_omni_dashboard(
        self, **kwargs: Unpack[GetOmniDashboardInputTypeDef]
    ) -> GetOmniDashboardOutputTypeDef:
        """
        Retrieves a dashboard by ID within a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_omni_dashboard.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_omni_dashboard)
        """

    def get_omni_slo(self, **kwargs: Unpack[GetOmniSloInputTypeDef]) -> GetOmniSloOutputTypeDef:
        """
        Retrieves a single service level objective (SLO) by its identifier, including
        its definition and its current state.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_omni_slo.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_omni_slo)
        """

    def get_space(self, **kwargs: Unpack[GetSpaceInputTypeDef]) -> GetSpaceOutputTypeDef:
        """
        Retrieves the details of a space by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_space.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_space)
        """

    def get_space_credentials_for_organization(
        self, **kwargs: Unpack[GetSpaceCredentialsForOrganizationInputTypeDef]
    ) -> GetSpaceCredentialsForOrganizationOutputTypeDef:
        """
        Returns temporary credentials for a space in an organization member account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_space_credentials_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_space_credentials_for_organization)
        """

    def get_space_data_access(
        self, **kwargs: Unpack[GetSpaceDataAccessInputTypeDef]
    ) -> GetSpaceDataAccessOutputTypeDef:
        """
        Returns temporary credentials for working with data in a space, limited to the
        actions you request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_space_data_access.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_space_data_access)
        """

    def get_telemetry_query_results(
        self, **kwargs: Unpack[GetTelemetryQueryResultsRequestTypeDef]
    ) -> GetTelemetryQueryResultsResponseTypeDef:
        """
        Returns the results for the specified query.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_telemetry_query_results.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_telemetry_query_results)
        """

    def get_view(self, **kwargs: Unpack[GetViewRequestTypeDef]) -> GetViewResponseTypeDef:
        """
        Returns the definition and metadata of the specified view.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_view.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_view)
        """

    def list_access_grants(
        self, **kwargs: Unpack[ListAccessGrantsInputTypeDef]
    ) -> ListAccessGrantsOutputTypeDef:
        """
        Returns AccessGrants, with optional filtering by domain, space, principal, or
        permission.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_access_grants.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_access_grants)
        """

    def list_access_profiles(
        self, **kwargs: Unpack[ListAccessProfilesInputTypeDef]
    ) -> ListAccessProfilesOutputTypeDef:
        """
        Returns the access profiles in a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_access_profiles.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_access_profiles)
        """

    def list_alerts(self, **kwargs: Unpack[ListAlertsInputTypeDef]) -> ListAlertsOutputTypeDef:
        """
        Lists alerts within a space, optionally filtered by exact name(s), a single
        name prefix, or exact alertId(s), with pagination.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_alerts.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_alerts)
        """

    def list_anomalies(
        self, **kwargs: Unpack[ListAnomaliesInputTypeDef]
    ) -> ListAnomaliesOutputTypeDef:
        """
        This operation is part of Observations, which is in preview release for Amazon
        CloudWatch Omni and is subject to change.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_anomalies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_anomalies)
        """

    def list_domain_access_grants_for_organization(
        self, **kwargs: Unpack[ListDomainAccessGrantsForOrganizationInputTypeDef]
    ) -> ListDomainAccessGrantsForOrganizationOutputTypeDef:
        """
        Returns organization-level domain access grants, with optional filtering by
        domain, principal, or permission.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_domain_access_grants_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_domain_access_grants_for_organization)
        """

    def list_domains(self, **kwargs: Unpack[ListDomainsInputTypeDef]) -> ListDomainsOutputTypeDef:
        """
        Returns the caller's domains: the account-scoped domain and the
        organization-scoped domain, if either exists.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_domains.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_domains)
        """

    def list_experiment_runs(
        self, **kwargs: Unpack[ListExperimentRunsInputTypeDef]
    ) -> ListExperimentRunsOutputTypeDef:
        """
        Lists the runs of an experiment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_experiment_runs.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_experiment_runs)
        """

    def list_experiments(
        self, **kwargs: Unpack[ListExperimentsInputTypeDef]
    ) -> ListExperimentsOutputTypeDef:
        """
        Lists the experiments in the caller's account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_experiments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_experiments)
        """

    def list_integrations(
        self, **kwargs: Unpack[ListIntegrationsInputTypeDef]
    ) -> ListIntegrationsOutputTypeDef:
        """
        Lists the integrations in the account, optionally filtered by type, status, or
        name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_integrations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_integrations)
        """

    def list_lookups(
        self, **kwargs: Unpack[ListLookupsRequestTypeDef]
    ) -> ListLookupsResponseTypeDef:
        """
        Lists the lookup tables in the caller's account and Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_lookups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_lookups)
        """

    def list_observations(
        self, **kwargs: Unpack[ListObservationsInputTypeDef]
    ) -> ListObservationsOutputTypeDef:
        """
        This operation is part of Observations, which is in preview release for Amazon
        CloudWatch Omni and is subject to change.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_observations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_observations)
        """

    def list_omni_dashboards(
        self, **kwargs: Unpack[ListOmniDashboardsInputTypeDef]
    ) -> ListOmniDashboardsOutputTypeDef:
        """
        Returns the dashboards in a space, optionally filtered by name prefix.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_omni_dashboards.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_omni_dashboards)
        """

    def list_omni_slos(
        self, **kwargs: Unpack[ListOmniSlosInputTypeDef]
    ) -> ListOmniSlosOutputTypeDef:
        """
        Lists the SLOs in a space, with their current state, optionally filtered and
        sorted, with pagination.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_omni_slos.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_omni_slos)
        """

    def list_spaces(self, **kwargs: Unpack[ListSpacesInputTypeDef]) -> ListSpacesOutputTypeDef:
        """
        Returns the spaces in the account, optionally filtered by domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_spaces.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_spaces)
        """

    def list_spaces_for_organization(
        self, **kwargs: Unpack[ListSpacesForOrganizationInputTypeDef]
    ) -> ListSpacesForOrganizationOutputTypeDef:
        """
        Returns the spaces across all member accounts in the organization.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_spaces_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_spaces_for_organization)
        """

    def list_telemetry_fields(
        self, **kwargs: Unpack[ListTelemetryFieldsRequestTypeDef]
    ) -> ListTelemetryFieldsResponseTypeDef:
        """
        Lists fields available for telemetry queries.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_telemetry_fields.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_telemetry_fields)
        """

    def list_telemetry_query_sessions(
        self, **kwargs: Unpack[ListTelemetryQuerySessionsRequestTypeDef]
    ) -> ListTelemetryQuerySessionsResponseTypeDef:
        """
        Lists telemetry query sessions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_telemetry_query_sessions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_telemetry_query_sessions)
        """

    def list_views(self, **kwargs: Unpack[ListViewsRequestTypeDef]) -> ListViewsResponseTypeDef:
        """
        Lists the views in the caller's account and region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/list_views.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#list_views)
        """

    def put_experiment_run_results(
        self, **kwargs: Unpack[PutExperimentRunResultsInputTypeDef]
    ) -> PutExperimentRunResultsOutputTypeDef:
        """
        Reports a batch of scored cases for a run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/put_experiment_run_results.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#put_experiment_run_results)
        """

    def put_intelligence_configuration(
        self, **kwargs: Unpack[PutIntelligenceConfigurationInputTypeDef]
    ) -> PutIntelligenceConfigurationOutputTypeDef:
        """
        Creates or updates the intelligence configuration for the calling account in
        the current Region.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/put_intelligence_configuration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#put_intelligence_configuration)
        """

    def search_principals(
        self, **kwargs: Unpack[SearchPrincipalsInputTypeDef]
    ) -> SearchPrincipalsOutputTypeDef:
        """
        Searches Identity Center for users and groups in a domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/search_principals.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#search_principals)
        """

    def start_experiment_run(
        self, **kwargs: Unpack[StartExperimentRunInputTypeDef]
    ) -> StartExperimentRunOutputTypeDef:
        """
        Starts a hosted run of an experiment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/start_experiment_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#start_experiment_run)
        """

    def start_telemetry_query(
        self, **kwargs: Unpack[StartTelemetryQueryRequestTypeDef]
    ) -> StartTelemetryQueryResponseTypeDef:
        """
        Starts a telemetry query within a session.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/start_telemetry_query.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#start_telemetry_query)
        """

    def start_telemetry_query_session(
        self, **kwargs: Unpack[StartTelemetryQuerySessionRequestTypeDef]
    ) -> StartTelemetryQuerySessionResponseTypeDef:
        """
        Starts a new telemetry query session.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/start_telemetry_query_session.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#start_telemetry_query_session)
        """

    def stop_experiment_run(
        self, **kwargs: Unpack[StopExperimentRunInputTypeDef]
    ) -> StopExperimentRunOutputTypeDef:
        """
        Stops a run.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/stop_experiment_run.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#stop_experiment_run)
        """

    def stop_telemetry_query(
        self, **kwargs: Unpack[StopTelemetryQueryRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Stops a running telemetry query.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/stop_telemetry_query.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#stop_telemetry_query)
        """

    def stop_telemetry_query_session(
        self, **kwargs: Unpack[StopTelemetryQuerySessionRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Stops a telemetry query session.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/stop_telemetry_query_session.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#stop_telemetry_query_session)
        """

    def submit_feedback(self, **kwargs: Unpack[SubmitFeedbackInputTypeDef]) -> dict[str, Any]:
        """
        This operation is in preview release for Amazon CloudWatch Omni and is subject
        to change.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/submit_feedback.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#submit_feedback)
        """

    def update_access_profile(
        self, **kwargs: Unpack[UpdateAccessProfileInputTypeDef]
    ) -> UpdateAccessProfileOutputTypeDef:
        """
        Updates the name or description of an access profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_access_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_access_profile)
        """

    def update_alert(self, **kwargs: Unpack[UpdateAlertInputTypeDef]) -> dict[str, Any]:
        """
        Updates an existing alert.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_alert.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_alert)
        """

    def update_domain(
        self, **kwargs: Unpack[UpdateDomainInputTypeDef]
    ) -> UpdateDomainOutputTypeDef:
        """
        Updates a domain's name or identity provider configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_domain.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_domain)
        """

    def update_domain_for_organization(
        self, **kwargs: Unpack[UpdateDomainForOrganizationInputTypeDef]
    ) -> UpdateDomainForOrganizationOutputTypeDef:
        """
        Updates an organization domain's name or identity provider configuration.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_domain_for_organization.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_domain_for_organization)
        """

    def update_experiment(
        self, **kwargs: Unpack[UpdateExperimentInputTypeDef]
    ) -> UpdateExperimentOutputTypeDef:
        """
        Updates an experiment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_experiment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_experiment)
        """

    def update_integration(
        self, **kwargs: Unpack[UpdateIntegrationInputTypeDef]
    ) -> UpdateIntegrationOutputTypeDef:
        """
        Updates an existing integration, identified by its id, ARN, or name.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_integration.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_integration)
        """

    def update_lookup(
        self, **kwargs: Unpack[UpdateLookupRequestTypeDef]
    ) -> UpdateLookupResponseTypeDef:
        """
        Replaces a lookup table's content, its description, or both.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_lookup.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_lookup)
        """

    def update_omni_dashboard(
        self, **kwargs: Unpack[UpdateOmniDashboardInputTypeDef]
    ) -> UpdateOmniDashboardOutputTypeDef:
        """
        Updates an existing dashboard within a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_omni_dashboard.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_omni_dashboard)
        """

    def update_omni_slo(self, **kwargs: Unpack[UpdateOmniSloInputTypeDef]) -> dict[str, Any]:
        """
        Updates an existing SLO.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_omni_slo.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_omni_slo)
        """

    def update_space(self, **kwargs: Unpack[UpdateSpaceInputTypeDef]) -> UpdateSpaceOutputTypeDef:
        """
        Updates a space.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_space.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_space)
        """

    def update_view(self, **kwargs: Unpack[UpdateViewRequestTypeDef]) -> UpdateViewResponseTypeDef:
        """
        Updates an existing view's definition and/or description.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/update_view.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#update_view)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_context_graph"]
    ) -> GetContextGraphPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_telemetry_query_results"]
    ) -> GetTelemetryQueryResultsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_access_grants"]
    ) -> ListAccessGrantsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_access_profiles"]
    ) -> ListAccessProfilesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_alerts"]
    ) -> ListAlertsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_anomalies"]
    ) -> ListAnomaliesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_domain_access_grants_for_organization"]
    ) -> ListDomainAccessGrantsForOrganizationPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_domains"]
    ) -> ListDomainsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_experiment_runs"]
    ) -> ListExperimentRunsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_experiments"]
    ) -> ListExperimentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_integrations"]
    ) -> ListIntegrationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_lookups"]
    ) -> ListLookupsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_observations"]
    ) -> ListObservationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_omni_dashboards"]
    ) -> ListOmniDashboardsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_omni_slos"]
    ) -> ListOmniSlosPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_spaces_for_organization"]
    ) -> ListSpacesForOrganizationPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_spaces"]
    ) -> ListSpacesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_telemetry_fields"]
    ) -> ListTelemetryFieldsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_telemetry_query_sessions"]
    ) -> ListTelemetryQuerySessionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_views"]
    ) -> ListViewsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["search_principals"]
    ) -> SearchPrincipalsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatchomni/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudwatchomni/client/#get_paginator)
        """
