r'''
# CDKTN prebuilt bindings for hashicorp/aws provider version 6.75.0

This repo builds and publishes the [Terraform aws provider](https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs) bindings for [CDK Terrain](https://cdktn.io).

## Available Packages

### NPM

The npm package is available at [https://www.npmjs.com/package/@cdktn/provider-aws](https://www.npmjs.com/package/@cdktn/provider-aws).

`npm install @cdktn/provider-aws`

### PyPI

The PyPI package is available at [https://pypi.org/project/cdktn-provider-aws](https://pypi.org/project/cdktn-provider-aws).

`pipenv install cdktn-provider-aws`

### Nuget

The Nuget package is available at [https://www.nuget.org/packages/Io.Cdktn.Providers.Aws](https://www.nuget.org/packages/Io.Cdktn.Providers.Aws).

`dotnet add package Io.Cdktn.Providers.Aws`

### Maven

The Maven package is available at [https://mvnrepository.com/artifact/io.cdktn/cdktn-provider-aws](https://mvnrepository.com/artifact/io.cdktn/cdktn-provider-aws).

```
<dependency>
    <groupId>io.cdktn</groupId>
    <artifactId>cdktn-provider-aws</artifactId>
    <version>[REPLACE WITH DESIRED VERSION]</version>
</dependency>
```

### Go

The go package is generated into the [`github.com/cdktn-io/cdktn-provider-aws-go`](https://github.com/cdktn-io/cdktn-provider-aws-go) package.

`go get github.com/cdktn-io/cdktn-provider-aws-go/aws/<version>`

Where `<version>` is the version of the prebuilt provider you would like to use e.g. `v11`. The full module name can be found
within the [go.mod](https://github.com/cdktn-io/cdktn-provider-aws-go/blob/main/aws/go.mod#L1) file.

That module holds the provider itself. Resources and data sources are published as one module per group, each in its own top-level directory of the [Go repository](https://github.com/cdktn-io/cdktn-provider-aws-go):

`go get github.com/cdktn-io/cdktn-provider-aws-go/<group>/<version>`

and imported as `github.com/cdktn-io/cdktn-provider-aws-go/<group>/<version>/<resource>`.

Keep the provider module and every group module you use on the same version. They share the provider's JavaScript assembly, which ships in the provider module, so a group module from another release may not match it at runtime.

## Docs

Find auto-generated docs for this provider here:

* [Typescript](./docs/API.typescript.md)
* [Python](./docs/API.python.md)
* [Java](./docs/API.java.md)
* [C#](./docs/API.csharp.md)
* [Go](./docs/API.go.md)

You can also visit a hosted version of the documentation on [constructs.dev](https://constructs.dev/packages/@cdktn/provider-aws).

## Versioning

This project is explicitly not tracking the Terraform aws provider version 1:1. In fact, it always tracks `latest` of `~> 6.0` with every release. If there are scenarios where you explicitly have to pin your provider version, you can do so by [generating the provider constructs manually](https://cdktn.io/docs/concepts/providers#import-providers).

These are the upstream dependencies:

* [CDK Terrain](https://cdktn.io) - Last official release
* [Terraform aws provider](https://registry.terraform.io/providers/hashicorp/aws/6.75.0)
* [Terraform Engine](https://terraform.io)

If there are breaking changes (backward incompatible) in any of the above, the major version of this project will be bumped.

## Features / Issues / Bugs

Please report bugs and issues to the [CDK Terrain](https://cdktn.io) project:

* [Create bug report](https://github.com/open-constructs/cdk-terrain/issues)
* [Create feature request](https://github.com/open-constructs/cdk-terrain/issues)

## Contributing

### Projen

This is mostly based on [Projen](https://projen.io), which takes care of generating the entire repository.

### cdktn-provider-project based on Projen

There's a custom [project builder](https://github.com/cdktn-io/cdktn-provider-project) which encapsulate the common settings for all `cdktn` prebuilt providers.

### Provider Version

The provider version can be adjusted in [./.projenrc.js](./.projenrc.js).

### Repository Management

The repository is managed by [CDKTN Repository Manager](https://github.com/cdktn-io/cdktn-repository-manager/).
'''
from pkgutil import extend_path
__path__ = extend_path(__path__, __name__)

import abc
import builtins
import datetime
import enum
import importlib as _importlib
import typing

import jsii
import publication
import typing_extensions

from jsii._type_checking import cached_type_hints, check_type


from ._jsii import *

__all__ = [
    "accessanalyzer_analyzer",
    "accessanalyzer_archive_rule",
    "account_alternate_contact",
    "account_primary_contact",
    "account_region",
    "accountaccess_application",
    "accountaccess_entitlement",
    "acm_certificate",
    "acm_certificate_validation",
    "acmpca_certificate",
    "acmpca_certificate_authority",
    "acmpca_certificate_authority_certificate",
    "acmpca_permission",
    "acmpca_policy",
    "agentregistry_registry",
    "alb",
    "alb_listener",
    "alb_listener_certificate",
    "alb_listener_rule",
    "alb_target_group",
    "alb_target_group_attachment",
    "ami",
    "ami_copy",
    "ami_from_instance",
    "ami_launch_permission",
    "amplify_app",
    "amplify_backend_environment",
    "amplify_branch",
    "amplify_domain_association",
    "amplify_webhook",
    "api_gateway_account",
    "api_gateway_api_key",
    "api_gateway_authorizer",
    "api_gateway_base_path_mapping",
    "api_gateway_client_certificate",
    "api_gateway_deployment",
    "api_gateway_documentation_part",
    "api_gateway_documentation_version",
    "api_gateway_domain_name",
    "api_gateway_domain_name_access_association",
    "api_gateway_gateway_response",
    "api_gateway_integration",
    "api_gateway_integration_response",
    "api_gateway_method",
    "api_gateway_method_response",
    "api_gateway_method_settings",
    "api_gateway_model",
    "api_gateway_request_validator",
    "api_gateway_resource",
    "api_gateway_rest_api",
    "api_gateway_rest_api_policy",
    "api_gateway_rest_api_put",
    "api_gateway_stage",
    "api_gateway_usage_plan",
    "api_gateway_usage_plan_key",
    "api_gateway_vpc_link",
    "apigatewayv2_api",
    "apigatewayv2_api_mapping",
    "apigatewayv2_authorizer",
    "apigatewayv2_deployment",
    "apigatewayv2_domain_name",
    "apigatewayv2_integration",
    "apigatewayv2_integration_response",
    "apigatewayv2_model",
    "apigatewayv2_route",
    "apigatewayv2_route_response",
    "apigatewayv2_routing_rule",
    "apigatewayv2_stage",
    "apigatewayv2_vpc_link",
    "app_cookie_stickiness_policy",
    "appautoscaling_policy",
    "appautoscaling_scheduled_action",
    "appautoscaling_target",
    "appconfig_application",
    "appconfig_configuration_profile",
    "appconfig_deployment",
    "appconfig_deployment_strategy",
    "appconfig_environment",
    "appconfig_extension",
    "appconfig_extension_association",
    "appconfig_hosted_configuration_version",
    "appfabric_app_authorization",
    "appfabric_app_authorization_connection",
    "appfabric_app_bundle",
    "appfabric_ingestion",
    "appfabric_ingestion_destination",
    "appflow_connector_profile",
    "appflow_flow",
    "appintegrations_data_integration",
    "appintegrations_event_integration",
    "applicationinsights_application",
    "appmesh_gateway_route",
    "appmesh_mesh",
    "appmesh_route",
    "appmesh_virtual_gateway",
    "appmesh_virtual_node",
    "appmesh_virtual_router",
    "appmesh_virtual_service",
    "apprunner_auto_scaling_configuration_version",
    "apprunner_connection",
    "apprunner_custom_domain_association",
    "apprunner_default_auto_scaling_configuration_version",
    "apprunner_deployment",
    "apprunner_observability_configuration",
    "apprunner_service",
    "apprunner_vpc_connector",
    "apprunner_vpc_ingress_connection",
    "appstream_directory_config",
    "appstream_fleet",
    "appstream_fleet_stack_association",
    "appstream_image_builder",
    "appstream_stack",
    "appstream_user",
    "appstream_user_stack_association",
    "appsync_api",
    "appsync_api_cache",
    "appsync_api_key",
    "appsync_channel_namespace",
    "appsync_datasource",
    "appsync_domain_name",
    "appsync_domain_name_api_association",
    "appsync_function",
    "appsync_graphql_api",
    "appsync_resolver",
    "appsync_source_api_association",
    "appsync_type",
    "arcregionswitch_plan",
    "arczonalshift_autoshift_observer_notification_status",
    "arczonalshift_zonal_autoshift_configuration",
    "athena_capacity_reservation",
    "athena_data_catalog",
    "athena_database",
    "athena_named_query",
    "athena_prepared_statement",
    "athena_workgroup",
    "auditmanager_account_registration",
    "auditmanager_assessment",
    "auditmanager_assessment_delegation",
    "auditmanager_assessment_report",
    "auditmanager_control",
    "auditmanager_framework",
    "auditmanager_framework_share",
    "auditmanager_organization_admin_account_registration",
    "autoscaling_attachment",
    "autoscaling_group",
    "autoscaling_group_tag",
    "autoscaling_lifecycle_hook",
    "autoscaling_notification",
    "autoscaling_policy",
    "autoscaling_schedule",
    "autoscaling_traffic_source_attachment",
    "autoscalingplans_scaling_plan",
    "backup_framework",
    "backup_global_settings",
    "backup_logically_air_gapped_vault",
    "backup_plan",
    "backup_region_settings",
    "backup_report_plan",
    "backup_restore_testing_plan",
    "backup_restore_testing_selection",
    "backup_selection",
    "backup_vault",
    "backup_vault_lock_configuration",
    "backup_vault_notifications",
    "backup_vault_policy",
    "batch_compute_environment",
    "batch_job_definition",
    "batch_job_queue",
    "batch_scheduling_policy",
    "bcmdataexports_export",
    "bedrock_custom_model",
    "bedrock_enforced_guardrail_configuration",
    "bedrock_evaluation_job",
    "bedrock_foundation_model_agreement",
    "bedrock_guardrail",
    "bedrock_guardrail_resource_policy",
    "bedrock_guardrail_version",
    "bedrock_inference_profile",
    "bedrock_model_invocation_job",
    "bedrock_model_invocation_logging_configuration",
    "bedrock_provisioned_model_throughput",
    "bedrock_use_case_for_model_access",
    "bedrockagent_agent",
    "bedrockagent_agent_action_group",
    "bedrockagent_agent_alias",
    "bedrockagent_agent_collaborator",
    "bedrockagent_agent_knowledge_base_association",
    "bedrockagent_data_source",
    "bedrockagent_flow",
    "bedrockagent_knowledge_base",
    "bedrockagent_prompt",
    "bedrockagentcore_agent_runtime",
    "bedrockagentcore_agent_runtime_endpoint",
    "bedrockagentcore_api_key_credential_provider",
    "bedrockagentcore_browser",
    "bedrockagentcore_browser_profile",
    "bedrockagentcore_code_interpreter",
    "bedrockagentcore_evaluator",
    "bedrockagentcore_gateway",
    "bedrockagentcore_gateway_rule",
    "bedrockagentcore_gateway_target",
    "bedrockagentcore_harness",
    "bedrockagentcore_memory",
    "bedrockagentcore_memory_strategy",
    "bedrockagentcore_oauth2_credential_provider",
    "bedrockagentcore_online_evaluation_config",
    "bedrockagentcore_policy",
    "bedrockagentcore_policy_engine",
    "bedrockagentcore_registry",
    "bedrockagentcore_resource_policy",
    "bedrockagentcore_token_vault_cmk",
    "bedrockagentcore_workload_identity",
    "bedrockdataautomation_blueprint",
    "bedrockdataautomation_library",
    "bedrockdataautomation_project",
    "billing_view",
    "budgets_budget",
    "budgets_budget_action",
    "ce_anomaly_monitor",
    "ce_anomaly_subscription",
    "ce_cost_allocation_tag",
    "ce_cost_category",
    "chatbot_slack_channel_configuration",
    "chatbot_teams_channel_configuration",
    "chime_voice_connector",
    "chime_voice_connector_group",
    "chime_voice_connector_logging",
    "chime_voice_connector_origination",
    "chime_voice_connector_streaming",
    "chime_voice_connector_termination",
    "chime_voice_connector_termination_credentials",
    "chimesdkmediapipelines_media_insights_pipeline_configuration",
    "chimesdkvoice_global_settings",
    "chimesdkvoice_sip_media_application",
    "chimesdkvoice_sip_rule",
    "chimesdkvoice_voice_profile_domain",
    "cleanrooms_collaboration",
    "cleanrooms_configured_table",
    "cleanrooms_membership",
    "cloud9_environment_ec2",
    "cloud9_environment_membership",
    "cloudcontrolapi_resource",
    "cloudformation_stack",
    "cloudformation_stack_instances",
    "cloudformation_stack_set",
    "cloudformation_stack_set_instance",
    "cloudformation_type",
    "cloudfront_anycast_ip_list",
    "cloudfront_cache_policy",
    "cloudfront_connection_function",
    "cloudfront_connection_group",
    "cloudfront_continuous_deployment_policy",
    "cloudfront_distribution",
    "cloudfront_distribution_tenant",
    "cloudfront_field_level_encryption_config",
    "cloudfront_field_level_encryption_profile",
    "cloudfront_function",
    "cloudfront_key_group",
    "cloudfront_key_value_store",
    "cloudfront_monitoring_subscription",
    "cloudfront_multitenant_distribution",
    "cloudfront_origin_access_control",
    "cloudfront_origin_access_identity",
    "cloudfront_origin_request_policy",
    "cloudfront_public_key",
    "cloudfront_realtime_log_config",
    "cloudfront_response_headers_policy",
    "cloudfront_trust_store",
    "cloudfront_vpc_origin",
    "cloudfrontkeyvaluestore_key",
    "cloudfrontkeyvaluestore_keys_exclusive",
    "cloudhsm_v2_cluster",
    "cloudhsm_v2_hsm",
    "cloudsearch_domain",
    "cloudsearch_domain_service_access_policy",
    "cloudtrail",
    "cloudtrail_event_data_store",
    "cloudtrail_organization_delegated_admin_account",
    "cloudwatch_alarm_mute_rule",
    "cloudwatch_composite_alarm",
    "cloudwatch_contributor_insight_rule",
    "cloudwatch_contributor_managed_insight_rule",
    "cloudwatch_dashboard",
    "cloudwatch_event_api_destination",
    "cloudwatch_event_archive",
    "cloudwatch_event_bus",
    "cloudwatch_event_bus_policy",
    "cloudwatch_event_connection",
    "cloudwatch_event_endpoint",
    "cloudwatch_event_permission",
    "cloudwatch_event_rule",
    "cloudwatch_event_target",
    "cloudwatch_log_account_policy",
    "cloudwatch_log_anomaly_detector",
    "cloudwatch_log_data_protection_policy",
    "cloudwatch_log_delivery",
    "cloudwatch_log_delivery_destination",
    "cloudwatch_log_delivery_destination_policy",
    "cloudwatch_log_delivery_source",
    "cloudwatch_log_destination",
    "cloudwatch_log_destination_policy",
    "cloudwatch_log_group",
    "cloudwatch_log_index_policy",
    "cloudwatch_log_metric_filter",
    "cloudwatch_log_resource_policy",
    "cloudwatch_log_s3_table_integration_source",
    "cloudwatch_log_storage_tier_policy",
    "cloudwatch_log_stream",
    "cloudwatch_log_subscription_filter",
    "cloudwatch_log_transformer",
    "cloudwatch_metric_alarm",
    "cloudwatch_metric_stream",
    "cloudwatch_otel_enrichment",
    "cloudwatch_query_definition",
    "cloudwatch_resource_metrics_configuration",
    "cloudwatchomni_access_grant",
    "cloudwatchomni_access_profile",
    "cloudwatchomni_alert",
    "cloudwatchomni_dashboard",
    "cloudwatchomni_domain",
    "cloudwatchomni_organization_access_grant",
    "cloudwatchomni_organization_domain",
    "cloudwatchomni_space",
    "cloudwatchomni_view",
    "codeartifact_domain",
    "codeartifact_domain_permissions_policy",
    "codeartifact_repository",
    "codeartifact_repository_permissions_policy",
    "codebuild_fleet",
    "codebuild_project",
    "codebuild_report_group",
    "codebuild_resource_policy",
    "codebuild_source_credential",
    "codebuild_webhook",
    "codecatalyst_dev_environment",
    "codecatalyst_project",
    "codecatalyst_source_repository",
    "codecommit_approval_rule_template",
    "codecommit_approval_rule_template_association",
    "codecommit_repository",
    "codecommit_trigger",
    "codeconnections_connection",
    "codeconnections_host",
    "codedeploy_app",
    "codedeploy_deployment_config",
    "codedeploy_deployment_group",
    "codeguruprofiler_profiling_group",
    "codegurureviewer_repository_association",
    "codepipeline",
    "codepipeline_custom_action_type",
    "codepipeline_webhook",
    "codestarconnections_connection",
    "codestarconnections_host",
    "codestarnotifications_notification_rule",
    "cognito_identity_pool",
    "cognito_identity_pool_provider_principal_tag",
    "cognito_identity_pool_roles_attachment",
    "cognito_identity_provider",
    "cognito_log_delivery_configuration",
    "cognito_managed_login_branding",
    "cognito_managed_user_pool_client",
    "cognito_resource_server",
    "cognito_risk_configuration",
    "cognito_user",
    "cognito_user_group",
    "cognito_user_in_group",
    "cognito_user_pool",
    "cognito_user_pool_client",
    "cognito_user_pool_domain",
    "cognito_user_pool_ui_customization",
    "comprehend_document_classifier",
    "comprehend_entity_recognizer",
    "computeoptimizer_enrollment_status",
    "computeoptimizer_recommendation_preferences",
    "config_aggregate_authorization",
    "config_config_rule",
    "config_configuration_aggregator",
    "config_configuration_recorder",
    "config_configuration_recorder_status",
    "config_conformance_pack",
    "config_connector",
    "config_delivery_channel",
    "config_organization_conformance_pack",
    "config_organization_custom_policy_rule",
    "config_organization_custom_rule",
    "config_organization_managed_rule",
    "config_remediation_configuration",
    "config_retention_configuration",
    "connect_bot_association",
    "connect_contact_flow",
    "connect_contact_flow_module",
    "connect_hours_of_operation",
    "connect_instance",
    "connect_instance_storage_config",
    "connect_lambda_function_association",
    "connect_phone_number",
    "connect_phone_number_contact_flow_association",
    "connect_queue",
    "connect_quick_connect",
    "connect_routing_profile",
    "connect_security_profile",
    "connect_user",
    "connect_user_hierarchy_group",
    "connect_user_hierarchy_structure",
    "connect_vocabulary",
    "continuum_collector",
    "continuum_integration",
    "controltower_baseline",
    "controltower_control",
    "controltower_landing_zone",
    "costoptimizationhub_enrollment_status",
    "costoptimizationhub_preferences",
    "cur_report_definition",
    "customer_gateway",
    "customerprofiles_domain",
    "customerprofiles_profile",
    "data_aws_account_primary_contact",
    "data_aws_account_regions",
    "data_aws_accountaccess_application",
    "data_aws_accountaccess_entitlements",
    "data_aws_acm_certificate",
    "data_aws_acmpca_certificate",
    "data_aws_acmpca_certificate_authority",
    "data_aws_agentregistry_registry",
    "data_aws_alb",
    "data_aws_alb_listener",
    "data_aws_alb_target_group",
    "data_aws_ami",
    "data_aws_ami_ids",
    "data_aws_api_gateway_api_key",
    "data_aws_api_gateway_api_keys",
    "data_aws_api_gateway_authorizer",
    "data_aws_api_gateway_authorizers",
    "data_aws_api_gateway_domain_name",
    "data_aws_api_gateway_export",
    "data_aws_api_gateway_resource",
    "data_aws_api_gateway_rest_api",
    "data_aws_api_gateway_sdk",
    "data_aws_api_gateway_vpc_link",
    "data_aws_apigatewayv2_api",
    "data_aws_apigatewayv2_apis",
    "data_aws_apigatewayv2_export",
    "data_aws_apigatewayv2_vpc_link",
    "data_aws_appconfig_application",
    "data_aws_appconfig_configuration_profile",
    "data_aws_appconfig_configuration_profiles",
    "data_aws_appconfig_environment",
    "data_aws_appconfig_environments",
    "data_aws_appintegrations_event_integration",
    "data_aws_appmesh_gateway_route",
    "data_aws_appmesh_mesh",
    "data_aws_appmesh_route",
    "data_aws_appmesh_virtual_gateway",
    "data_aws_appmesh_virtual_node",
    "data_aws_appmesh_virtual_router",
    "data_aws_appmesh_virtual_service",
    "data_aws_apprunner_hosted_zone_id",
    "data_aws_appstream_image",
    "data_aws_arcregionswitch_plan",
    "data_aws_arcregionswitch_route53_health_checks",
    "data_aws_arn",
    "data_aws_athena_named_query",
    "data_aws_auditmanager_control",
    "data_aws_auditmanager_framework",
    "data_aws_autoscaling_group",
    "data_aws_autoscaling_groups",
    "data_aws_availability_zone",
    "data_aws_availability_zones",
    "data_aws_backup_framework",
    "data_aws_backup_plan",
    "data_aws_backup_report_plan",
    "data_aws_backup_selection",
    "data_aws_backup_vault",
    "data_aws_batch_compute_environment",
    "data_aws_batch_job_definition",
    "data_aws_batch_job_queue",
    "data_aws_batch_scheduling_policy",
    "data_aws_bedrock_custom_model",
    "data_aws_bedrock_custom_models",
    "data_aws_bedrock_foundation_model",
    "data_aws_bedrock_foundation_model_agreement_offers",
    "data_aws_bedrock_foundation_models",
    "data_aws_bedrock_inference_profile",
    "data_aws_bedrock_inference_profiles",
    "data_aws_bedrock_use_case_for_model_access",
    "data_aws_bedrockagent_agent_versions",
    "data_aws_billing_service_account",
    "data_aws_billing_views",
    "data_aws_budgets_budget",
    "data_aws_caller_identity",
    "data_aws_canonical_user_id",
    "data_aws_ce_cost_category",
    "data_aws_ce_tags",
    "data_aws_chatbot_slack_workspace",
    "data_aws_cloudcontrolapi_resource",
    "data_aws_cloudformation_export",
    "data_aws_cloudformation_stack",
    "data_aws_cloudformation_type",
    "data_aws_cloudfront_cache_policy",
    "data_aws_cloudfront_connection_group",
    "data_aws_cloudfront_distribution",
    "data_aws_cloudfront_distribution_tenant",
    "data_aws_cloudfront_function",
    "data_aws_cloudfront_log_delivery_canonical_user_id",
    "data_aws_cloudfront_origin_access_control",
    "data_aws_cloudfront_origin_access_identities",
    "data_aws_cloudfront_origin_access_identity",
    "data_aws_cloudfront_origin_request_policy",
    "data_aws_cloudfront_realtime_log_config",
    "data_aws_cloudfront_response_headers_policy",
    "data_aws_cloudhsm_v2_cluster",
    "data_aws_cloudtrail_service_account",
    "data_aws_cloudwatch_contributor_managed_insight_rules",
    "data_aws_cloudwatch_event_bus",
    "data_aws_cloudwatch_event_buses",
    "data_aws_cloudwatch_event_connection",
    "data_aws_cloudwatch_event_source",
    "data_aws_cloudwatch_log_data_protection_policy_document",
    "data_aws_cloudwatch_log_group",
    "data_aws_cloudwatch_log_groups",
    "data_aws_codeartifact_authorization_token",
    "data_aws_codeartifact_repository_endpoint",
    "data_aws_codebuild_fleet",
    "data_aws_codecatalyst_dev_environment",
    "data_aws_codecommit_approval_rule_template",
    "data_aws_codecommit_repository",
    "data_aws_codeguruprofiler_profiling_group",
    "data_aws_codestarconnections_connection",
    "data_aws_cognito_identity_pool",
    "data_aws_cognito_user_group",
    "data_aws_cognito_user_groups",
    "data_aws_cognito_user_pool",
    "data_aws_cognito_user_pool_client",
    "data_aws_cognito_user_pool_clients",
    "data_aws_cognito_user_pool_signing_certificate",
    "data_aws_cognito_user_pools",
    "data_aws_connect_bot_association",
    "data_aws_connect_contact_flow",
    "data_aws_connect_contact_flow_module",
    "data_aws_connect_hours_of_operation",
    "data_aws_connect_instance",
    "data_aws_connect_instance_storage_config",
    "data_aws_connect_lambda_function_association",
    "data_aws_connect_prompt",
    "data_aws_connect_queue",
    "data_aws_connect_quick_connect",
    "data_aws_connect_routing_profile",
    "data_aws_connect_security_profile",
    "data_aws_connect_user",
    "data_aws_connect_user_hierarchy_group",
    "data_aws_connect_user_hierarchy_structure",
    "data_aws_connect_vocabulary",
    "data_aws_controltower_controls",
    "data_aws_cur_report_definition",
    "data_aws_customer_gateway",
    "data_aws_datapipeline_pipeline",
    "data_aws_datapipeline_pipeline_definition",
    "data_aws_datazone_domain",
    "data_aws_datazone_environment_blueprint",
    "data_aws_db_cluster_snapshot",
    "data_aws_db_event_categories",
    "data_aws_db_instance",
    "data_aws_db_instances",
    "data_aws_db_parameter_group",
    "data_aws_db_proxy",
    "data_aws_db_snapshot",
    "data_aws_db_subnet_group",
    "data_aws_default_tags",
    "data_aws_devopsguru_notification_channel",
    "data_aws_devopsguru_resource_collection",
    "data_aws_directory_service_directory",
    "data_aws_dms_certificate",
    "data_aws_dms_endpoint",
    "data_aws_dms_replication_instance",
    "data_aws_dms_replication_subnet_group",
    "data_aws_dms_replication_task",
    "data_aws_docdb_engine_version",
    "data_aws_docdb_orderable_db_instance",
    "data_aws_dx_connection",
    "data_aws_dx_gateway",
    "data_aws_dx_location",
    "data_aws_dx_locations",
    "data_aws_dx_router_configuration",
    "data_aws_dynamodb_backups",
    "data_aws_dynamodb_table",
    "data_aws_dynamodb_table_item",
    "data_aws_dynamodb_tables",
    "data_aws_ebs_default_kms_key",
    "data_aws_ebs_encryption_by_default",
    "data_aws_ebs_snapshot",
    "data_aws_ebs_snapshot_ids",
    "data_aws_ebs_volume",
    "data_aws_ebs_volumes",
    "data_aws_ec2_capacity_block_offering",
    "data_aws_ec2_capacity_block_reservation",
    "data_aws_ec2_client_vpn_endpoint",
    "data_aws_ec2_coip_pool",
    "data_aws_ec2_coip_pools",
    "data_aws_ec2_host",
    "data_aws_ec2_hosts",
    "data_aws_ec2_instance_type",
    "data_aws_ec2_instance_type_offering",
    "data_aws_ec2_instance_type_offerings",
    "data_aws_ec2_instance_types",
    "data_aws_ec2_local_gateway",
    "data_aws_ec2_local_gateway_route_table",
    "data_aws_ec2_local_gateway_route_tables",
    "data_aws_ec2_local_gateway_virtual_interface",
    "data_aws_ec2_local_gateway_virtual_interface_group",
    "data_aws_ec2_local_gateway_virtual_interface_groups",
    "data_aws_ec2_local_gateways",
    "data_aws_ec2_managed_prefix_list",
    "data_aws_ec2_managed_prefix_lists",
    "data_aws_ec2_network_insights_analysis",
    "data_aws_ec2_network_insights_path",
    "data_aws_ec2_public_ipv4_pool",
    "data_aws_ec2_public_ipv4_pools",
    "data_aws_ec2_serial_console_access",
    "data_aws_ec2_service_link_virtual_interface",
    "data_aws_ec2_service_link_virtual_interfaces",
    "data_aws_ec2_spot_price",
    "data_aws_ec2_transit_gateway",
    "data_aws_ec2_transit_gateway_attachment",
    "data_aws_ec2_transit_gateway_attachments",
    "data_aws_ec2_transit_gateway_connect",
    "data_aws_ec2_transit_gateway_connect_peer",
    "data_aws_ec2_transit_gateway_dx_gateway_attachment",
    "data_aws_ec2_transit_gateway_multicast_domain",
    "data_aws_ec2_transit_gateway_peering_attachment",
    "data_aws_ec2_transit_gateway_peering_attachments",
    "data_aws_ec2_transit_gateway_route_table",
    "data_aws_ec2_transit_gateway_route_table_associations",
    "data_aws_ec2_transit_gateway_route_table_propagations",
    "data_aws_ec2_transit_gateway_route_table_routes",
    "data_aws_ec2_transit_gateway_route_tables",
    "data_aws_ec2_transit_gateway_vpc_attachment",
    "data_aws_ec2_transit_gateway_vpc_attachments",
    "data_aws_ec2_transit_gateway_vpn_attachment",
    "data_aws_ecr_authorization_token",
    "data_aws_ecr_image",
    "data_aws_ecr_images",
    "data_aws_ecr_lifecycle_policy_document",
    "data_aws_ecr_pull_through_cache_rule",
    "data_aws_ecr_repositories",
    "data_aws_ecr_repository",
    "data_aws_ecr_repository_creation_template",
    "data_aws_ecrpublic_authorization_token",
    "data_aws_ecrpublic_images",
    "data_aws_ecs_cluster",
    "data_aws_ecs_clusters",
    "data_aws_ecs_container_definition",
    "data_aws_ecs_service",
    "data_aws_ecs_task_definition",
    "data_aws_ecs_task_execution",
    "data_aws_efs_access_point",
    "data_aws_efs_access_points",
    "data_aws_efs_file_system",
    "data_aws_efs_mount_target",
    "data_aws_eip",
    "data_aws_eips",
    "data_aws_eks_access_entry",
    "data_aws_eks_access_policies",
    "data_aws_eks_addon",
    "data_aws_eks_addon_version",
    "data_aws_eks_cluster",
    "data_aws_eks_cluster_auth",
    "data_aws_eks_cluster_versions",
    "data_aws_eks_clusters",
    "data_aws_eks_node_group",
    "data_aws_eks_node_groups",
    "data_aws_elastic_beanstalk_application",
    "data_aws_elastic_beanstalk_hosted_zone",
    "data_aws_elastic_beanstalk_solution_stack",
    "data_aws_elasticache_cluster",
    "data_aws_elasticache_replication_group",
    "data_aws_elasticache_reserved_cache_node_offering",
    "data_aws_elasticache_serverless_cache",
    "data_aws_elasticache_service_update_actions",
    "data_aws_elasticache_service_updates",
    "data_aws_elasticache_subnet_group",
    "data_aws_elasticache_user",
    "data_aws_elasticsearch_domain",
    "data_aws_elb",
    "data_aws_elb_hosted_zone_id",
    "data_aws_elb_service_account",
    "data_aws_emr_release_labels",
    "data_aws_emr_supported_instance_types",
    "data_aws_emrcontainers_virtual_cluster",
    "data_aws_fis_experiment_templates",
    "data_aws_fsx_ontap_file_system",
    "data_aws_fsx_ontap_storage_virtual_machine",
    "data_aws_fsx_ontap_storage_virtual_machines",
    "data_aws_fsx_openzfs_snapshot",
    "data_aws_fsx_windows_file_system",
    "data_aws_globalaccelerator_accelerator",
    "data_aws_globalaccelerator_custom_routing_accelerator",
    "data_aws_glue_catalog",
    "data_aws_glue_catalog_table",
    "data_aws_glue_connection",
    "data_aws_glue_data_catalog_encryption_settings",
    "data_aws_glue_registry",
    "data_aws_glue_script",
    "data_aws_grafana_workspace",
    "data_aws_guardduty_detector",
    "data_aws_guardduty_finding_ids",
    "data_aws_iam_access_keys",
    "data_aws_iam_account_alias",
    "data_aws_iam_group",
    "data_aws_iam_instance_profile",
    "data_aws_iam_instance_profiles",
    "data_aws_iam_openid_connect_provider",
    "data_aws_iam_outbound_web_identity_federation",
    "data_aws_iam_policy",
    "data_aws_iam_policy_document",
    "data_aws_iam_principal_policy_simulation",
    "data_aws_iam_role",
    "data_aws_iam_role_policies",
    "data_aws_iam_role_policy_attachments",
    "data_aws_iam_roles",
    "data_aws_iam_saml_provider",
    "data_aws_iam_server_certificate",
    "data_aws_iam_session_context",
    "data_aws_iam_user",
    "data_aws_iam_user_ssh_key",
    "data_aws_iam_users",
    "data_aws_identitystore_group",
    "data_aws_identitystore_group_memberships",
    "data_aws_identitystore_groups",
    "data_aws_identitystore_user",
    "data_aws_identitystore_users",
    "data_aws_imagebuilder_component",
    "data_aws_imagebuilder_components",
    "data_aws_imagebuilder_container_recipe",
    "data_aws_imagebuilder_container_recipes",
    "data_aws_imagebuilder_distribution_configuration",
    "data_aws_imagebuilder_distribution_configurations",
    "data_aws_imagebuilder_image",
    "data_aws_imagebuilder_image_pipeline",
    "data_aws_imagebuilder_image_pipelines",
    "data_aws_imagebuilder_image_recipe",
    "data_aws_imagebuilder_image_recipes",
    "data_aws_imagebuilder_infrastructure_configuration",
    "data_aws_imagebuilder_infrastructure_configurations",
    "data_aws_inspector_rules_packages",
    "data_aws_instance",
    "data_aws_instances",
    "data_aws_internet_gateway",
    "data_aws_iot_endpoint",
    "data_aws_iot_registration_code",
    "data_aws_ip_ranges",
    "data_aws_ivs_stream_key",
    "data_aws_kendra_experience",
    "data_aws_kendra_faq",
    "data_aws_kendra_index",
    "data_aws_kendra_query_suggestions_block_list",
    "data_aws_kendra_thesaurus",
    "data_aws_key_pair",
    "data_aws_kinesis_firehose_delivery_stream",
    "data_aws_kinesis_stream",
    "data_aws_kinesis_stream_consumer",
    "data_aws_kms_alias",
    "data_aws_kms_ciphertext",
    "data_aws_kms_custom_key_store",
    "data_aws_kms_key",
    "data_aws_kms_public_key",
    "data_aws_kms_secret",
    "data_aws_kms_secrets",
    "data_aws_lakeformation_data_lake_settings",
    "data_aws_lakeformation_permissions",
    "data_aws_lakeformation_resource",
    "data_aws_lambda_alias",
    "data_aws_lambda_code_signing_config",
    "data_aws_lambda_function",
    "data_aws_lambda_function_url",
    "data_aws_lambda_functions",
    "data_aws_lambda_invocation",
    "data_aws_lambda_layer_version",
    "data_aws_lambdamicrovms_image_version",
    "data_aws_lambdaweb_function",
    "data_aws_lambdaweb_function_endpoint",
    "data_aws_launch_configuration",
    "data_aws_launch_template",
    "data_aws_lb",
    "data_aws_lb_hosted_zone_id",
    "data_aws_lb_listener",
    "data_aws_lb_listener_rule",
    "data_aws_lb_target_group",
    "data_aws_lb_trust_store",
    "data_aws_lbs",
    "data_aws_lex_bot",
    "data_aws_lex_bot_alias",
    "data_aws_lex_intent",
    "data_aws_lex_slot_type",
    "data_aws_licensemanager_grants",
    "data_aws_licensemanager_received_license",
    "data_aws_licensemanager_received_licenses",
    "data_aws_location_geofence_collection",
    "data_aws_location_map",
    "data_aws_location_place_index",
    "data_aws_location_route_calculator",
    "data_aws_location_tracker",
    "data_aws_location_tracker_association",
    "data_aws_location_tracker_associations",
    "data_aws_media_convert_queue",
    "data_aws_medialive_input",
    "data_aws_memorydb_acl",
    "data_aws_memorydb_cluster",
    "data_aws_memorydb_parameter_group",
    "data_aws_memorydb_snapshot",
    "data_aws_memorydb_subnet_group",
    "data_aws_memorydb_user",
    "data_aws_mq_broker",
    "data_aws_mq_broker_engine_types",
    "data_aws_mq_broker_instance_type_offerings",
    "data_aws_msk_bootstrap_brokers",
    "data_aws_msk_broker_nodes",
    "data_aws_msk_cluster",
    "data_aws_msk_configuration",
    "data_aws_msk_kafka_version",
    "data_aws_msk_topic",
    "data_aws_msk_vpc_connection",
    "data_aws_mskconnect_connector",
    "data_aws_mskconnect_custom_plugin",
    "data_aws_mskconnect_worker_configuration",
    "data_aws_nat_gateway",
    "data_aws_nat_gateways",
    "data_aws_neptune_engine_version",
    "data_aws_neptune_orderable_db_instance",
    "data_aws_network_acls",
    "data_aws_network_interface",
    "data_aws_network_interfaces",
    "data_aws_networkfirewall_firewall",
    "data_aws_networkfirewall_firewall_policy",
    "data_aws_networkfirewall_resource_policy",
    "data_aws_networkmanager_connection",
    "data_aws_networkmanager_connections",
    "data_aws_networkmanager_core_network",
    "data_aws_networkmanager_core_network_policy_document",
    "data_aws_networkmanager_device",
    "data_aws_networkmanager_devices",
    "data_aws_networkmanager_global_network",
    "data_aws_networkmanager_global_networks",
    "data_aws_networkmanager_link",
    "data_aws_networkmanager_links",
    "data_aws_networkmanager_site",
    "data_aws_networkmanager_sites",
    "data_aws_oam_link",
    "data_aws_oam_links",
    "data_aws_oam_sink",
    "data_aws_oam_sinks",
    "data_aws_observabilityadmin_dataset_integration",
    "data_aws_odb_autonomous_database",
    "data_aws_odb_cloud_autonomous_vm_cluster",
    "data_aws_odb_cloud_autonomous_vm_clusters",
    "data_aws_odb_cloud_exadata_infrastructure",
    "data_aws_odb_cloud_exadata_infrastructures",
    "data_aws_odb_cloud_vm_cluster",
    "data_aws_odb_cloud_vm_clusters",
    "data_aws_odb_db_node",
    "data_aws_odb_db_nodes",
    "data_aws_odb_db_server",
    "data_aws_odb_db_servers",
    "data_aws_odb_db_system_shapes",
    "data_aws_odb_gi_versions",
    "data_aws_odb_iam_role_association",
    "data_aws_odb_network",
    "data_aws_odb_network_peering_connection",
    "data_aws_odb_network_peering_connections",
    "data_aws_odb_networks",
    "data_aws_opensearch_domain",
    "data_aws_opensearchserverless_access_policy",
    "data_aws_opensearchserverless_collection",
    "data_aws_opensearchserverless_collection_group",
    "data_aws_opensearchserverless_collection_groups",
    "data_aws_opensearchserverless_lifecycle_policy",
    "data_aws_opensearchserverless_security_config",
    "data_aws_opensearchserverless_security_policy",
    "data_aws_opensearchserverless_vpc_endpoint",
    "data_aws_organizations_account",
    "data_aws_organizations_delegated_administrators",
    "data_aws_organizations_delegated_services",
    "data_aws_organizations_entity_path",
    "data_aws_organizations_organization",
    "data_aws_organizations_organizational_unit",
    "data_aws_organizations_organizational_unit_child_accounts",
    "data_aws_organizations_organizational_unit_descendant_accounts",
    "data_aws_organizations_organizational_unit_descendant_organizational_units",
    "data_aws_organizations_organizational_units",
    "data_aws_organizations_policies",
    "data_aws_organizations_policies_for_target",
    "data_aws_organizations_policy",
    "data_aws_organizations_resource_tags",
    "data_aws_outposts_asset",
    "data_aws_outposts_assets",
    "data_aws_outposts_outpost",
    "data_aws_outposts_outpost_instance_type",
    "data_aws_outposts_outpost_instance_types",
    "data_aws_outposts_outposts",
    "data_aws_outposts_site",
    "data_aws_outposts_sites",
    "data_aws_partition",
    "data_aws_polly_voices",
    "data_aws_prefix_list",
    "data_aws_pricing_product",
    "data_aws_prometheus_default_scraper_configuration",
    "data_aws_prometheus_workspace",
    "data_aws_prometheus_workspaces",
    "data_aws_qldb_ledger",
    "data_aws_quicksight_analysis",
    "data_aws_quicksight_data_set",
    "data_aws_quicksight_group",
    "data_aws_quicksight_theme",
    "data_aws_quicksight_user",
    "data_aws_ram_resource_share",
    "data_aws_rds_certificate",
    "data_aws_rds_cluster",
    "data_aws_rds_cluster_parameter_group",
    "data_aws_rds_clusters",
    "data_aws_rds_engine_version",
    "data_aws_rds_events",
    "data_aws_rds_global_cluster",
    "data_aws_rds_orderable_db_instance",
    "data_aws_rds_reserved_instance_offering",
    "data_aws_rds_snapshots",
    "data_aws_redshift_cluster",
    "data_aws_redshift_cluster_credentials",
    "data_aws_redshift_data_shares",
    "data_aws_redshift_orderable_cluster",
    "data_aws_redshift_producer_data_shares",
    "data_aws_redshift_subnet_group",
    "data_aws_redshiftserverless_credentials",
    "data_aws_redshiftserverless_namespace",
    "data_aws_redshiftserverless_workgroup",
    "data_aws_region",
    "data_aws_regions",
    "data_aws_resiliencehubv2_policy",
    "data_aws_resiliencehubv2_service",
    "data_aws_resiliencehubv2_system",
    "data_aws_resourceexplorer2_search",
    "data_aws_resourcegroupstaggingapi_required_tags",
    "data_aws_resourcegroupstaggingapi_resources",
    "data_aws_route",
    "data_aws_route53_delegation_set",
    "data_aws_route53_profiles_profile",
    "data_aws_route53_profiles_profiles",
    "data_aws_route53_records",
    "data_aws_route53_resolver_endpoint",
    "data_aws_route53_resolver_firewall_config",
    "data_aws_route53_resolver_firewall_domain_list",
    "data_aws_route53_resolver_firewall_rule_group",
    "data_aws_route53_resolver_firewall_rule_group_association",
    "data_aws_route53_resolver_firewall_rules",
    "data_aws_route53_resolver_query_log_config",
    "data_aws_route53_resolver_rule",
    "data_aws_route53_resolver_rules",
    "data_aws_route53_traffic_policy_document",
    "data_aws_route53_zone",
    "data_aws_route53_zones",
    "data_aws_route_table",
    "data_aws_route_tables",
    "data_aws_s3_access_point",
    "data_aws_s3_account_public_access_block",
    "data_aws_s3_bucket",
    "data_aws_s3_bucket_notification",
    "data_aws_s3_bucket_object",
    "data_aws_s3_bucket_object_lock_configuration",
    "data_aws_s3_bucket_objects",
    "data_aws_s3_bucket_policy",
    "data_aws_s3_bucket_replication_configuration",
    "data_aws_s3_buckets",
    "data_aws_s3_control_access_points",
    "data_aws_s3_control_multi_region_access_point",
    "data_aws_s3_control_multi_region_access_points",
    "data_aws_s3_directory_buckets",
    "data_aws_s3_files_access_point",
    "data_aws_s3_files_file_system",
    "data_aws_s3_files_file_systems",
    "data_aws_s3_files_mount_target",
    "data_aws_s3_object",
    "data_aws_s3_objects",
    "data_aws_sagemaker_hub_content",
    "data_aws_sagemaker_prebuilt_ecr_image",
    "data_aws_savingsplans_offerings",
    "data_aws_savingsplans_savings_plan",
    "data_aws_secretsmanager_random_password",
    "data_aws_secretsmanager_secret",
    "data_aws_secretsmanager_secret_rotation",
    "data_aws_secretsmanager_secret_version",
    "data_aws_secretsmanager_secret_versions",
    "data_aws_secretsmanager_secrets",
    "data_aws_security_group",
    "data_aws_security_groups",
    "data_aws_securityhub_enabled_standards",
    "data_aws_securityhub_security_controls",
    "data_aws_securityhub_standards_control_associations",
    "data_aws_serverlessapplicationrepository_application",
    "data_aws_service",
    "data_aws_service_discovery_dns_namespace",
    "data_aws_service_discovery_http_namespace",
    "data_aws_service_discovery_service",
    "data_aws_service_principal",
    "data_aws_servicecatalog_constraint",
    "data_aws_servicecatalog_launch_paths",
    "data_aws_servicecatalog_portfolio",
    "data_aws_servicecatalog_portfolio_constraints",
    "data_aws_servicecatalog_product",
    "data_aws_servicecatalog_provisioning_artifacts",
    "data_aws_servicecatalogappregistry_application",
    "data_aws_servicecatalogappregistry_attribute_group",
    "data_aws_servicecatalogappregistry_attribute_group_associations",
    "data_aws_servicequotas_service",
    "data_aws_servicequotas_service_quota",
    "data_aws_servicequotas_templates",
    "data_aws_ses_active_receipt_rule_set",
    "data_aws_ses_domain_identity",
    "data_aws_ses_email_identity",
    "data_aws_sesv2_configuration_set",
    "data_aws_sesv2_dedicated_ip_pool",
    "data_aws_sesv2_email_identity",
    "data_aws_sesv2_email_identity_mail_from_attributes",
    "data_aws_sfn_activity",
    "data_aws_sfn_alias",
    "data_aws_sfn_state_machine",
    "data_aws_sfn_state_machine_versions",
    "data_aws_shield_protection",
    "data_aws_signer_signing_job",
    "data_aws_signer_signing_profile",
    "data_aws_sns_topic",
    "data_aws_spot_datafeed_subscription",
    "data_aws_sqs_queue",
    "data_aws_sqs_queues",
    "data_aws_ssm_document",
    "data_aws_ssm_instances",
    "data_aws_ssm_maintenance_windows",
    "data_aws_ssm_parameter",
    "data_aws_ssm_parameters_by_path",
    "data_aws_ssm_patch_baseline",
    "data_aws_ssm_patch_baselines",
    "data_aws_ssmcontacts_contact",
    "data_aws_ssmcontacts_contact_channel",
    "data_aws_ssmcontacts_plan",
    "data_aws_ssmcontacts_rotation",
    "data_aws_ssmincidents_replication_set",
    "data_aws_ssmincidents_response_plan",
    "data_aws_ssoadmin_application",
    "data_aws_ssoadmin_application_assignments",
    "data_aws_ssoadmin_application_providers",
    "data_aws_ssoadmin_instances",
    "data_aws_ssoadmin_permission_set",
    "data_aws_ssoadmin_permission_sets",
    "data_aws_ssoadmin_principal_application_assignments",
    "data_aws_storagegateway_local_disk",
    "data_aws_subnet",
    "data_aws_subnets",
    "data_aws_synthetics_runtime_version",
    "data_aws_synthetics_runtime_versions",
    "data_aws_timestreaminfluxdb_db_backups",
    "data_aws_timestreamwrite_database",
    "data_aws_timestreamwrite_table",
    "data_aws_transfer_connector",
    "data_aws_transfer_server",
    "data_aws_uxc_services",
    "data_aws_verifiedpermissions_policy_store",
    "data_aws_vpc",
    "data_aws_vpc_dhcp_options",
    "data_aws_vpc_endpoint",
    "data_aws_vpc_endpoint_associations",
    "data_aws_vpc_endpoint_service",
    "data_aws_vpc_ipam",
    "data_aws_vpc_ipam_pool",
    "data_aws_vpc_ipam_pool_cidrs",
    "data_aws_vpc_ipam_pools",
    "data_aws_vpc_ipam_preview_next_cidr",
    "data_aws_vpc_ipams",
    "data_aws_vpc_peering_connection",
    "data_aws_vpc_peering_connections",
    "data_aws_vpc_security_group_rule",
    "data_aws_vpc_security_group_rules",
    "data_aws_vpclattice_auth_policy",
    "data_aws_vpclattice_listener",
    "data_aws_vpclattice_resource_policy",
    "data_aws_vpclattice_service",
    "data_aws_vpclattice_service_network",
    "data_aws_vpclattice_service_network_service_associations",
    "data_aws_vpcs",
    "data_aws_vpn_connection",
    "data_aws_vpn_gateway",
    "data_aws_waf_ipset",
    "data_aws_waf_rate_based_rule",
    "data_aws_waf_rule",
    "data_aws_waf_subscribed_rule_group",
    "data_aws_waf_web_acl",
    "data_aws_wafregional_ipset",
    "data_aws_wafregional_rate_based_rule",
    "data_aws_wafregional_rule",
    "data_aws_wafregional_subscribed_rule_group",
    "data_aws_wafregional_web_acl",
    "data_aws_wafv2_ip_set",
    "data_aws_wafv2_managed_rule_group",
    "data_aws_wafv2_regex_pattern_set",
    "data_aws_wafv2_rule_group",
    "data_aws_wafv2_web_acl",
    "data_aws_workspaces_bundle",
    "data_aws_workspaces_directory",
    "data_aws_workspaces_image",
    "data_aws_workspaces_workspace",
    "dataexchange_data_set",
    "dataexchange_event_action",
    "dataexchange_revision",
    "dataexchange_revision_assets",
    "datapipeline_pipeline",
    "datapipeline_pipeline_definition",
    "datasync_agent",
    "datasync_location_azure_blob",
    "datasync_location_efs",
    "datasync_location_fsx_lustre_file_system",
    "datasync_location_fsx_ontap_file_system",
    "datasync_location_fsx_openzfs_file_system",
    "datasync_location_fsx_windows_file_system",
    "datasync_location_hdfs",
    "datasync_location_nfs",
    "datasync_location_object_storage",
    "datasync_location_s3",
    "datasync_location_smb",
    "datasync_task",
    "datazone_asset_type",
    "datazone_domain",
    "datazone_environment",
    "datazone_environment_blueprint_configuration",
    "datazone_environment_profile",
    "datazone_form_type",
    "datazone_glossary",
    "datazone_glossary_term",
    "datazone_policy_grant",
    "datazone_project",
    "datazone_user_profile",
    "dax_cluster",
    "dax_parameter_group",
    "dax_subnet_group",
    "db_cluster_snapshot",
    "db_event_subscription",
    "db_instance",
    "db_instance_automated_backups_replication",
    "db_instance_role_association",
    "db_option_group",
    "db_parameter_group",
    "db_proxy",
    "db_proxy_default_target_group",
    "db_proxy_endpoint",
    "db_proxy_target",
    "db_snapshot",
    "db_snapshot_copy",
    "db_subnet_group",
    "default_network_acl",
    "default_route_table",
    "default_security_group",
    "default_subnet",
    "default_vpc",
    "default_vpc_dhcp_options",
    "detective_graph",
    "detective_invitation_accepter",
    "detective_member",
    "detective_organization_admin_account",
    "detective_organization_configuration",
    "devicefarm_device_pool",
    "devicefarm_instance_profile",
    "devicefarm_network_profile",
    "devicefarm_project",
    "devicefarm_test_grid_project",
    "devicefarm_upload",
    "devopsagent_agent_space",
    "devopsagent_asset",
    "devopsagent_asset_file",
    "devopsguru_event_sources_config",
    "devopsguru_notification_channel",
    "devopsguru_resource_collection",
    "devopsguru_service_integration",
    "directory_service_conditional_forwarder",
    "directory_service_directory",
    "directory_service_directory_setting",
    "directory_service_ip_route",
    "directory_service_ip_routes_exclusive",
    "directory_service_log_subscription",
    "directory_service_radius_settings",
    "directory_service_region",
    "directory_service_shared_directory",
    "directory_service_shared_directory_accepter",
    "directory_service_trust",
    "directoryservicedata_group",
    "directoryservicedata_user",
    "dlm_lifecycle_policy",
    "dms_certificate",
    "dms_data_provider",
    "dms_endpoint",
    "dms_event_subscription",
    "dms_instance_profile",
    "dms_migration_project",
    "dms_replication_config",
    "dms_replication_instance",
    "dms_replication_subnet_group",
    "dms_replication_task",
    "dms_s3_endpoint",
    "docdb_cluster",
    "docdb_cluster_instance",
    "docdb_cluster_parameter_group",
    "docdb_cluster_snapshot",
    "docdb_event_subscription",
    "docdb_global_cluster",
    "docdb_subnet_group",
    "docdbelastic_cluster",
    "drs_replication_configuration_template",
    "dsql_cluster",
    "dsql_cluster_peering",
    "dsql_cluster_policy",
    "dsql_stream",
    "dx_bgp_peer",
    "dx_connection",
    "dx_connection_association",
    "dx_connection_confirmation",
    "dx_gateway",
    "dx_gateway_association",
    "dx_gateway_association_proposal",
    "dx_hosted_connection",
    "dx_hosted_private_virtual_interface",
    "dx_hosted_private_virtual_interface_accepter",
    "dx_hosted_public_virtual_interface",
    "dx_hosted_public_virtual_interface_accepter",
    "dx_hosted_transit_virtual_interface",
    "dx_hosted_transit_virtual_interface_accepter",
    "dx_lag",
    "dx_macsec_key_association",
    "dx_private_virtual_interface",
    "dx_public_virtual_interface",
    "dx_transit_virtual_interface",
    "dynamodb_contributor_insights",
    "dynamodb_global_secondary_index",
    "dynamodb_global_table",
    "dynamodb_kinesis_streaming_destination",
    "dynamodb_resource_policy",
    "dynamodb_table",
    "dynamodb_table_export",
    "dynamodb_table_item",
    "dynamodb_table_replica",
    "dynamodb_tag",
    "ebs_default_kms_key",
    "ebs_encryption_by_default",
    "ebs_fast_snapshot_restore",
    "ebs_snapshot",
    "ebs_snapshot_block_public_access",
    "ebs_snapshot_copy",
    "ebs_snapshot_import",
    "ebs_volume",
    "ebs_volume_copy",
    "ec2_allowed_images_settings",
    "ec2_availability_zone_group",
    "ec2_capacity_block_reservation",
    "ec2_capacity_manager",
    "ec2_capacity_reservation",
    "ec2_carrier_gateway",
    "ec2_client_vpn_authorization_rule",
    "ec2_client_vpn_endpoint",
    "ec2_client_vpn_network_association",
    "ec2_client_vpn_route",
    "ec2_default_credit_specification",
    "ec2_fleet",
    "ec2_host",
    "ec2_image_block_public_access",
    "ec2_instance_connect_endpoint",
    "ec2_instance_metadata_defaults",
    "ec2_instance_state",
    "ec2_local_gateway_route",
    "ec2_local_gateway_route_table",
    "ec2_local_gateway_route_table_virtual_interface_group_association",
    "ec2_local_gateway_route_table_vpc_association",
    "ec2_managed_prefix_list",
    "ec2_managed_prefix_list_entry",
    "ec2_network_insights_access_scope",
    "ec2_network_insights_analysis",
    "ec2_network_insights_path",
    "ec2_secondary_network",
    "ec2_secondary_subnet",
    "ec2_serial_console_access",
    "ec2_subnet_cidr_reservation",
    "ec2_tag",
    "ec2_traffic_mirror_filter",
    "ec2_traffic_mirror_filter_rule",
    "ec2_traffic_mirror_session",
    "ec2_traffic_mirror_target",
    "ec2_transit_gateway",
    "ec2_transit_gateway_connect",
    "ec2_transit_gateway_connect_peer",
    "ec2_transit_gateway_default_route_table_association",
    "ec2_transit_gateway_default_route_table_propagation",
    "ec2_transit_gateway_metering_policy",
    "ec2_transit_gateway_metering_policy_entry",
    "ec2_transit_gateway_multicast_domain",
    "ec2_transit_gateway_multicast_domain_association",
    "ec2_transit_gateway_multicast_group_member",
    "ec2_transit_gateway_multicast_group_source",
    "ec2_transit_gateway_peering_attachment",
    "ec2_transit_gateway_peering_attachment_accepter",
    "ec2_transit_gateway_policy_table",
    "ec2_transit_gateway_policy_table_association",
    "ec2_transit_gateway_policy_table_entry",
    "ec2_transit_gateway_prefix_list_reference",
    "ec2_transit_gateway_route",
    "ec2_transit_gateway_route_table",
    "ec2_transit_gateway_route_table_association",
    "ec2_transit_gateway_route_table_propagation",
    "ec2_transit_gateway_vpc_attachment",
    "ec2_transit_gateway_vpc_attachment_accepter",
    "ecr_account_setting",
    "ecr_lifecycle_policy",
    "ecr_pull_through_cache_rule",
    "ecr_pull_time_update_exclusion",
    "ecr_registry_policy",
    "ecr_registry_scanning_configuration",
    "ecr_replication_configuration",
    "ecr_repository",
    "ecr_repository_creation_template",
    "ecr_repository_policy",
    "ecrpublic_repository",
    "ecrpublic_repository_policy",
    "ecs_account_setting_default",
    "ecs_capacity_provider",
    "ecs_cluster",
    "ecs_cluster_capacity_providers",
    "ecs_daemon",
    "ecs_daemon_task_definition",
    "ecs_express_gateway_service",
    "ecs_service",
    "ecs_tag",
    "ecs_task_definition",
    "ecs_task_set",
    "efs_access_point",
    "efs_backup_policy",
    "efs_file_system",
    "efs_file_system_policy",
    "efs_mount_target",
    "efs_replication_configuration",
    "egress_only_internet_gateway",
    "eip",
    "eip_association",
    "eip_domain_name",
    "eks_access_entry",
    "eks_access_policy_association",
    "eks_addon",
    "eks_capability",
    "eks_cluster",
    "eks_fargate_profile",
    "eks_identity_provider_config",
    "eks_node_group",
    "eks_pod_identity_association",
    "elastic_beanstalk_application",
    "elastic_beanstalk_application_version",
    "elastic_beanstalk_configuration_template",
    "elastic_beanstalk_environment",
    "elasticache_cluster",
    "elasticache_global_replication_group",
    "elasticache_parameter_group",
    "elasticache_replication_group",
    "elasticache_reserved_cache_node",
    "elasticache_serverless_cache",
    "elasticache_subnet_group",
    "elasticache_user",
    "elasticache_user_group",
    "elasticache_user_group_association",
    "elasticsearch_domain",
    "elasticsearch_domain_policy",
    "elasticsearch_domain_saml_options",
    "elasticsearch_vpc_endpoint",
    "elastictranscoder_pipeline",
    "elastictranscoder_preset",
    "elb",
    "elb_attachment",
    "emr_block_public_access_configuration",
    "emr_cluster",
    "emr_instance_fleet",
    "emr_instance_group",
    "emr_managed_scaling_policy",
    "emr_security_configuration",
    "emr_studio",
    "emr_studio_session_mapping",
    "emrcontainers_job_template",
    "emrcontainers_virtual_cluster",
    "emrserverless_application",
    "ephemeral_aws_bedrockruntime_apply_guardrail",
    "ephemeral_aws_cognito_identity_openid_token_for_developer_identity",
    "ephemeral_aws_ecr_authorization_token",
    "ephemeral_aws_ecrpublic_authorization_token",
    "ephemeral_aws_eks_cluster_auth",
    "ephemeral_aws_kms_secrets",
    "ephemeral_aws_lambda_invocation",
    "ephemeral_aws_secretsmanager_random_password",
    "ephemeral_aws_secretsmanager_secret_version",
    "ephemeral_aws_ssm_parameter",
    "ephemeral_aws_sts_web_identity_token",
    "eventbridgev2_event_bus",
    "evidently_feature",
    "evidently_launch",
    "evidently_project",
    "evidently_segment",
    "finspace_kx_cluster",
    "finspace_kx_database",
    "finspace_kx_dataview",
    "finspace_kx_environment",
    "finspace_kx_scaling_group",
    "finspace_kx_user",
    "finspace_kx_volume",
    "fis_experiment_template",
    "fis_safety_lever_state",
    "fis_target_account_configuration",
    "flow_log",
    "fms_admin_account",
    "fms_policy",
    "fms_resource_set",
    "fsx_backup",
    "fsx_data_repository_association",
    "fsx_file_cache",
    "fsx_lustre_file_system",
    "fsx_ontap_file_system",
    "fsx_ontap_storage_virtual_machine",
    "fsx_ontap_volume",
    "fsx_openzfs_file_system",
    "fsx_openzfs_snapshot",
    "fsx_openzfs_volume",
    "fsx_s3_access_point_attachment",
    "fsx_windows_file_system",
    "gamelift_alias",
    "gamelift_build",
    "gamelift_fleet",
    "gamelift_game_server_group",
    "gamelift_game_session_queue",
    "gamelift_script",
    "glacier_vault",
    "glacier_vault_lock",
    "globalaccelerator_accelerator",
    "globalaccelerator_cross_account_attachment",
    "globalaccelerator_custom_routing_accelerator",
    "globalaccelerator_custom_routing_endpoint_group",
    "globalaccelerator_custom_routing_listener",
    "globalaccelerator_endpoint_group",
    "globalaccelerator_listener",
    "glue_catalog",
    "glue_catalog_database",
    "glue_catalog_table",
    "glue_catalog_table_optimizer",
    "glue_classifier",
    "glue_connection",
    "glue_crawler",
    "glue_data_catalog_encryption_settings",
    "glue_data_quality_ruleset",
    "glue_dev_endpoint",
    "glue_job",
    "glue_ml_transform",
    "glue_partition",
    "glue_partition_index",
    "glue_registry",
    "glue_resource_policy",
    "glue_schema",
    "glue_security_configuration",
    "glue_trigger",
    "glue_user_defined_function",
    "glue_workflow",
    "grafana_license_association",
    "grafana_role_association",
    "grafana_workspace",
    "grafana_workspace_api_key",
    "grafana_workspace_saml_configuration",
    "grafana_workspace_service_account",
    "grafana_workspace_service_account_token",
    "guardduty_detector",
    "guardduty_detector_feature",
    "guardduty_filter",
    "guardduty_invite_accepter",
    "guardduty_ipset",
    "guardduty_malware_protection_plan",
    "guardduty_member",
    "guardduty_member_detector_feature",
    "guardduty_organization_admin_account",
    "guardduty_organization_configuration",
    "guardduty_organization_configuration_feature",
    "guardduty_publishing_destination",
    "guardduty_threatintelset",
    "iam_access_key",
    "iam_account_alias",
    "iam_account_password_policy",
    "iam_group",
    "iam_group_membership",
    "iam_group_policies_exclusive",
    "iam_group_policy",
    "iam_group_policy_attachment",
    "iam_group_policy_attachments_exclusive",
    "iam_instance_profile",
    "iam_openid_connect_provider",
    "iam_organizations_features",
    "iam_outbound_web_identity_federation",
    "iam_policy",
    "iam_policy_attachment",
    "iam_role",
    "iam_role_policies_exclusive",
    "iam_role_policy",
    "iam_role_policy_attachment",
    "iam_role_policy_attachments_exclusive",
    "iam_saml_provider",
    "iam_security_token_service_preferences",
    "iam_server_certificate",
    "iam_service_linked_role",
    "iam_service_specific_credential",
    "iam_signing_certificate",
    "iam_user",
    "iam_user_group_membership",
    "iam_user_login_profile",
    "iam_user_policies_exclusive",
    "iam_user_policy",
    "iam_user_policy_attachment",
    "iam_user_policy_attachments_exclusive",
    "iam_user_ssh_key",
    "iam_virtual_mfa_device",
    "identitystore_group",
    "identitystore_group_membership",
    "identitystore_user",
    "imagebuilder_component",
    "imagebuilder_container_recipe",
    "imagebuilder_distribution_configuration",
    "imagebuilder_image",
    "imagebuilder_image_pipeline",
    "imagebuilder_image_recipe",
    "imagebuilder_infrastructure_configuration",
    "imagebuilder_lifecycle_policy",
    "imagebuilder_workflow",
    "inspector2_delegated_admin_account",
    "inspector2_enabler",
    "inspector2_filter",
    "inspector2_member_association",
    "inspector2_organization_configuration",
    "inspector_assessment_target",
    "inspector_assessment_template",
    "inspector_resource_group",
    "instance",
    "internet_gateway",
    "internet_gateway_attachment",
    "internetmonitor_monitor",
    "invoicing_invoice_unit",
    "iot_authorizer",
    "iot_billing_group",
    "iot_ca_certificate",
    "iot_certificate",
    "iot_domain_configuration",
    "iot_event_configurations",
    "iot_indexing_configuration",
    "iot_logging_options",
    "iot_policy",
    "iot_policy_attachment",
    "iot_provisioning_template",
    "iot_role_alias",
    "iot_thing",
    "iot_thing_group",
    "iot_thing_group_membership",
    "iot_thing_principal_attachment",
    "iot_thing_type",
    "iot_topic_rule",
    "iot_topic_rule_destination",
    "ivs_channel",
    "ivs_playback_key_pair",
    "ivs_recording_configuration",
    "ivschat_logging_configuration",
    "ivschat_room",
    "kendra_data_source",
    "kendra_experience",
    "kendra_faq",
    "kendra_index",
    "kendra_query_suggestions_block_list",
    "kendra_thesaurus",
    "key_pair",
    "keyspaces_keyspace",
    "keyspaces_table",
    "kinesis_account_settings",
    "kinesis_analytics_application",
    "kinesis_firehose_delivery_stream",
    "kinesis_resource_policy",
    "kinesis_stream",
    "kinesis_stream_consumer",
    "kinesis_video_stream",
    "kinesisanalyticsv2_application",
    "kinesisanalyticsv2_application_snapshot",
    "kms_alias",
    "kms_ciphertext",
    "kms_custom_key_store",
    "kms_external_key",
    "kms_grant",
    "kms_key",
    "kms_key_policy",
    "kms_replica_external_key",
    "kms_replica_key",
    "lakeformation_data_cells_filter",
    "lakeformation_data_lake_settings",
    "lakeformation_identity_center_configuration",
    "lakeformation_lf_tag",
    "lakeformation_lf_tag_expression",
    "lakeformation_opt_in",
    "lakeformation_permissions",
    "lakeformation_resource",
    "lakeformation_resource_lf_tag",
    "lakeformation_resource_lf_tags",
    "lambda_alias",
    "lambda_capacity_provider",
    "lambda_code_signing_config",
    "lambda_event_source_mapping",
    "lambda_function",
    "lambda_function_event_invoke_config",
    "lambda_function_recursion_config",
    "lambda_function_scaling_config",
    "lambda_function_url",
    "lambda_invocation",
    "lambda_layer_version",
    "lambda_layer_version_permission",
    "lambda_permission",
    "lambda_provisioned_concurrency_config",
    "lambda_resource_policy",
    "lambda_runtime_management_config",
    "lambdacore_network_connector",
    "lambdamicrovms_image",
    "lambdamicrovms_microvm",
    "lambdaweb_function",
    "lambdaweb_function_endpoint",
    "lambdaweb_function_revision",
    "lambdaweb_resource_policy",
    "launch_configuration",
    "launch_template",
    "lb",
    "lb_cookie_stickiness_policy",
    "lb_listener",
    "lb_listener_certificate",
    "lb_listener_rule",
    "lb_ssl_negotiation_policy",
    "lb_target_group",
    "lb_target_group_attachment",
    "lb_trust_store",
    "lb_trust_store_revocation",
    "lex_bot",
    "lex_bot_alias",
    "lex_intent",
    "lex_slot_type",
    "lexv2_models_bot",
    "lexv2_models_bot_locale",
    "lexv2_models_bot_version",
    "lexv2_models_intent",
    "lexv2_models_slot",
    "lexv2_models_slot_type",
    "licensemanager_association",
    "licensemanager_grant",
    "licensemanager_grant_accepter",
    "licensemanager_license_configuration",
    "lightsail_bucket",
    "lightsail_bucket_access_key",
    "lightsail_bucket_resource_access",
    "lightsail_certificate",
    "lightsail_container_service",
    "lightsail_container_service_deployment_version",
    "lightsail_database",
    "lightsail_disk",
    "lightsail_disk_attachment",
    "lightsail_distribution",
    "lightsail_domain",
    "lightsail_domain_entry",
    "lightsail_instance",
    "lightsail_instance_public_ports",
    "lightsail_key_pair",
    "lightsail_lb",
    "lightsail_lb_attachment",
    "lightsail_lb_certificate",
    "lightsail_lb_certificate_attachment",
    "lightsail_lb_https_redirection_policy",
    "lightsail_lb_stickiness_policy",
    "lightsail_static_ip",
    "lightsail_static_ip_attachment",
    "load_balancer_backend_server_policy",
    "load_balancer_listener_policy",
    "load_balancer_policy",
    "location_geofence_collection",
    "location_map",
    "location_place_index",
    "location_route_calculator",
    "location_tracker",
    "location_tracker_association",
    "m2_application",
    "m2_deployment",
    "m2_environment",
    "macie2_account",
    "macie2_classification_export_configuration",
    "macie2_classification_job",
    "macie2_custom_data_identifier",
    "macie2_findings_filter",
    "macie2_invitation_accepter",
    "macie2_member",
    "macie2_organization_admin_account",
    "macie2_organization_configuration",
    "mailmanager_archive",
    "mailmanager_ingress_point",
    "mailmanager_relay",
    "mailmanager_rule_set",
    "mailmanager_traffic_policy",
    "main_route_table_association",
    "media_convert_queue",
    "media_package_channel",
    "media_packagev2_channel_group",
    "media_store_container",
    "media_store_container_policy",
    "medialive_channel",
    "medialive_input",
    "medialive_input_security_group",
    "medialive_multiplex",
    "medialive_multiplex_program",
    "memorydb_acl",
    "memorydb_cluster",
    "memorydb_multi_region_cluster",
    "memorydb_parameter_group",
    "memorydb_snapshot",
    "memorydb_subnet_group",
    "memorydb_user",
    "mq_broker",
    "mq_configuration",
    "msk_channel",
    "msk_cluster",
    "msk_cluster_policy",
    "msk_configuration",
    "msk_replicator",
    "msk_scram_secret_association",
    "msk_serverless_cluster",
    "msk_single_scram_secret_association",
    "msk_topic",
    "msk_vpc_connection",
    "mskconnect_connector",
    "mskconnect_custom_plugin",
    "mskconnect_worker_configuration",
    "mwaa_environment",
    "nat_gateway",
    "nat_gateway_eip_association",
    "neptune_cluster",
    "neptune_cluster_endpoint",
    "neptune_cluster_instance",
    "neptune_cluster_parameter_group",
    "neptune_cluster_snapshot",
    "neptune_event_subscription",
    "neptune_global_cluster",
    "neptune_parameter_group",
    "neptune_subnet_group",
    "neptunegraph_graph",
    "neptunegraph_private_graph_endpoint",
    "network_acl",
    "network_acl_association",
    "network_acl_rule",
    "network_interface",
    "network_interface_attachment",
    "network_interface_permission",
    "network_interface_sg_attachment",
    "networkfirewall_container_association",
    "networkfirewall_firewall",
    "networkfirewall_firewall_policy",
    "networkfirewall_firewall_transit_gateway_attachment_accepter",
    "networkfirewall_logging_configuration",
    "networkfirewall_resource_policy",
    "networkfirewall_rule_group",
    "networkfirewall_tls_inspection_configuration",
    "networkfirewall_vpc_endpoint_association",
    "networkflowmonitor_monitor",
    "networkflowmonitor_scope",
    "networkmanager_attachment_accepter",
    "networkmanager_attachment_routing_policy_label",
    "networkmanager_connect_attachment",
    "networkmanager_connect_peer",
    "networkmanager_connection",
    "networkmanager_core_network",
    "networkmanager_core_network_policy_attachment",
    "networkmanager_customer_gateway_association",
    "networkmanager_device",
    "networkmanager_dx_gateway_attachment",
    "networkmanager_global_network",
    "networkmanager_link",
    "networkmanager_link_association",
    "networkmanager_prefix_list_association",
    "networkmanager_site",
    "networkmanager_site_to_site_vpn_attachment",
    "networkmanager_transit_gateway_connect_peer_association",
    "networkmanager_transit_gateway_peering",
    "networkmanager_transit_gateway_registration",
    "networkmanager_transit_gateway_route_table_attachment",
    "networkmanager_vpc_attachment",
    "networkmonitor_monitor",
    "networkmonitor_probe",
    "networksecuritymanager_admin_account",
    "networksecuritymanager_deployment",
    "networksecuritymanager_policy",
    "networksecuritymanager_rule",
    "networksecuritymanager_scope",
    "networksecuritymanager_template",
    "notifications_channel_association",
    "notifications_event_rule",
    "notifications_managed_notification_account_contact_association",
    "notifications_managed_notification_additional_channel_association",
    "notifications_notification_configuration",
    "notifications_notification_hub",
    "notifications_organizational_unit_association",
    "notifications_organizations_access",
    "notificationscontacts_email_contact",
    "oam_link",
    "oam_sink",
    "oam_sink_policy",
    "observabilityadmin_centralization_rule_for_organization",
    "observabilityadmin_dataset_integration",
    "observabilityadmin_s3_table_integration",
    "observabilityadmin_telemetry_enrichment",
    "observabilityadmin_telemetry_evaluation",
    "observabilityadmin_telemetry_evaluation_for_organization",
    "observabilityadmin_telemetry_pipeline",
    "observabilityadmin_telemetry_rule",
    "observabilityadmin_telemetry_rule_for_organization",
    "odb_autonomous_database",
    "odb_autonomous_database_secrets_manager_integration",
    "odb_cloud_autonomous_vm_cluster",
    "odb_cloud_exadata_infrastructure",
    "odb_cloud_vm_cluster",
    "odb_iam_role_association",
    "odb_network",
    "odb_network_peering_connection",
    "opensearch_application",
    "opensearch_authorize_vpc_endpoint_access",
    "opensearch_domain",
    "opensearch_domain_policy",
    "opensearch_domain_saml_options",
    "opensearch_inbound_connection_accepter",
    "opensearch_outbound_connection",
    "opensearch_package",
    "opensearch_package_association",
    "opensearch_vpc_endpoint",
    "opensearchserverless_access_policy",
    "opensearchserverless_collection",
    "opensearchserverless_collection_group",
    "opensearchserverless_lifecycle_policy",
    "opensearchserverless_security_config",
    "opensearchserverless_security_policy",
    "opensearchserverless_vpc_endpoint",
    "organizations_account",
    "organizations_aws_service_access",
    "organizations_delegated_administrator",
    "organizations_organization",
    "organizations_organizational_unit",
    "organizations_policy",
    "organizations_policy_attachment",
    "organizations_resource_policy",
    "organizations_tag",
    "osis_pipeline",
    "osis_pipeline_endpoint",
    "osis_resource_policy",
    "outposts_capacity_task",
    "paymentcryptography_key",
    "paymentcryptography_key_alias",
    "pinpoint_adm_channel",
    "pinpoint_apns_channel",
    "pinpoint_apns_sandbox_channel",
    "pinpoint_apns_voip_channel",
    "pinpoint_apns_voip_sandbox_channel",
    "pinpoint_app",
    "pinpoint_baidu_channel",
    "pinpoint_email_channel",
    "pinpoint_email_template",
    "pinpoint_event_stream",
    "pinpoint_gcm_channel",
    "pinpoint_sms_channel",
    "pinpointsmsvoicev2_account_default_protect_configuration",
    "pinpointsmsvoicev2_configuration_set",
    "pinpointsmsvoicev2_event_destination",
    "pinpointsmsvoicev2_keyword",
    "pinpointsmsvoicev2_opt_out_list",
    "pinpointsmsvoicev2_phone_number",
    "pinpointsmsvoicev2_pool",
    "pinpointsmsvoicev2_protect_configuration",
    "pinpointsmsvoicev2_protect_configuration_association",
    "pinpointsmsvoicev2_resource_policy",
    "pinpointsmsvoicev2_sender_id",
    "pipes_pipe",
    "placement_group",
    "pricingplanmanager_subscription",
    "prometheus_alert_manager_definition",
    "prometheus_anomaly_detector",
    "prometheus_query_logging_configuration",
    "prometheus_resource_policy",
    "prometheus_rule_group_namespace",
    "prometheus_scraper",
    "prometheus_scraper_logging_configuration",
    "prometheus_workspace",
    "prometheus_workspace_configuration",
    "provider",
    "provider_functions",
    "proxy_protocol_policy",
    "qbusiness_application",
    "qldb_ledger",
    "qldb_stream",
    "quicksight_account_custom_permission",
    "quicksight_account_settings",
    "quicksight_account_subscription",
    "quicksight_analysis",
    "quicksight_custom_permissions",
    "quicksight_dashboard",
    "quicksight_data_set",
    "quicksight_data_source",
    "quicksight_folder",
    "quicksight_folder_membership",
    "quicksight_group",
    "quicksight_group_membership",
    "quicksight_iam_policy_assignment",
    "quicksight_ingestion",
    "quicksight_ip_restriction",
    "quicksight_key_registration",
    "quicksight_namespace",
    "quicksight_refresh_schedule",
    "quicksight_role_custom_permission",
    "quicksight_role_membership",
    "quicksight_template",
    "quicksight_template_alias",
    "quicksight_theme",
    "quicksight_user",
    "quicksight_user_custom_permission",
    "quicksight_vpc_connection",
    "ram_permission",
    "ram_principal_association",
    "ram_resource_association",
    "ram_resource_share",
    "ram_resource_share_accepter",
    "ram_resource_share_associations_exclusive",
    "ram_sharing_with_organization",
    "rbin_rule",
    "rds_certificate",
    "rds_cluster",
    "rds_cluster_activity_stream",
    "rds_cluster_endpoint",
    "rds_cluster_instance",
    "rds_cluster_parameter_group",
    "rds_cluster_role_association",
    "rds_cluster_snapshot_copy",
    "rds_custom_db_engine_version",
    "rds_export_task",
    "rds_global_cluster",
    "rds_instance_state",
    "rds_integration",
    "rds_reserved_instance",
    "rds_shard_group",
    "rds_tenant_database",
    "redshift_authentication_profile",
    "redshift_cluster",
    "redshift_cluster_iam_roles",
    "redshift_cluster_snapshot",
    "redshift_data_share_authorization",
    "redshift_data_share_consumer_association",
    "redshift_endpoint_access",
    "redshift_endpoint_authorization",
    "redshift_event_subscription",
    "redshift_hsm_client_certificate",
    "redshift_hsm_configuration",
    "redshift_idc_application",
    "redshift_integration",
    "redshift_logging",
    "redshift_namespace_registration",
    "redshift_parameter_group",
    "redshift_partner",
    "redshift_resource_policy",
    "redshift_scheduled_action",
    "redshift_snapshot_copy",
    "redshift_snapshot_copy_grant",
    "redshift_snapshot_schedule",
    "redshift_snapshot_schedule_association",
    "redshift_subnet_group",
    "redshift_usage_limit",
    "redshiftdata_statement",
    "redshiftserverless_custom_domain_association",
    "redshiftserverless_endpoint_access",
    "redshiftserverless_namespace",
    "redshiftserverless_resource_policy",
    "redshiftserverless_snapshot",
    "redshiftserverless_usage_limit",
    "redshiftserverless_workgroup",
    "rekognition_collection",
    "rekognition_project",
    "rekognition_stream_processor",
    "resiliencehub_resiliency_policy",
    "resiliencehubv2_assertion",
    "resiliencehubv2_input_source",
    "resiliencehubv2_policy",
    "resiliencehubv2_service",
    "resiliencehubv2_service_function",
    "resiliencehubv2_system",
    "resiliencehubv2_user_journey",
    "resourceexplorer2_index",
    "resourceexplorer2_view",
    "resourcegroups_group",
    "resourcegroups_resource",
    "rolesanywhere_profile",
    "rolesanywhere_trust_anchor",
    "route",
    "route53_cidr_collection",
    "route53_cidr_location",
    "route53_delegation_set",
    "route53_domains_delegation_signer_record",
    "route53_domains_domain",
    "route53_domains_registered_domain",
    "route53_health_check",
    "route53_hosted_zone_dnssec",
    "route53_key_signing_key",
    "route53_profiles_association",
    "route53_profiles_profile",
    "route53_profiles_resource_association",
    "route53_query_log",
    "route53_record",
    "route53_records_exclusive",
    "route53_recoverycontrolconfig_cluster",
    "route53_recoverycontrolconfig_control_panel",
    "route53_recoverycontrolconfig_routing_control",
    "route53_recoverycontrolconfig_safety_rule",
    "route53_recoveryreadiness_cell",
    "route53_recoveryreadiness_readiness_check",
    "route53_recoveryreadiness_recovery_group",
    "route53_recoveryreadiness_resource_set",
    "route53_resolver_config",
    "route53_resolver_dnssec_config",
    "route53_resolver_endpoint",
    "route53_resolver_firewall_config",
    "route53_resolver_firewall_domain_list",
    "route53_resolver_firewall_rule",
    "route53_resolver_firewall_rule_group",
    "route53_resolver_firewall_rule_group_association",
    "route53_resolver_query_log_config",
    "route53_resolver_query_log_config_association",
    "route53_resolver_rule",
    "route53_resolver_rule_association",
    "route53_traffic_policy",
    "route53_traffic_policy_instance",
    "route53_vpc_association_authorization",
    "route53_zone",
    "route53_zone_association",
    "route_table",
    "route_table_association",
    "rum_app_monitor",
    "rum_metrics_destination",
    "s3_access_point",
    "s3_account_public_access_block",
    "s3_bucket",
    "s3_bucket_abac",
    "s3_bucket_accelerate_configuration",
    "s3_bucket_acl",
    "s3_bucket_analytics_configuration",
    "s3_bucket_cors_configuration",
    "s3_bucket_intelligent_tiering_configuration",
    "s3_bucket_inventory",
    "s3_bucket_lifecycle_configuration",
    "s3_bucket_logging",
    "s3_bucket_metadata_configuration",
    "s3_bucket_metric",
    "s3_bucket_notification",
    "s3_bucket_object",
    "s3_bucket_object_lock_configuration",
    "s3_bucket_ownership_controls",
    "s3_bucket_policy",
    "s3_bucket_public_access_block",
    "s3_bucket_replication_configuration",
    "s3_bucket_request_payment_configuration",
    "s3_bucket_server_side_encryption_configuration",
    "s3_bucket_versioning",
    "s3_bucket_website_configuration",
    "s3_control_access_grant",
    "s3_control_access_grants_instance",
    "s3_control_access_grants_instance_resource_policy",
    "s3_control_access_grants_location",
    "s3_control_access_point_policy",
    "s3_control_bucket",
    "s3_control_bucket_lifecycle_configuration",
    "s3_control_bucket_policy",
    "s3_control_directory_bucket_access_point_scope",
    "s3_control_multi_region_access_point",
    "s3_control_multi_region_access_point_policy",
    "s3_control_multi_region_access_point_routes",
    "s3_control_object_lambda_access_point",
    "s3_control_object_lambda_access_point_policy",
    "s3_control_storage_lens_configuration",
    "s3_directory_bucket",
    "s3_files_access_point",
    "s3_files_file_system",
    "s3_files_file_system_policy",
    "s3_files_mount_target",
    "s3_files_synchronization_configuration",
    "s3_object",
    "s3_object_copy",
    "s3_outposts_endpoint",
    "s3_tables_namespace",
    "s3_tables_table",
    "s3_tables_table_bucket",
    "s3_tables_table_bucket_policy",
    "s3_tables_table_bucket_replication",
    "s3_tables_table_policy",
    "s3_tables_table_replication",
    "s3_vectors_index",
    "s3_vectors_vector_bucket",
    "s3_vectors_vector_bucket_policy",
    "sagemaker_algorithm",
    "sagemaker_app",
    "sagemaker_app_image_config",
    "sagemaker_code_repository",
    "sagemaker_data_quality_job_definition",
    "sagemaker_device",
    "sagemaker_device_fleet",
    "sagemaker_domain",
    "sagemaker_endpoint",
    "sagemaker_endpoint_configuration",
    "sagemaker_feature_group",
    "sagemaker_flow_definition",
    "sagemaker_hub",
    "sagemaker_hub_content_reference",
    "sagemaker_human_task_ui",
    "sagemaker_hyper_parameter_tuning_job",
    "sagemaker_image",
    "sagemaker_image_version",
    "sagemaker_inference_component",
    "sagemaker_labeling_job",
    "sagemaker_mlflow_app",
    "sagemaker_mlflow_tracking_server",
    "sagemaker_model",
    "sagemaker_model_card",
    "sagemaker_model_card_export_job",
    "sagemaker_model_package_group",
    "sagemaker_model_package_group_policy",
    "sagemaker_monitoring_schedule",
    "sagemaker_notebook_instance",
    "sagemaker_notebook_instance_lifecycle_configuration",
    "sagemaker_pipeline",
    "sagemaker_project",
    "sagemaker_servicecatalog_portfolio_status",
    "sagemaker_space",
    "sagemaker_studio_lifecycle_config",
    "sagemaker_training_job",
    "sagemaker_user_profile",
    "sagemaker_workforce",
    "sagemaker_workteam",
    "savingsplans_savings_plan",
    "scheduler_schedule",
    "scheduler_schedule_group",
    "schemas_discoverer",
    "schemas_registry",
    "schemas_registry_policy",
    "schemas_schema",
    "secretsmanager_secret",
    "secretsmanager_secret_policy",
    "secretsmanager_secret_rotation",
    "secretsmanager_secret_version",
    "secretsmanager_tag",
    "security_group",
    "security_group_rule",
    "securityhub_account",
    "securityhub_account_v2",
    "securityhub_action_target",
    "securityhub_aggregator_v2",
    "securityhub_automation_rule",
    "securityhub_automation_rule_v2",
    "securityhub_configuration_policy",
    "securityhub_configuration_policy_association",
    "securityhub_connector_v2",
    "securityhub_feature_v2",
    "securityhub_finding_aggregator",
    "securityhub_insight",
    "securityhub_invite_accepter",
    "securityhub_member",
    "securityhub_organization_admin_account",
    "securityhub_organization_configuration",
    "securityhub_product_subscription",
    "securityhub_standards_control",
    "securityhub_standards_control_association",
    "securityhub_standards_subscription",
    "securitylake_aws_log_source",
    "securitylake_custom_log_source",
    "securitylake_data_lake",
    "securitylake_subscriber",
    "securitylake_subscriber_notification",
    "serverlessapplicationrepository_cloudformation_stack",
    "service_discovery_http_namespace",
    "service_discovery_instance",
    "service_discovery_private_dns_namespace",
    "service_discovery_public_dns_namespace",
    "service_discovery_service",
    "servicecatalog_budget_resource_association",
    "servicecatalog_constraint",
    "servicecatalog_organizations_access",
    "servicecatalog_portfolio",
    "servicecatalog_portfolio_share",
    "servicecatalog_principal_portfolio_association",
    "servicecatalog_product",
    "servicecatalog_product_portfolio_association",
    "servicecatalog_provisioned_product",
    "servicecatalog_provisioning_artifact",
    "servicecatalog_service_action",
    "servicecatalog_tag_option",
    "servicecatalog_tag_option_resource_association",
    "servicecatalogappregistry_application",
    "servicecatalogappregistry_attribute_group",
    "servicecatalogappregistry_attribute_group_association",
    "servicequotas_auto_management",
    "servicequotas_service_quota",
    "servicequotas_template",
    "servicequotas_template_association",
    "ses_active_receipt_rule_set",
    "ses_configuration_set",
    "ses_domain_dkim",
    "ses_domain_identity",
    "ses_domain_identity_verification",
    "ses_domain_mail_from",
    "ses_email_identity",
    "ses_event_destination",
    "ses_identity_notification_topic",
    "ses_identity_policy",
    "ses_receipt_filter",
    "ses_receipt_rule",
    "ses_receipt_rule_set",
    "ses_template",
    "sesv2_account_suppression_attributes",
    "sesv2_account_vdm_attributes",
    "sesv2_configuration_set",
    "sesv2_configuration_set_event_destination",
    "sesv2_contact_list",
    "sesv2_dedicated_ip_assignment",
    "sesv2_dedicated_ip_pool",
    "sesv2_email_identity",
    "sesv2_email_identity_feedback_attributes",
    "sesv2_email_identity_mail_from_attributes",
    "sesv2_email_identity_policy",
    "sesv2_multi_region_endpoint",
    "sesv2_tenant",
    "sesv2_tenant_resource_association",
    "sfn_activity",
    "sfn_alias",
    "sfn_state_machine",
    "shield_application_layer_automatic_response",
    "shield_drt_access_log_bucket_association",
    "shield_drt_access_role_arn_association",
    "shield_proactive_engagement",
    "shield_protection",
    "shield_protection_group",
    "shield_protection_health_check_association",
    "shield_subscription",
    "signer_signing_job",
    "signer_signing_profile",
    "signer_signing_profile_permission",
    "snapshot_create_volume_permission",
    "sns_platform_application",
    "sns_sms_preferences",
    "sns_topic",
    "sns_topic_data_protection_policy",
    "sns_topic_policy",
    "sns_topic_subscription",
    "spot_datafeed_subscription",
    "spot_fleet_request",
    "spot_instance_request",
    "sqs_queue",
    "sqs_queue_policy",
    "sqs_queue_redrive_allow_policy",
    "sqs_queue_redrive_policy",
    "ssm_activation",
    "ssm_association",
    "ssm_default_patch_baseline",
    "ssm_document",
    "ssm_maintenance_window",
    "ssm_maintenance_window_target",
    "ssm_maintenance_window_task",
    "ssm_parameter",
    "ssm_patch_baseline",
    "ssm_patch_group",
    "ssm_resource_data_sync",
    "ssm_service_setting",
    "ssmcontacts_contact",
    "ssmcontacts_contact_channel",
    "ssmcontacts_plan",
    "ssmcontacts_rotation",
    "ssmincidents_replication_set",
    "ssmincidents_response_plan",
    "ssmquicksetup_configuration_manager",
    "ssoadmin_account_assignment",
    "ssoadmin_application",
    "ssoadmin_application_access_scope",
    "ssoadmin_application_assignment",
    "ssoadmin_application_assignment_configuration",
    "ssoadmin_customer_managed_policy_attachment",
    "ssoadmin_customer_managed_policy_attachments_exclusive",
    "ssoadmin_instance_access_control_attributes",
    "ssoadmin_managed_policy_attachment",
    "ssoadmin_managed_policy_attachments_exclusive",
    "ssoadmin_permission_set",
    "ssoadmin_permission_set_inline_policy",
    "ssoadmin_permissions_boundary_attachment",
    "ssoadmin_region",
    "ssoadmin_trusted_token_issuer",
    "storagegateway_cache",
    "storagegateway_cached_iscsi_volume",
    "storagegateway_file_system_association",
    "storagegateway_gateway",
    "storagegateway_nfs_file_share",
    "storagegateway_smb_file_share",
    "storagegateway_stored_iscsi_volume",
    "storagegateway_tape_pool",
    "storagegateway_upload_buffer",
    "storagegateway_working_storage",
    "subnet",
    "swf_domain",
    "synthetics_canary",
    "synthetics_group",
    "synthetics_group_association",
    "timestreaminfluxdb_db_backup",
    "timestreaminfluxdb_db_cluster",
    "timestreaminfluxdb_db_instance",
    "timestreamquery_scheduled_query",
    "timestreamwrite_database",
    "timestreamwrite_table",
    "transcribe_language_model",
    "transcribe_medical_vocabulary",
    "transcribe_vocabulary",
    "transcribe_vocabulary_filter",
    "transfer_access",
    "transfer_agreement",
    "transfer_certificate",
    "transfer_connector",
    "transfer_host_key",
    "transfer_profile",
    "transfer_server",
    "transfer_ssh_key",
    "transfer_tag",
    "transfer_user",
    "transfer_web_app",
    "transfer_web_app_customization",
    "transfer_workflow",
    "uxc_account_customizations",
    "verifiedaccess_endpoint",
    "verifiedaccess_group",
    "verifiedaccess_instance",
    "verifiedaccess_instance_logging_configuration",
    "verifiedaccess_instance_trust_provider_attachment",
    "verifiedaccess_trust_provider",
    "verifiedpermissions_identity_source",
    "verifiedpermissions_policy",
    "verifiedpermissions_policy_store",
    "verifiedpermissions_policy_template",
    "verifiedpermissions_schema",
    "volume_attachment",
    "vpc",
    "vpc_block_public_access_exclusion",
    "vpc_block_public_access_options",
    "vpc_dhcp_options",
    "vpc_dhcp_options_association",
    "vpc_encryption_control",
    "vpc_endpoint",
    "vpc_endpoint_connection_accepter",
    "vpc_endpoint_connection_notification",
    "vpc_endpoint_policy",
    "vpc_endpoint_private_dns",
    "vpc_endpoint_route_table_association",
    "vpc_endpoint_security_group_association",
    "vpc_endpoint_service",
    "vpc_endpoint_service_allowed_principal",
    "vpc_endpoint_service_private_dns_verification",
    "vpc_endpoint_subnet_association",
    "vpc_ipam",
    "vpc_ipam_organization_admin_account",
    "vpc_ipam_pool",
    "vpc_ipam_pool_cidr",
    "vpc_ipam_pool_cidr_allocation",
    "vpc_ipam_preview_next_cidr",
    "vpc_ipam_resource_discovery",
    "vpc_ipam_resource_discovery_association",
    "vpc_ipam_scope",
    "vpc_ipv4_cidr_block_association",
    "vpc_ipv6_cidr_block_association",
    "vpc_network_performance_metric_subscription",
    "vpc_peering_connection",
    "vpc_peering_connection_accepter",
    "vpc_peering_connection_options",
    "vpc_route_server",
    "vpc_route_server_endpoint",
    "vpc_route_server_peer",
    "vpc_route_server_propagation",
    "vpc_route_server_vpc_association",
    "vpc_security_group_egress_rule",
    "vpc_security_group_ingress_rule",
    "vpc_security_group_rules_exclusive",
    "vpc_security_group_vpc_association",
    "vpclattice_access_log_subscription",
    "vpclattice_auth_policy",
    "vpclattice_domain_verification",
    "vpclattice_listener",
    "vpclattice_listener_rule",
    "vpclattice_resource_configuration",
    "vpclattice_resource_gateway",
    "vpclattice_resource_policy",
    "vpclattice_service",
    "vpclattice_service_network",
    "vpclattice_service_network_resource_association",
    "vpclattice_service_network_service_association",
    "vpclattice_service_network_vpc_association",
    "vpclattice_target_group",
    "vpclattice_target_group_attachment",
    "vpn_concentrator",
    "vpn_connection",
    "vpn_connection_route",
    "vpn_gateway",
    "vpn_gateway_attachment",
    "vpn_gateway_route_propagation",
    "waf_byte_match_set",
    "waf_geo_match_set",
    "waf_ipset",
    "waf_rate_based_rule",
    "waf_regex_match_set",
    "waf_regex_pattern_set",
    "waf_rule",
    "waf_rule_group",
    "waf_size_constraint_set",
    "waf_sql_injection_match_set",
    "waf_web_acl",
    "waf_xss_match_set",
    "wafregional_byte_match_set",
    "wafregional_geo_match_set",
    "wafregional_ipset",
    "wafregional_rate_based_rule",
    "wafregional_regex_match_set",
    "wafregional_regex_pattern_set",
    "wafregional_rule",
    "wafregional_rule_group",
    "wafregional_size_constraint_set",
    "wafregional_sql_injection_match_set",
    "wafregional_web_acl",
    "wafregional_web_acl_association",
    "wafregional_xss_match_set",
    "wafv2_api_key",
    "wafv2_ip_set",
    "wafv2_regex_pattern_set",
    "wafv2_rule_group",
    "wafv2_web_acl",
    "wafv2_web_acl_association",
    "wafv2_web_acl_logging_configuration",
    "wafv2_web_acl_rule",
    "wafv2_web_acl_rule_group_association",
    "workmail_default_domain",
    "workmail_domain",
    "workmail_group",
    "workmail_organization",
    "workmail_user",
    "workspaces_connection_alias",
    "workspaces_directory",
    "workspaces_ip_group",
    "workspaces_pool",
    "workspaces_workspace",
    "workspacesweb_browser_settings",
    "workspacesweb_browser_settings_association",
    "workspacesweb_data_protection_settings",
    "workspacesweb_data_protection_settings_association",
    "workspacesweb_identity_provider",
    "workspacesweb_ip_access_settings",
    "workspacesweb_ip_access_settings_association",
    "workspacesweb_network_settings",
    "workspacesweb_network_settings_association",
    "workspacesweb_portal",
    "workspacesweb_session_logger",
    "workspacesweb_session_logger_association",
    "workspacesweb_trust_store",
    "workspacesweb_trust_store_association",
    "workspacesweb_user_access_logging_settings",
    "workspacesweb_user_access_logging_settings_association",
    "workspacesweb_user_settings",
    "workspacesweb_user_settings_association",
    "xray_encryption_config",
    "xray_group",
    "xray_indexing_rule",
    "xray_resource_policy",
    "xray_sampling_rule",
    "xray_trace_segment_destination",
]

# Type-checking-only imports for static analyzers (pyright/mypy).
# At runtime TYPE_CHECKING is False, preserving lazy loading.
if typing.TYPE_CHECKING:
    pass
    from . import accessanalyzer_analyzer as accessanalyzer_analyzer
    from . import accessanalyzer_archive_rule as accessanalyzer_archive_rule
    from . import account_alternate_contact as account_alternate_contact
    from . import account_primary_contact as account_primary_contact
    from . import account_region as account_region
    from . import accountaccess_application as accountaccess_application
    from . import accountaccess_entitlement as accountaccess_entitlement
    from . import acm_certificate as acm_certificate
    from . import acm_certificate_validation as acm_certificate_validation
    from . import acmpca_certificate as acmpca_certificate
    from . import acmpca_certificate_authority as acmpca_certificate_authority
    from . import acmpca_certificate_authority_certificate as acmpca_certificate_authority_certificate
    from . import acmpca_permission as acmpca_permission
    from . import acmpca_policy as acmpca_policy
    from . import agentregistry_registry as agentregistry_registry
    from . import alb as alb
    from . import alb_listener as alb_listener
    from . import alb_listener_certificate as alb_listener_certificate
    from . import alb_listener_rule as alb_listener_rule
    from . import alb_target_group as alb_target_group
    from . import alb_target_group_attachment as alb_target_group_attachment
    from . import ami as ami
    from . import ami_copy as ami_copy
    from . import ami_from_instance as ami_from_instance
    from . import ami_launch_permission as ami_launch_permission
    from . import amplify_app as amplify_app
    from . import amplify_backend_environment as amplify_backend_environment
    from . import amplify_branch as amplify_branch
    from . import amplify_domain_association as amplify_domain_association
    from . import amplify_webhook as amplify_webhook
    from . import api_gateway_account as api_gateway_account
    from . import api_gateway_api_key as api_gateway_api_key
    from . import api_gateway_authorizer as api_gateway_authorizer
    from . import api_gateway_base_path_mapping as api_gateway_base_path_mapping
    from . import api_gateway_client_certificate as api_gateway_client_certificate
    from . import api_gateway_deployment as api_gateway_deployment
    from . import api_gateway_documentation_part as api_gateway_documentation_part
    from . import api_gateway_documentation_version as api_gateway_documentation_version
    from . import api_gateway_domain_name as api_gateway_domain_name
    from . import api_gateway_domain_name_access_association as api_gateway_domain_name_access_association
    from . import api_gateway_gateway_response as api_gateway_gateway_response
    from . import api_gateway_integration as api_gateway_integration
    from . import api_gateway_integration_response as api_gateway_integration_response
    from . import api_gateway_method as api_gateway_method
    from . import api_gateway_method_response as api_gateway_method_response
    from . import api_gateway_method_settings as api_gateway_method_settings
    from . import api_gateway_model as api_gateway_model
    from . import api_gateway_request_validator as api_gateway_request_validator
    from . import api_gateway_resource as api_gateway_resource
    from . import api_gateway_rest_api as api_gateway_rest_api
    from . import api_gateway_rest_api_policy as api_gateway_rest_api_policy
    from . import api_gateway_rest_api_put as api_gateway_rest_api_put
    from . import api_gateway_stage as api_gateway_stage
    from . import api_gateway_usage_plan as api_gateway_usage_plan
    from . import api_gateway_usage_plan_key as api_gateway_usage_plan_key
    from . import api_gateway_vpc_link as api_gateway_vpc_link
    from . import apigatewayv2_api as apigatewayv2_api
    from . import apigatewayv2_api_mapping as apigatewayv2_api_mapping
    from . import apigatewayv2_authorizer as apigatewayv2_authorizer
    from . import apigatewayv2_deployment as apigatewayv2_deployment
    from . import apigatewayv2_domain_name as apigatewayv2_domain_name
    from . import apigatewayv2_integration as apigatewayv2_integration
    from . import apigatewayv2_integration_response as apigatewayv2_integration_response
    from . import apigatewayv2_model as apigatewayv2_model
    from . import apigatewayv2_route as apigatewayv2_route
    from . import apigatewayv2_route_response as apigatewayv2_route_response
    from . import apigatewayv2_routing_rule as apigatewayv2_routing_rule
    from . import apigatewayv2_stage as apigatewayv2_stage
    from . import apigatewayv2_vpc_link as apigatewayv2_vpc_link
    from . import app_cookie_stickiness_policy as app_cookie_stickiness_policy
    from . import appautoscaling_policy as appautoscaling_policy
    from . import appautoscaling_scheduled_action as appautoscaling_scheduled_action
    from . import appautoscaling_target as appautoscaling_target
    from . import appconfig_application as appconfig_application
    from . import appconfig_configuration_profile as appconfig_configuration_profile
    from . import appconfig_deployment as appconfig_deployment
    from . import appconfig_deployment_strategy as appconfig_deployment_strategy
    from . import appconfig_environment as appconfig_environment
    from . import appconfig_extension as appconfig_extension
    from . import appconfig_extension_association as appconfig_extension_association
    from . import appconfig_hosted_configuration_version as appconfig_hosted_configuration_version
    from . import appfabric_app_authorization as appfabric_app_authorization
    from . import appfabric_app_authorization_connection as appfabric_app_authorization_connection
    from . import appfabric_app_bundle as appfabric_app_bundle
    from . import appfabric_ingestion as appfabric_ingestion
    from . import appfabric_ingestion_destination as appfabric_ingestion_destination
    from . import appflow_connector_profile as appflow_connector_profile
    from . import appflow_flow as appflow_flow
    from . import appintegrations_data_integration as appintegrations_data_integration
    from . import appintegrations_event_integration as appintegrations_event_integration
    from . import applicationinsights_application as applicationinsights_application
    from . import appmesh_gateway_route as appmesh_gateway_route
    from . import appmesh_mesh as appmesh_mesh
    from . import appmesh_route as appmesh_route
    from . import appmesh_virtual_gateway as appmesh_virtual_gateway
    from . import appmesh_virtual_node as appmesh_virtual_node
    from . import appmesh_virtual_router as appmesh_virtual_router
    from . import appmesh_virtual_service as appmesh_virtual_service
    from . import apprunner_auto_scaling_configuration_version as apprunner_auto_scaling_configuration_version
    from . import apprunner_connection as apprunner_connection
    from . import apprunner_custom_domain_association as apprunner_custom_domain_association
    from . import apprunner_default_auto_scaling_configuration_version as apprunner_default_auto_scaling_configuration_version
    from . import apprunner_deployment as apprunner_deployment
    from . import apprunner_observability_configuration as apprunner_observability_configuration
    from . import apprunner_service as apprunner_service
    from . import apprunner_vpc_connector as apprunner_vpc_connector
    from . import apprunner_vpc_ingress_connection as apprunner_vpc_ingress_connection
    from . import appstream_directory_config as appstream_directory_config
    from . import appstream_fleet as appstream_fleet
    from . import appstream_fleet_stack_association as appstream_fleet_stack_association
    from . import appstream_image_builder as appstream_image_builder
    from . import appstream_stack as appstream_stack
    from . import appstream_user as appstream_user
    from . import appstream_user_stack_association as appstream_user_stack_association
    from . import appsync_api as appsync_api
    from . import appsync_api_cache as appsync_api_cache
    from . import appsync_api_key as appsync_api_key
    from . import appsync_channel_namespace as appsync_channel_namespace
    from . import appsync_datasource as appsync_datasource
    from . import appsync_domain_name as appsync_domain_name
    from . import appsync_domain_name_api_association as appsync_domain_name_api_association
    from . import appsync_function as appsync_function
    from . import appsync_graphql_api as appsync_graphql_api
    from . import appsync_resolver as appsync_resolver
    from . import appsync_source_api_association as appsync_source_api_association
    from . import appsync_type as appsync_type
    from . import arcregionswitch_plan as arcregionswitch_plan
    from . import arczonalshift_autoshift_observer_notification_status as arczonalshift_autoshift_observer_notification_status
    from . import arczonalshift_zonal_autoshift_configuration as arczonalshift_zonal_autoshift_configuration
    from . import athena_capacity_reservation as athena_capacity_reservation
    from . import athena_data_catalog as athena_data_catalog
    from . import athena_database as athena_database
    from . import athena_named_query as athena_named_query
    from . import athena_prepared_statement as athena_prepared_statement
    from . import athena_workgroup as athena_workgroup
    from . import auditmanager_account_registration as auditmanager_account_registration
    from . import auditmanager_assessment as auditmanager_assessment
    from . import auditmanager_assessment_delegation as auditmanager_assessment_delegation
    from . import auditmanager_assessment_report as auditmanager_assessment_report
    from . import auditmanager_control as auditmanager_control
    from . import auditmanager_framework as auditmanager_framework
    from . import auditmanager_framework_share as auditmanager_framework_share
    from . import auditmanager_organization_admin_account_registration as auditmanager_organization_admin_account_registration
    from . import autoscaling_attachment as autoscaling_attachment
    from . import autoscaling_group as autoscaling_group
    from . import autoscaling_group_tag as autoscaling_group_tag
    from . import autoscaling_lifecycle_hook as autoscaling_lifecycle_hook
    from . import autoscaling_notification as autoscaling_notification
    from . import autoscaling_policy as autoscaling_policy
    from . import autoscaling_schedule as autoscaling_schedule
    from . import autoscaling_traffic_source_attachment as autoscaling_traffic_source_attachment
    from . import autoscalingplans_scaling_plan as autoscalingplans_scaling_plan
    from . import backup_framework as backup_framework
    from . import backup_global_settings as backup_global_settings
    from . import backup_logically_air_gapped_vault as backup_logically_air_gapped_vault
    from . import backup_plan as backup_plan
    from . import backup_region_settings as backup_region_settings
    from . import backup_report_plan as backup_report_plan
    from . import backup_restore_testing_plan as backup_restore_testing_plan
    from . import backup_restore_testing_selection as backup_restore_testing_selection
    from . import backup_selection as backup_selection
    from . import backup_vault as backup_vault
    from . import backup_vault_lock_configuration as backup_vault_lock_configuration
    from . import backup_vault_notifications as backup_vault_notifications
    from . import backup_vault_policy as backup_vault_policy
    from . import batch_compute_environment as batch_compute_environment
    from . import batch_job_definition as batch_job_definition
    from . import batch_job_queue as batch_job_queue
    from . import batch_scheduling_policy as batch_scheduling_policy
    from . import bcmdataexports_export as bcmdataexports_export
    from . import bedrock_custom_model as bedrock_custom_model
    from . import bedrock_enforced_guardrail_configuration as bedrock_enforced_guardrail_configuration
    from . import bedrock_evaluation_job as bedrock_evaluation_job
    from . import bedrock_foundation_model_agreement as bedrock_foundation_model_agreement
    from . import bedrock_guardrail as bedrock_guardrail
    from . import bedrock_guardrail_resource_policy as bedrock_guardrail_resource_policy
    from . import bedrock_guardrail_version as bedrock_guardrail_version
    from . import bedrock_inference_profile as bedrock_inference_profile
    from . import bedrock_model_invocation_job as bedrock_model_invocation_job
    from . import bedrock_model_invocation_logging_configuration as bedrock_model_invocation_logging_configuration
    from . import bedrock_provisioned_model_throughput as bedrock_provisioned_model_throughput
    from . import bedrock_use_case_for_model_access as bedrock_use_case_for_model_access
    from . import bedrockagent_agent as bedrockagent_agent
    from . import bedrockagent_agent_action_group as bedrockagent_agent_action_group
    from . import bedrockagent_agent_alias as bedrockagent_agent_alias
    from . import bedrockagent_agent_collaborator as bedrockagent_agent_collaborator
    from . import bedrockagent_agent_knowledge_base_association as bedrockagent_agent_knowledge_base_association
    from . import bedrockagent_data_source as bedrockagent_data_source
    from . import bedrockagent_flow as bedrockagent_flow
    from . import bedrockagent_knowledge_base as bedrockagent_knowledge_base
    from . import bedrockagent_prompt as bedrockagent_prompt
    from . import bedrockagentcore_agent_runtime as bedrockagentcore_agent_runtime
    from . import bedrockagentcore_agent_runtime_endpoint as bedrockagentcore_agent_runtime_endpoint
    from . import bedrockagentcore_api_key_credential_provider as bedrockagentcore_api_key_credential_provider
    from . import bedrockagentcore_browser as bedrockagentcore_browser
    from . import bedrockagentcore_browser_profile as bedrockagentcore_browser_profile
    from . import bedrockagentcore_code_interpreter as bedrockagentcore_code_interpreter
    from . import bedrockagentcore_evaluator as bedrockagentcore_evaluator
    from . import bedrockagentcore_gateway as bedrockagentcore_gateway
    from . import bedrockagentcore_gateway_rule as bedrockagentcore_gateway_rule
    from . import bedrockagentcore_gateway_target as bedrockagentcore_gateway_target
    from . import bedrockagentcore_harness as bedrockagentcore_harness
    from . import bedrockagentcore_memory as bedrockagentcore_memory
    from . import bedrockagentcore_memory_strategy as bedrockagentcore_memory_strategy
    from . import bedrockagentcore_oauth2_credential_provider as bedrockagentcore_oauth2_credential_provider
    from . import bedrockagentcore_online_evaluation_config as bedrockagentcore_online_evaluation_config
    from . import bedrockagentcore_policy as bedrockagentcore_policy
    from . import bedrockagentcore_policy_engine as bedrockagentcore_policy_engine
    from . import bedrockagentcore_registry as bedrockagentcore_registry
    from . import bedrockagentcore_resource_policy as bedrockagentcore_resource_policy
    from . import bedrockagentcore_token_vault_cmk as bedrockagentcore_token_vault_cmk
    from . import bedrockagentcore_workload_identity as bedrockagentcore_workload_identity
    from . import bedrockdataautomation_blueprint as bedrockdataautomation_blueprint
    from . import bedrockdataautomation_library as bedrockdataautomation_library
    from . import bedrockdataautomation_project as bedrockdataautomation_project
    from . import billing_view as billing_view
    from . import budgets_budget as budgets_budget
    from . import budgets_budget_action as budgets_budget_action
    from . import ce_anomaly_monitor as ce_anomaly_monitor
    from . import ce_anomaly_subscription as ce_anomaly_subscription
    from . import ce_cost_allocation_tag as ce_cost_allocation_tag
    from . import ce_cost_category as ce_cost_category
    from . import chatbot_slack_channel_configuration as chatbot_slack_channel_configuration
    from . import chatbot_teams_channel_configuration as chatbot_teams_channel_configuration
    from . import chime_voice_connector as chime_voice_connector
    from . import chime_voice_connector_group as chime_voice_connector_group
    from . import chime_voice_connector_logging as chime_voice_connector_logging
    from . import chime_voice_connector_origination as chime_voice_connector_origination
    from . import chime_voice_connector_streaming as chime_voice_connector_streaming
    from . import chime_voice_connector_termination as chime_voice_connector_termination
    from . import chime_voice_connector_termination_credentials as chime_voice_connector_termination_credentials
    from . import chimesdkmediapipelines_media_insights_pipeline_configuration as chimesdkmediapipelines_media_insights_pipeline_configuration
    from . import chimesdkvoice_global_settings as chimesdkvoice_global_settings
    from . import chimesdkvoice_sip_media_application as chimesdkvoice_sip_media_application
    from . import chimesdkvoice_sip_rule as chimesdkvoice_sip_rule
    from . import chimesdkvoice_voice_profile_domain as chimesdkvoice_voice_profile_domain
    from . import cleanrooms_collaboration as cleanrooms_collaboration
    from . import cleanrooms_configured_table as cleanrooms_configured_table
    from . import cleanrooms_membership as cleanrooms_membership
    from . import cloud9_environment_ec2 as cloud9_environment_ec2
    from . import cloud9_environment_membership as cloud9_environment_membership
    from . import cloudcontrolapi_resource as cloudcontrolapi_resource
    from . import cloudformation_stack as cloudformation_stack
    from . import cloudformation_stack_instances as cloudformation_stack_instances
    from . import cloudformation_stack_set as cloudformation_stack_set
    from . import cloudformation_stack_set_instance as cloudformation_stack_set_instance
    from . import cloudformation_type as cloudformation_type
    from . import cloudfront_anycast_ip_list as cloudfront_anycast_ip_list
    from . import cloudfront_cache_policy as cloudfront_cache_policy
    from . import cloudfront_connection_function as cloudfront_connection_function
    from . import cloudfront_connection_group as cloudfront_connection_group
    from . import cloudfront_continuous_deployment_policy as cloudfront_continuous_deployment_policy
    from . import cloudfront_distribution as cloudfront_distribution
    from . import cloudfront_distribution_tenant as cloudfront_distribution_tenant
    from . import cloudfront_field_level_encryption_config as cloudfront_field_level_encryption_config
    from . import cloudfront_field_level_encryption_profile as cloudfront_field_level_encryption_profile
    from . import cloudfront_function as cloudfront_function
    from . import cloudfront_key_group as cloudfront_key_group
    from . import cloudfront_key_value_store as cloudfront_key_value_store
    from . import cloudfront_monitoring_subscription as cloudfront_monitoring_subscription
    from . import cloudfront_multitenant_distribution as cloudfront_multitenant_distribution
    from . import cloudfront_origin_access_control as cloudfront_origin_access_control
    from . import cloudfront_origin_access_identity as cloudfront_origin_access_identity
    from . import cloudfront_origin_request_policy as cloudfront_origin_request_policy
    from . import cloudfront_public_key as cloudfront_public_key
    from . import cloudfront_realtime_log_config as cloudfront_realtime_log_config
    from . import cloudfront_response_headers_policy as cloudfront_response_headers_policy
    from . import cloudfront_trust_store as cloudfront_trust_store
    from . import cloudfront_vpc_origin as cloudfront_vpc_origin
    from . import cloudfrontkeyvaluestore_key as cloudfrontkeyvaluestore_key
    from . import cloudfrontkeyvaluestore_keys_exclusive as cloudfrontkeyvaluestore_keys_exclusive
    from . import cloudhsm_v2_cluster as cloudhsm_v2_cluster
    from . import cloudhsm_v2_hsm as cloudhsm_v2_hsm
    from . import cloudsearch_domain as cloudsearch_domain
    from . import cloudsearch_domain_service_access_policy as cloudsearch_domain_service_access_policy
    from . import cloudtrail as cloudtrail
    from . import cloudtrail_event_data_store as cloudtrail_event_data_store
    from . import cloudtrail_organization_delegated_admin_account as cloudtrail_organization_delegated_admin_account
    from . import cloudwatch_alarm_mute_rule as cloudwatch_alarm_mute_rule
    from . import cloudwatch_composite_alarm as cloudwatch_composite_alarm
    from . import cloudwatch_contributor_insight_rule as cloudwatch_contributor_insight_rule
    from . import cloudwatch_contributor_managed_insight_rule as cloudwatch_contributor_managed_insight_rule
    from . import cloudwatch_dashboard as cloudwatch_dashboard
    from . import cloudwatch_event_api_destination as cloudwatch_event_api_destination
    from . import cloudwatch_event_archive as cloudwatch_event_archive
    from . import cloudwatch_event_bus as cloudwatch_event_bus
    from . import cloudwatch_event_bus_policy as cloudwatch_event_bus_policy
    from . import cloudwatch_event_connection as cloudwatch_event_connection
    from . import cloudwatch_event_endpoint as cloudwatch_event_endpoint
    from . import cloudwatch_event_permission as cloudwatch_event_permission
    from . import cloudwatch_event_rule as cloudwatch_event_rule
    from . import cloudwatch_event_target as cloudwatch_event_target
    from . import cloudwatch_log_account_policy as cloudwatch_log_account_policy
    from . import cloudwatch_log_anomaly_detector as cloudwatch_log_anomaly_detector
    from . import cloudwatch_log_data_protection_policy as cloudwatch_log_data_protection_policy
    from . import cloudwatch_log_delivery as cloudwatch_log_delivery
    from . import cloudwatch_log_delivery_destination as cloudwatch_log_delivery_destination
    from . import cloudwatch_log_delivery_destination_policy as cloudwatch_log_delivery_destination_policy
    from . import cloudwatch_log_delivery_source as cloudwatch_log_delivery_source
    from . import cloudwatch_log_destination as cloudwatch_log_destination
    from . import cloudwatch_log_destination_policy as cloudwatch_log_destination_policy
    from . import cloudwatch_log_group as cloudwatch_log_group
    from . import cloudwatch_log_index_policy as cloudwatch_log_index_policy
    from . import cloudwatch_log_metric_filter as cloudwatch_log_metric_filter
    from . import cloudwatch_log_resource_policy as cloudwatch_log_resource_policy
    from . import cloudwatch_log_s3_table_integration_source as cloudwatch_log_s3_table_integration_source
    from . import cloudwatch_log_storage_tier_policy as cloudwatch_log_storage_tier_policy
    from . import cloudwatch_log_stream as cloudwatch_log_stream
    from . import cloudwatch_log_subscription_filter as cloudwatch_log_subscription_filter
    from . import cloudwatch_log_transformer as cloudwatch_log_transformer
    from . import cloudwatch_metric_alarm as cloudwatch_metric_alarm
    from . import cloudwatch_metric_stream as cloudwatch_metric_stream
    from . import cloudwatch_otel_enrichment as cloudwatch_otel_enrichment
    from . import cloudwatch_query_definition as cloudwatch_query_definition
    from . import cloudwatch_resource_metrics_configuration as cloudwatch_resource_metrics_configuration
    from . import cloudwatchomni_access_grant as cloudwatchomni_access_grant
    from . import cloudwatchomni_access_profile as cloudwatchomni_access_profile
    from . import cloudwatchomni_alert as cloudwatchomni_alert
    from . import cloudwatchomni_dashboard as cloudwatchomni_dashboard
    from . import cloudwatchomni_domain as cloudwatchomni_domain
    from . import cloudwatchomni_organization_access_grant as cloudwatchomni_organization_access_grant
    from . import cloudwatchomni_organization_domain as cloudwatchomni_organization_domain
    from . import cloudwatchomni_space as cloudwatchomni_space
    from . import cloudwatchomni_view as cloudwatchomni_view
    from . import codeartifact_domain as codeartifact_domain
    from . import codeartifact_domain_permissions_policy as codeartifact_domain_permissions_policy
    from . import codeartifact_repository as codeartifact_repository
    from . import codeartifact_repository_permissions_policy as codeartifact_repository_permissions_policy
    from . import codebuild_fleet as codebuild_fleet
    from . import codebuild_project as codebuild_project
    from . import codebuild_report_group as codebuild_report_group
    from . import codebuild_resource_policy as codebuild_resource_policy
    from . import codebuild_source_credential as codebuild_source_credential
    from . import codebuild_webhook as codebuild_webhook
    from . import codecatalyst_dev_environment as codecatalyst_dev_environment
    from . import codecatalyst_project as codecatalyst_project
    from . import codecatalyst_source_repository as codecatalyst_source_repository
    from . import codecommit_approval_rule_template as codecommit_approval_rule_template
    from . import codecommit_approval_rule_template_association as codecommit_approval_rule_template_association
    from . import codecommit_repository as codecommit_repository
    from . import codecommit_trigger as codecommit_trigger
    from . import codeconnections_connection as codeconnections_connection
    from . import codeconnections_host as codeconnections_host
    from . import codedeploy_app as codedeploy_app
    from . import codedeploy_deployment_config as codedeploy_deployment_config
    from . import codedeploy_deployment_group as codedeploy_deployment_group
    from . import codeguruprofiler_profiling_group as codeguruprofiler_profiling_group
    from . import codegurureviewer_repository_association as codegurureviewer_repository_association
    from . import codepipeline as codepipeline
    from . import codepipeline_custom_action_type as codepipeline_custom_action_type
    from . import codepipeline_webhook as codepipeline_webhook
    from . import codestarconnections_connection as codestarconnections_connection
    from . import codestarconnections_host as codestarconnections_host
    from . import codestarnotifications_notification_rule as codestarnotifications_notification_rule
    from . import cognito_identity_pool as cognito_identity_pool
    from . import cognito_identity_pool_provider_principal_tag as cognito_identity_pool_provider_principal_tag
    from . import cognito_identity_pool_roles_attachment as cognito_identity_pool_roles_attachment
    from . import cognito_identity_provider as cognito_identity_provider
    from . import cognito_log_delivery_configuration as cognito_log_delivery_configuration
    from . import cognito_managed_login_branding as cognito_managed_login_branding
    from . import cognito_managed_user_pool_client as cognito_managed_user_pool_client
    from . import cognito_resource_server as cognito_resource_server
    from . import cognito_risk_configuration as cognito_risk_configuration
    from . import cognito_user as cognito_user
    from . import cognito_user_group as cognito_user_group
    from . import cognito_user_in_group as cognito_user_in_group
    from . import cognito_user_pool as cognito_user_pool
    from . import cognito_user_pool_client as cognito_user_pool_client
    from . import cognito_user_pool_domain as cognito_user_pool_domain
    from . import cognito_user_pool_ui_customization as cognito_user_pool_ui_customization
    from . import comprehend_document_classifier as comprehend_document_classifier
    from . import comprehend_entity_recognizer as comprehend_entity_recognizer
    from . import computeoptimizer_enrollment_status as computeoptimizer_enrollment_status
    from . import computeoptimizer_recommendation_preferences as computeoptimizer_recommendation_preferences
    from . import config_aggregate_authorization as config_aggregate_authorization
    from . import config_config_rule as config_config_rule
    from . import config_configuration_aggregator as config_configuration_aggregator
    from . import config_configuration_recorder as config_configuration_recorder
    from . import config_configuration_recorder_status as config_configuration_recorder_status
    from . import config_conformance_pack as config_conformance_pack
    from . import config_connector as config_connector
    from . import config_delivery_channel as config_delivery_channel
    from . import config_organization_conformance_pack as config_organization_conformance_pack
    from . import config_organization_custom_policy_rule as config_organization_custom_policy_rule
    from . import config_organization_custom_rule as config_organization_custom_rule
    from . import config_organization_managed_rule as config_organization_managed_rule
    from . import config_remediation_configuration as config_remediation_configuration
    from . import config_retention_configuration as config_retention_configuration
    from . import connect_bot_association as connect_bot_association
    from . import connect_contact_flow as connect_contact_flow
    from . import connect_contact_flow_module as connect_contact_flow_module
    from . import connect_hours_of_operation as connect_hours_of_operation
    from . import connect_instance as connect_instance
    from . import connect_instance_storage_config as connect_instance_storage_config
    from . import connect_lambda_function_association as connect_lambda_function_association
    from . import connect_phone_number as connect_phone_number
    from . import connect_phone_number_contact_flow_association as connect_phone_number_contact_flow_association
    from . import connect_queue as connect_queue
    from . import connect_quick_connect as connect_quick_connect
    from . import connect_routing_profile as connect_routing_profile
    from . import connect_security_profile as connect_security_profile
    from . import connect_user as connect_user
    from . import connect_user_hierarchy_group as connect_user_hierarchy_group
    from . import connect_user_hierarchy_structure as connect_user_hierarchy_structure
    from . import connect_vocabulary as connect_vocabulary
    from . import continuum_collector as continuum_collector
    from . import continuum_integration as continuum_integration
    from . import controltower_baseline as controltower_baseline
    from . import controltower_control as controltower_control
    from . import controltower_landing_zone as controltower_landing_zone
    from . import costoptimizationhub_enrollment_status as costoptimizationhub_enrollment_status
    from . import costoptimizationhub_preferences as costoptimizationhub_preferences
    from . import cur_report_definition as cur_report_definition
    from . import customer_gateway as customer_gateway
    from . import customerprofiles_domain as customerprofiles_domain
    from . import customerprofiles_profile as customerprofiles_profile
    from . import data_aws_account_primary_contact as data_aws_account_primary_contact
    from . import data_aws_account_regions as data_aws_account_regions
    from . import data_aws_accountaccess_application as data_aws_accountaccess_application
    from . import data_aws_accountaccess_entitlements as data_aws_accountaccess_entitlements
    from . import data_aws_acm_certificate as data_aws_acm_certificate
    from . import data_aws_acmpca_certificate as data_aws_acmpca_certificate
    from . import data_aws_acmpca_certificate_authority as data_aws_acmpca_certificate_authority
    from . import data_aws_agentregistry_registry as data_aws_agentregistry_registry
    from . import data_aws_alb as data_aws_alb
    from . import data_aws_alb_listener as data_aws_alb_listener
    from . import data_aws_alb_target_group as data_aws_alb_target_group
    from . import data_aws_ami as data_aws_ami
    from . import data_aws_ami_ids as data_aws_ami_ids
    from . import data_aws_api_gateway_api_key as data_aws_api_gateway_api_key
    from . import data_aws_api_gateway_api_keys as data_aws_api_gateway_api_keys
    from . import data_aws_api_gateway_authorizer as data_aws_api_gateway_authorizer
    from . import data_aws_api_gateway_authorizers as data_aws_api_gateway_authorizers
    from . import data_aws_api_gateway_domain_name as data_aws_api_gateway_domain_name
    from . import data_aws_api_gateway_export as data_aws_api_gateway_export
    from . import data_aws_api_gateway_resource as data_aws_api_gateway_resource
    from . import data_aws_api_gateway_rest_api as data_aws_api_gateway_rest_api
    from . import data_aws_api_gateway_sdk as data_aws_api_gateway_sdk
    from . import data_aws_api_gateway_vpc_link as data_aws_api_gateway_vpc_link
    from . import data_aws_apigatewayv2_api as data_aws_apigatewayv2_api
    from . import data_aws_apigatewayv2_apis as data_aws_apigatewayv2_apis
    from . import data_aws_apigatewayv2_export as data_aws_apigatewayv2_export
    from . import data_aws_apigatewayv2_vpc_link as data_aws_apigatewayv2_vpc_link
    from . import data_aws_appconfig_application as data_aws_appconfig_application
    from . import data_aws_appconfig_configuration_profile as data_aws_appconfig_configuration_profile
    from . import data_aws_appconfig_configuration_profiles as data_aws_appconfig_configuration_profiles
    from . import data_aws_appconfig_environment as data_aws_appconfig_environment
    from . import data_aws_appconfig_environments as data_aws_appconfig_environments
    from . import data_aws_appintegrations_event_integration as data_aws_appintegrations_event_integration
    from . import data_aws_appmesh_gateway_route as data_aws_appmesh_gateway_route
    from . import data_aws_appmesh_mesh as data_aws_appmesh_mesh
    from . import data_aws_appmesh_route as data_aws_appmesh_route
    from . import data_aws_appmesh_virtual_gateway as data_aws_appmesh_virtual_gateway
    from . import data_aws_appmesh_virtual_node as data_aws_appmesh_virtual_node
    from . import data_aws_appmesh_virtual_router as data_aws_appmesh_virtual_router
    from . import data_aws_appmesh_virtual_service as data_aws_appmesh_virtual_service
    from . import data_aws_apprunner_hosted_zone_id as data_aws_apprunner_hosted_zone_id
    from . import data_aws_appstream_image as data_aws_appstream_image
    from . import data_aws_arcregionswitch_plan as data_aws_arcregionswitch_plan
    from . import data_aws_arcregionswitch_route53_health_checks as data_aws_arcregionswitch_route53_health_checks
    from . import data_aws_arn as data_aws_arn
    from . import data_aws_athena_named_query as data_aws_athena_named_query
    from . import data_aws_auditmanager_control as data_aws_auditmanager_control
    from . import data_aws_auditmanager_framework as data_aws_auditmanager_framework
    from . import data_aws_autoscaling_group as data_aws_autoscaling_group
    from . import data_aws_autoscaling_groups as data_aws_autoscaling_groups
    from . import data_aws_availability_zone as data_aws_availability_zone
    from . import data_aws_availability_zones as data_aws_availability_zones
    from . import data_aws_backup_framework as data_aws_backup_framework
    from . import data_aws_backup_plan as data_aws_backup_plan
    from . import data_aws_backup_report_plan as data_aws_backup_report_plan
    from . import data_aws_backup_selection as data_aws_backup_selection
    from . import data_aws_backup_vault as data_aws_backup_vault
    from . import data_aws_batch_compute_environment as data_aws_batch_compute_environment
    from . import data_aws_batch_job_definition as data_aws_batch_job_definition
    from . import data_aws_batch_job_queue as data_aws_batch_job_queue
    from . import data_aws_batch_scheduling_policy as data_aws_batch_scheduling_policy
    from . import data_aws_bedrock_custom_model as data_aws_bedrock_custom_model
    from . import data_aws_bedrock_custom_models as data_aws_bedrock_custom_models
    from . import data_aws_bedrock_foundation_model as data_aws_bedrock_foundation_model
    from . import data_aws_bedrock_foundation_model_agreement_offers as data_aws_bedrock_foundation_model_agreement_offers
    from . import data_aws_bedrock_foundation_models as data_aws_bedrock_foundation_models
    from . import data_aws_bedrock_inference_profile as data_aws_bedrock_inference_profile
    from . import data_aws_bedrock_inference_profiles as data_aws_bedrock_inference_profiles
    from . import data_aws_bedrock_use_case_for_model_access as data_aws_bedrock_use_case_for_model_access
    from . import data_aws_bedrockagent_agent_versions as data_aws_bedrockagent_agent_versions
    from . import data_aws_billing_service_account as data_aws_billing_service_account
    from . import data_aws_billing_views as data_aws_billing_views
    from . import data_aws_budgets_budget as data_aws_budgets_budget
    from . import data_aws_caller_identity as data_aws_caller_identity
    from . import data_aws_canonical_user_id as data_aws_canonical_user_id
    from . import data_aws_ce_cost_category as data_aws_ce_cost_category
    from . import data_aws_ce_tags as data_aws_ce_tags
    from . import data_aws_chatbot_slack_workspace as data_aws_chatbot_slack_workspace
    from . import data_aws_cloudcontrolapi_resource as data_aws_cloudcontrolapi_resource
    from . import data_aws_cloudformation_export as data_aws_cloudformation_export
    from . import data_aws_cloudformation_stack as data_aws_cloudformation_stack
    from . import data_aws_cloudformation_type as data_aws_cloudformation_type
    from . import data_aws_cloudfront_cache_policy as data_aws_cloudfront_cache_policy
    from . import data_aws_cloudfront_connection_group as data_aws_cloudfront_connection_group
    from . import data_aws_cloudfront_distribution as data_aws_cloudfront_distribution
    from . import data_aws_cloudfront_distribution_tenant as data_aws_cloudfront_distribution_tenant
    from . import data_aws_cloudfront_function as data_aws_cloudfront_function
    from . import data_aws_cloudfront_log_delivery_canonical_user_id as data_aws_cloudfront_log_delivery_canonical_user_id
    from . import data_aws_cloudfront_origin_access_control as data_aws_cloudfront_origin_access_control
    from . import data_aws_cloudfront_origin_access_identities as data_aws_cloudfront_origin_access_identities
    from . import data_aws_cloudfront_origin_access_identity as data_aws_cloudfront_origin_access_identity
    from . import data_aws_cloudfront_origin_request_policy as data_aws_cloudfront_origin_request_policy
    from . import data_aws_cloudfront_realtime_log_config as data_aws_cloudfront_realtime_log_config
    from . import data_aws_cloudfront_response_headers_policy as data_aws_cloudfront_response_headers_policy
    from . import data_aws_cloudhsm_v2_cluster as data_aws_cloudhsm_v2_cluster
    from . import data_aws_cloudtrail_service_account as data_aws_cloudtrail_service_account
    from . import data_aws_cloudwatch_contributor_managed_insight_rules as data_aws_cloudwatch_contributor_managed_insight_rules
    from . import data_aws_cloudwatch_event_bus as data_aws_cloudwatch_event_bus
    from . import data_aws_cloudwatch_event_buses as data_aws_cloudwatch_event_buses
    from . import data_aws_cloudwatch_event_connection as data_aws_cloudwatch_event_connection
    from . import data_aws_cloudwatch_event_source as data_aws_cloudwatch_event_source
    from . import data_aws_cloudwatch_log_data_protection_policy_document as data_aws_cloudwatch_log_data_protection_policy_document
    from . import data_aws_cloudwatch_log_group as data_aws_cloudwatch_log_group
    from . import data_aws_cloudwatch_log_groups as data_aws_cloudwatch_log_groups
    from . import data_aws_codeartifact_authorization_token as data_aws_codeartifact_authorization_token
    from . import data_aws_codeartifact_repository_endpoint as data_aws_codeartifact_repository_endpoint
    from . import data_aws_codebuild_fleet as data_aws_codebuild_fleet
    from . import data_aws_codecatalyst_dev_environment as data_aws_codecatalyst_dev_environment
    from . import data_aws_codecommit_approval_rule_template as data_aws_codecommit_approval_rule_template
    from . import data_aws_codecommit_repository as data_aws_codecommit_repository
    from . import data_aws_codeguruprofiler_profiling_group as data_aws_codeguruprofiler_profiling_group
    from . import data_aws_codestarconnections_connection as data_aws_codestarconnections_connection
    from . import data_aws_cognito_identity_pool as data_aws_cognito_identity_pool
    from . import data_aws_cognito_user_group as data_aws_cognito_user_group
    from . import data_aws_cognito_user_groups as data_aws_cognito_user_groups
    from . import data_aws_cognito_user_pool as data_aws_cognito_user_pool
    from . import data_aws_cognito_user_pool_client as data_aws_cognito_user_pool_client
    from . import data_aws_cognito_user_pool_clients as data_aws_cognito_user_pool_clients
    from . import data_aws_cognito_user_pool_signing_certificate as data_aws_cognito_user_pool_signing_certificate
    from . import data_aws_cognito_user_pools as data_aws_cognito_user_pools
    from . import data_aws_connect_bot_association as data_aws_connect_bot_association
    from . import data_aws_connect_contact_flow as data_aws_connect_contact_flow
    from . import data_aws_connect_contact_flow_module as data_aws_connect_contact_flow_module
    from . import data_aws_connect_hours_of_operation as data_aws_connect_hours_of_operation
    from . import data_aws_connect_instance as data_aws_connect_instance
    from . import data_aws_connect_instance_storage_config as data_aws_connect_instance_storage_config
    from . import data_aws_connect_lambda_function_association as data_aws_connect_lambda_function_association
    from . import data_aws_connect_prompt as data_aws_connect_prompt
    from . import data_aws_connect_queue as data_aws_connect_queue
    from . import data_aws_connect_quick_connect as data_aws_connect_quick_connect
    from . import data_aws_connect_routing_profile as data_aws_connect_routing_profile
    from . import data_aws_connect_security_profile as data_aws_connect_security_profile
    from . import data_aws_connect_user as data_aws_connect_user
    from . import data_aws_connect_user_hierarchy_group as data_aws_connect_user_hierarchy_group
    from . import data_aws_connect_user_hierarchy_structure as data_aws_connect_user_hierarchy_structure
    from . import data_aws_connect_vocabulary as data_aws_connect_vocabulary
    from . import data_aws_controltower_controls as data_aws_controltower_controls
    from . import data_aws_cur_report_definition as data_aws_cur_report_definition
    from . import data_aws_customer_gateway as data_aws_customer_gateway
    from . import data_aws_datapipeline_pipeline as data_aws_datapipeline_pipeline
    from . import data_aws_datapipeline_pipeline_definition as data_aws_datapipeline_pipeline_definition
    from . import data_aws_datazone_domain as data_aws_datazone_domain
    from . import data_aws_datazone_environment_blueprint as data_aws_datazone_environment_blueprint
    from . import data_aws_db_cluster_snapshot as data_aws_db_cluster_snapshot
    from . import data_aws_db_event_categories as data_aws_db_event_categories
    from . import data_aws_db_instance as data_aws_db_instance
    from . import data_aws_db_instances as data_aws_db_instances
    from . import data_aws_db_parameter_group as data_aws_db_parameter_group
    from . import data_aws_db_proxy as data_aws_db_proxy
    from . import data_aws_db_snapshot as data_aws_db_snapshot
    from . import data_aws_db_subnet_group as data_aws_db_subnet_group
    from . import data_aws_default_tags as data_aws_default_tags
    from . import data_aws_devopsguru_notification_channel as data_aws_devopsguru_notification_channel
    from . import data_aws_devopsguru_resource_collection as data_aws_devopsguru_resource_collection
    from . import data_aws_directory_service_directory as data_aws_directory_service_directory
    from . import data_aws_dms_certificate as data_aws_dms_certificate
    from . import data_aws_dms_endpoint as data_aws_dms_endpoint
    from . import data_aws_dms_replication_instance as data_aws_dms_replication_instance
    from . import data_aws_dms_replication_subnet_group as data_aws_dms_replication_subnet_group
    from . import data_aws_dms_replication_task as data_aws_dms_replication_task
    from . import data_aws_docdb_engine_version as data_aws_docdb_engine_version
    from . import data_aws_docdb_orderable_db_instance as data_aws_docdb_orderable_db_instance
    from . import data_aws_dx_connection as data_aws_dx_connection
    from . import data_aws_dx_gateway as data_aws_dx_gateway
    from . import data_aws_dx_location as data_aws_dx_location
    from . import data_aws_dx_locations as data_aws_dx_locations
    from . import data_aws_dx_router_configuration as data_aws_dx_router_configuration
    from . import data_aws_dynamodb_backups as data_aws_dynamodb_backups
    from . import data_aws_dynamodb_table as data_aws_dynamodb_table
    from . import data_aws_dynamodb_table_item as data_aws_dynamodb_table_item
    from . import data_aws_dynamodb_tables as data_aws_dynamodb_tables
    from . import data_aws_ebs_default_kms_key as data_aws_ebs_default_kms_key
    from . import data_aws_ebs_encryption_by_default as data_aws_ebs_encryption_by_default
    from . import data_aws_ebs_snapshot as data_aws_ebs_snapshot
    from . import data_aws_ebs_snapshot_ids as data_aws_ebs_snapshot_ids
    from . import data_aws_ebs_volume as data_aws_ebs_volume
    from . import data_aws_ebs_volumes as data_aws_ebs_volumes
    from . import data_aws_ec2_capacity_block_offering as data_aws_ec2_capacity_block_offering
    from . import data_aws_ec2_capacity_block_reservation as data_aws_ec2_capacity_block_reservation
    from . import data_aws_ec2_client_vpn_endpoint as data_aws_ec2_client_vpn_endpoint
    from . import data_aws_ec2_coip_pool as data_aws_ec2_coip_pool
    from . import data_aws_ec2_coip_pools as data_aws_ec2_coip_pools
    from . import data_aws_ec2_host as data_aws_ec2_host
    from . import data_aws_ec2_hosts as data_aws_ec2_hosts
    from . import data_aws_ec2_instance_type as data_aws_ec2_instance_type
    from . import data_aws_ec2_instance_type_offering as data_aws_ec2_instance_type_offering
    from . import data_aws_ec2_instance_type_offerings as data_aws_ec2_instance_type_offerings
    from . import data_aws_ec2_instance_types as data_aws_ec2_instance_types
    from . import data_aws_ec2_local_gateway as data_aws_ec2_local_gateway
    from . import data_aws_ec2_local_gateway_route_table as data_aws_ec2_local_gateway_route_table
    from . import data_aws_ec2_local_gateway_route_tables as data_aws_ec2_local_gateway_route_tables
    from . import data_aws_ec2_local_gateway_virtual_interface as data_aws_ec2_local_gateway_virtual_interface
    from . import data_aws_ec2_local_gateway_virtual_interface_group as data_aws_ec2_local_gateway_virtual_interface_group
    from . import data_aws_ec2_local_gateway_virtual_interface_groups as data_aws_ec2_local_gateway_virtual_interface_groups
    from . import data_aws_ec2_local_gateways as data_aws_ec2_local_gateways
    from . import data_aws_ec2_managed_prefix_list as data_aws_ec2_managed_prefix_list
    from . import data_aws_ec2_managed_prefix_lists as data_aws_ec2_managed_prefix_lists
    from . import data_aws_ec2_network_insights_analysis as data_aws_ec2_network_insights_analysis
    from . import data_aws_ec2_network_insights_path as data_aws_ec2_network_insights_path
    from . import data_aws_ec2_public_ipv4_pool as data_aws_ec2_public_ipv4_pool
    from . import data_aws_ec2_public_ipv4_pools as data_aws_ec2_public_ipv4_pools
    from . import data_aws_ec2_serial_console_access as data_aws_ec2_serial_console_access
    from . import data_aws_ec2_service_link_virtual_interface as data_aws_ec2_service_link_virtual_interface
    from . import data_aws_ec2_service_link_virtual_interfaces as data_aws_ec2_service_link_virtual_interfaces
    from . import data_aws_ec2_spot_price as data_aws_ec2_spot_price
    from . import data_aws_ec2_transit_gateway as data_aws_ec2_transit_gateway
    from . import data_aws_ec2_transit_gateway_attachment as data_aws_ec2_transit_gateway_attachment
    from . import data_aws_ec2_transit_gateway_attachments as data_aws_ec2_transit_gateway_attachments
    from . import data_aws_ec2_transit_gateway_connect as data_aws_ec2_transit_gateway_connect
    from . import data_aws_ec2_transit_gateway_connect_peer as data_aws_ec2_transit_gateway_connect_peer
    from . import data_aws_ec2_transit_gateway_dx_gateway_attachment as data_aws_ec2_transit_gateway_dx_gateway_attachment
    from . import data_aws_ec2_transit_gateway_multicast_domain as data_aws_ec2_transit_gateway_multicast_domain
    from . import data_aws_ec2_transit_gateway_peering_attachment as data_aws_ec2_transit_gateway_peering_attachment
    from . import data_aws_ec2_transit_gateway_peering_attachments as data_aws_ec2_transit_gateway_peering_attachments
    from . import data_aws_ec2_transit_gateway_route_table as data_aws_ec2_transit_gateway_route_table
    from . import data_aws_ec2_transit_gateway_route_table_associations as data_aws_ec2_transit_gateway_route_table_associations
    from . import data_aws_ec2_transit_gateway_route_table_propagations as data_aws_ec2_transit_gateway_route_table_propagations
    from . import data_aws_ec2_transit_gateway_route_table_routes as data_aws_ec2_transit_gateway_route_table_routes
    from . import data_aws_ec2_transit_gateway_route_tables as data_aws_ec2_transit_gateway_route_tables
    from . import data_aws_ec2_transit_gateway_vpc_attachment as data_aws_ec2_transit_gateway_vpc_attachment
    from . import data_aws_ec2_transit_gateway_vpc_attachments as data_aws_ec2_transit_gateway_vpc_attachments
    from . import data_aws_ec2_transit_gateway_vpn_attachment as data_aws_ec2_transit_gateway_vpn_attachment
    from . import data_aws_ecr_authorization_token as data_aws_ecr_authorization_token
    from . import data_aws_ecr_image as data_aws_ecr_image
    from . import data_aws_ecr_images as data_aws_ecr_images
    from . import data_aws_ecr_lifecycle_policy_document as data_aws_ecr_lifecycle_policy_document
    from . import data_aws_ecr_pull_through_cache_rule as data_aws_ecr_pull_through_cache_rule
    from . import data_aws_ecr_repositories as data_aws_ecr_repositories
    from . import data_aws_ecr_repository as data_aws_ecr_repository
    from . import data_aws_ecr_repository_creation_template as data_aws_ecr_repository_creation_template
    from . import data_aws_ecrpublic_authorization_token as data_aws_ecrpublic_authorization_token
    from . import data_aws_ecrpublic_images as data_aws_ecrpublic_images
    from . import data_aws_ecs_cluster as data_aws_ecs_cluster
    from . import data_aws_ecs_clusters as data_aws_ecs_clusters
    from . import data_aws_ecs_container_definition as data_aws_ecs_container_definition
    from . import data_aws_ecs_service as data_aws_ecs_service
    from . import data_aws_ecs_task_definition as data_aws_ecs_task_definition
    from . import data_aws_ecs_task_execution as data_aws_ecs_task_execution
    from . import data_aws_efs_access_point as data_aws_efs_access_point
    from . import data_aws_efs_access_points as data_aws_efs_access_points
    from . import data_aws_efs_file_system as data_aws_efs_file_system
    from . import data_aws_efs_mount_target as data_aws_efs_mount_target
    from . import data_aws_eip as data_aws_eip
    from . import data_aws_eips as data_aws_eips
    from . import data_aws_eks_access_entry as data_aws_eks_access_entry
    from . import data_aws_eks_access_policies as data_aws_eks_access_policies
    from . import data_aws_eks_addon as data_aws_eks_addon
    from . import data_aws_eks_addon_version as data_aws_eks_addon_version
    from . import data_aws_eks_cluster as data_aws_eks_cluster
    from . import data_aws_eks_cluster_auth as data_aws_eks_cluster_auth
    from . import data_aws_eks_cluster_versions as data_aws_eks_cluster_versions
    from . import data_aws_eks_clusters as data_aws_eks_clusters
    from . import data_aws_eks_node_group as data_aws_eks_node_group
    from . import data_aws_eks_node_groups as data_aws_eks_node_groups
    from . import data_aws_elastic_beanstalk_application as data_aws_elastic_beanstalk_application
    from . import data_aws_elastic_beanstalk_hosted_zone as data_aws_elastic_beanstalk_hosted_zone
    from . import data_aws_elastic_beanstalk_solution_stack as data_aws_elastic_beanstalk_solution_stack
    from . import data_aws_elasticache_cluster as data_aws_elasticache_cluster
    from . import data_aws_elasticache_replication_group as data_aws_elasticache_replication_group
    from . import data_aws_elasticache_reserved_cache_node_offering as data_aws_elasticache_reserved_cache_node_offering
    from . import data_aws_elasticache_serverless_cache as data_aws_elasticache_serverless_cache
    from . import data_aws_elasticache_service_update_actions as data_aws_elasticache_service_update_actions
    from . import data_aws_elasticache_service_updates as data_aws_elasticache_service_updates
    from . import data_aws_elasticache_subnet_group as data_aws_elasticache_subnet_group
    from . import data_aws_elasticache_user as data_aws_elasticache_user
    from . import data_aws_elasticsearch_domain as data_aws_elasticsearch_domain
    from . import data_aws_elb as data_aws_elb
    from . import data_aws_elb_hosted_zone_id as data_aws_elb_hosted_zone_id
    from . import data_aws_elb_service_account as data_aws_elb_service_account
    from . import data_aws_emr_release_labels as data_aws_emr_release_labels
    from . import data_aws_emr_supported_instance_types as data_aws_emr_supported_instance_types
    from . import data_aws_emrcontainers_virtual_cluster as data_aws_emrcontainers_virtual_cluster
    from . import data_aws_fis_experiment_templates as data_aws_fis_experiment_templates
    from . import data_aws_fsx_ontap_file_system as data_aws_fsx_ontap_file_system
    from . import data_aws_fsx_ontap_storage_virtual_machine as data_aws_fsx_ontap_storage_virtual_machine
    from . import data_aws_fsx_ontap_storage_virtual_machines as data_aws_fsx_ontap_storage_virtual_machines
    from . import data_aws_fsx_openzfs_snapshot as data_aws_fsx_openzfs_snapshot
    from . import data_aws_fsx_windows_file_system as data_aws_fsx_windows_file_system
    from . import data_aws_globalaccelerator_accelerator as data_aws_globalaccelerator_accelerator
    from . import data_aws_globalaccelerator_custom_routing_accelerator as data_aws_globalaccelerator_custom_routing_accelerator
    from . import data_aws_glue_catalog as data_aws_glue_catalog
    from . import data_aws_glue_catalog_table as data_aws_glue_catalog_table
    from . import data_aws_glue_connection as data_aws_glue_connection
    from . import data_aws_glue_data_catalog_encryption_settings as data_aws_glue_data_catalog_encryption_settings
    from . import data_aws_glue_registry as data_aws_glue_registry
    from . import data_aws_glue_script as data_aws_glue_script
    from . import data_aws_grafana_workspace as data_aws_grafana_workspace
    from . import data_aws_guardduty_detector as data_aws_guardduty_detector
    from . import data_aws_guardduty_finding_ids as data_aws_guardduty_finding_ids
    from . import data_aws_iam_access_keys as data_aws_iam_access_keys
    from . import data_aws_iam_account_alias as data_aws_iam_account_alias
    from . import data_aws_iam_group as data_aws_iam_group
    from . import data_aws_iam_instance_profile as data_aws_iam_instance_profile
    from . import data_aws_iam_instance_profiles as data_aws_iam_instance_profiles
    from . import data_aws_iam_openid_connect_provider as data_aws_iam_openid_connect_provider
    from . import data_aws_iam_outbound_web_identity_federation as data_aws_iam_outbound_web_identity_federation
    from . import data_aws_iam_policy as data_aws_iam_policy
    from . import data_aws_iam_policy_document as data_aws_iam_policy_document
    from . import data_aws_iam_principal_policy_simulation as data_aws_iam_principal_policy_simulation
    from . import data_aws_iam_role as data_aws_iam_role
    from . import data_aws_iam_role_policies as data_aws_iam_role_policies
    from . import data_aws_iam_role_policy_attachments as data_aws_iam_role_policy_attachments
    from . import data_aws_iam_roles as data_aws_iam_roles
    from . import data_aws_iam_saml_provider as data_aws_iam_saml_provider
    from . import data_aws_iam_server_certificate as data_aws_iam_server_certificate
    from . import data_aws_iam_session_context as data_aws_iam_session_context
    from . import data_aws_iam_user as data_aws_iam_user
    from . import data_aws_iam_user_ssh_key as data_aws_iam_user_ssh_key
    from . import data_aws_iam_users as data_aws_iam_users
    from . import data_aws_identitystore_group as data_aws_identitystore_group
    from . import data_aws_identitystore_group_memberships as data_aws_identitystore_group_memberships
    from . import data_aws_identitystore_groups as data_aws_identitystore_groups
    from . import data_aws_identitystore_user as data_aws_identitystore_user
    from . import data_aws_identitystore_users as data_aws_identitystore_users
    from . import data_aws_imagebuilder_component as data_aws_imagebuilder_component
    from . import data_aws_imagebuilder_components as data_aws_imagebuilder_components
    from . import data_aws_imagebuilder_container_recipe as data_aws_imagebuilder_container_recipe
    from . import data_aws_imagebuilder_container_recipes as data_aws_imagebuilder_container_recipes
    from . import data_aws_imagebuilder_distribution_configuration as data_aws_imagebuilder_distribution_configuration
    from . import data_aws_imagebuilder_distribution_configurations as data_aws_imagebuilder_distribution_configurations
    from . import data_aws_imagebuilder_image as data_aws_imagebuilder_image
    from . import data_aws_imagebuilder_image_pipeline as data_aws_imagebuilder_image_pipeline
    from . import data_aws_imagebuilder_image_pipelines as data_aws_imagebuilder_image_pipelines
    from . import data_aws_imagebuilder_image_recipe as data_aws_imagebuilder_image_recipe
    from . import data_aws_imagebuilder_image_recipes as data_aws_imagebuilder_image_recipes
    from . import data_aws_imagebuilder_infrastructure_configuration as data_aws_imagebuilder_infrastructure_configuration
    from . import data_aws_imagebuilder_infrastructure_configurations as data_aws_imagebuilder_infrastructure_configurations
    from . import data_aws_inspector_rules_packages as data_aws_inspector_rules_packages
    from . import data_aws_instance as data_aws_instance
    from . import data_aws_instances as data_aws_instances
    from . import data_aws_internet_gateway as data_aws_internet_gateway
    from . import data_aws_iot_endpoint as data_aws_iot_endpoint
    from . import data_aws_iot_registration_code as data_aws_iot_registration_code
    from . import data_aws_ip_ranges as data_aws_ip_ranges
    from . import data_aws_ivs_stream_key as data_aws_ivs_stream_key
    from . import data_aws_kendra_experience as data_aws_kendra_experience
    from . import data_aws_kendra_faq as data_aws_kendra_faq
    from . import data_aws_kendra_index as data_aws_kendra_index
    from . import data_aws_kendra_query_suggestions_block_list as data_aws_kendra_query_suggestions_block_list
    from . import data_aws_kendra_thesaurus as data_aws_kendra_thesaurus
    from . import data_aws_key_pair as data_aws_key_pair
    from . import data_aws_kinesis_firehose_delivery_stream as data_aws_kinesis_firehose_delivery_stream
    from . import data_aws_kinesis_stream as data_aws_kinesis_stream
    from . import data_aws_kinesis_stream_consumer as data_aws_kinesis_stream_consumer
    from . import data_aws_kms_alias as data_aws_kms_alias
    from . import data_aws_kms_ciphertext as data_aws_kms_ciphertext
    from . import data_aws_kms_custom_key_store as data_aws_kms_custom_key_store
    from . import data_aws_kms_key as data_aws_kms_key
    from . import data_aws_kms_public_key as data_aws_kms_public_key
    from . import data_aws_kms_secret as data_aws_kms_secret
    from . import data_aws_kms_secrets as data_aws_kms_secrets
    from . import data_aws_lakeformation_data_lake_settings as data_aws_lakeformation_data_lake_settings
    from . import data_aws_lakeformation_permissions as data_aws_lakeformation_permissions
    from . import data_aws_lakeformation_resource as data_aws_lakeformation_resource
    from . import data_aws_lambda_alias as data_aws_lambda_alias
    from . import data_aws_lambda_code_signing_config as data_aws_lambda_code_signing_config
    from . import data_aws_lambda_function as data_aws_lambda_function
    from . import data_aws_lambda_function_url as data_aws_lambda_function_url
    from . import data_aws_lambda_functions as data_aws_lambda_functions
    from . import data_aws_lambda_invocation as data_aws_lambda_invocation
    from . import data_aws_lambda_layer_version as data_aws_lambda_layer_version
    from . import data_aws_lambdamicrovms_image_version as data_aws_lambdamicrovms_image_version
    from . import data_aws_lambdaweb_function as data_aws_lambdaweb_function
    from . import data_aws_lambdaweb_function_endpoint as data_aws_lambdaweb_function_endpoint
    from . import data_aws_launch_configuration as data_aws_launch_configuration
    from . import data_aws_launch_template as data_aws_launch_template
    from . import data_aws_lb as data_aws_lb
    from . import data_aws_lb_hosted_zone_id as data_aws_lb_hosted_zone_id
    from . import data_aws_lb_listener as data_aws_lb_listener
    from . import data_aws_lb_listener_rule as data_aws_lb_listener_rule
    from . import data_aws_lb_target_group as data_aws_lb_target_group
    from . import data_aws_lb_trust_store as data_aws_lb_trust_store
    from . import data_aws_lbs as data_aws_lbs
    from . import data_aws_lex_bot as data_aws_lex_bot
    from . import data_aws_lex_bot_alias as data_aws_lex_bot_alias
    from . import data_aws_lex_intent as data_aws_lex_intent
    from . import data_aws_lex_slot_type as data_aws_lex_slot_type
    from . import data_aws_licensemanager_grants as data_aws_licensemanager_grants
    from . import data_aws_licensemanager_received_license as data_aws_licensemanager_received_license
    from . import data_aws_licensemanager_received_licenses as data_aws_licensemanager_received_licenses
    from . import data_aws_location_geofence_collection as data_aws_location_geofence_collection
    from . import data_aws_location_map as data_aws_location_map
    from . import data_aws_location_place_index as data_aws_location_place_index
    from . import data_aws_location_route_calculator as data_aws_location_route_calculator
    from . import data_aws_location_tracker as data_aws_location_tracker
    from . import data_aws_location_tracker_association as data_aws_location_tracker_association
    from . import data_aws_location_tracker_associations as data_aws_location_tracker_associations
    from . import data_aws_media_convert_queue as data_aws_media_convert_queue
    from . import data_aws_medialive_input as data_aws_medialive_input
    from . import data_aws_memorydb_acl as data_aws_memorydb_acl
    from . import data_aws_memorydb_cluster as data_aws_memorydb_cluster
    from . import data_aws_memorydb_parameter_group as data_aws_memorydb_parameter_group
    from . import data_aws_memorydb_snapshot as data_aws_memorydb_snapshot
    from . import data_aws_memorydb_subnet_group as data_aws_memorydb_subnet_group
    from . import data_aws_memorydb_user as data_aws_memorydb_user
    from . import data_aws_mq_broker as data_aws_mq_broker
    from . import data_aws_mq_broker_engine_types as data_aws_mq_broker_engine_types
    from . import data_aws_mq_broker_instance_type_offerings as data_aws_mq_broker_instance_type_offerings
    from . import data_aws_msk_bootstrap_brokers as data_aws_msk_bootstrap_brokers
    from . import data_aws_msk_broker_nodes as data_aws_msk_broker_nodes
    from . import data_aws_msk_cluster as data_aws_msk_cluster
    from . import data_aws_msk_configuration as data_aws_msk_configuration
    from . import data_aws_msk_kafka_version as data_aws_msk_kafka_version
    from . import data_aws_msk_topic as data_aws_msk_topic
    from . import data_aws_msk_vpc_connection as data_aws_msk_vpc_connection
    from . import data_aws_mskconnect_connector as data_aws_mskconnect_connector
    from . import data_aws_mskconnect_custom_plugin as data_aws_mskconnect_custom_plugin
    from . import data_aws_mskconnect_worker_configuration as data_aws_mskconnect_worker_configuration
    from . import data_aws_nat_gateway as data_aws_nat_gateway
    from . import data_aws_nat_gateways as data_aws_nat_gateways
    from . import data_aws_neptune_engine_version as data_aws_neptune_engine_version
    from . import data_aws_neptune_orderable_db_instance as data_aws_neptune_orderable_db_instance
    from . import data_aws_network_acls as data_aws_network_acls
    from . import data_aws_network_interface as data_aws_network_interface
    from . import data_aws_network_interfaces as data_aws_network_interfaces
    from . import data_aws_networkfirewall_firewall as data_aws_networkfirewall_firewall
    from . import data_aws_networkfirewall_firewall_policy as data_aws_networkfirewall_firewall_policy
    from . import data_aws_networkfirewall_resource_policy as data_aws_networkfirewall_resource_policy
    from . import data_aws_networkmanager_connection as data_aws_networkmanager_connection
    from . import data_aws_networkmanager_connections as data_aws_networkmanager_connections
    from . import data_aws_networkmanager_core_network as data_aws_networkmanager_core_network
    from . import data_aws_networkmanager_core_network_policy_document as data_aws_networkmanager_core_network_policy_document
    from . import data_aws_networkmanager_device as data_aws_networkmanager_device
    from . import data_aws_networkmanager_devices as data_aws_networkmanager_devices
    from . import data_aws_networkmanager_global_network as data_aws_networkmanager_global_network
    from . import data_aws_networkmanager_global_networks as data_aws_networkmanager_global_networks
    from . import data_aws_networkmanager_link as data_aws_networkmanager_link
    from . import data_aws_networkmanager_links as data_aws_networkmanager_links
    from . import data_aws_networkmanager_site as data_aws_networkmanager_site
    from . import data_aws_networkmanager_sites as data_aws_networkmanager_sites
    from . import data_aws_oam_link as data_aws_oam_link
    from . import data_aws_oam_links as data_aws_oam_links
    from . import data_aws_oam_sink as data_aws_oam_sink
    from . import data_aws_oam_sinks as data_aws_oam_sinks
    from . import data_aws_observabilityadmin_dataset_integration as data_aws_observabilityadmin_dataset_integration
    from . import data_aws_odb_autonomous_database as data_aws_odb_autonomous_database
    from . import data_aws_odb_cloud_autonomous_vm_cluster as data_aws_odb_cloud_autonomous_vm_cluster
    from . import data_aws_odb_cloud_autonomous_vm_clusters as data_aws_odb_cloud_autonomous_vm_clusters
    from . import data_aws_odb_cloud_exadata_infrastructure as data_aws_odb_cloud_exadata_infrastructure
    from . import data_aws_odb_cloud_exadata_infrastructures as data_aws_odb_cloud_exadata_infrastructures
    from . import data_aws_odb_cloud_vm_cluster as data_aws_odb_cloud_vm_cluster
    from . import data_aws_odb_cloud_vm_clusters as data_aws_odb_cloud_vm_clusters
    from . import data_aws_odb_db_node as data_aws_odb_db_node
    from . import data_aws_odb_db_nodes as data_aws_odb_db_nodes
    from . import data_aws_odb_db_server as data_aws_odb_db_server
    from . import data_aws_odb_db_servers as data_aws_odb_db_servers
    from . import data_aws_odb_db_system_shapes as data_aws_odb_db_system_shapes
    from . import data_aws_odb_gi_versions as data_aws_odb_gi_versions
    from . import data_aws_odb_iam_role_association as data_aws_odb_iam_role_association
    from . import data_aws_odb_network as data_aws_odb_network
    from . import data_aws_odb_network_peering_connection as data_aws_odb_network_peering_connection
    from . import data_aws_odb_network_peering_connections as data_aws_odb_network_peering_connections
    from . import data_aws_odb_networks as data_aws_odb_networks
    from . import data_aws_opensearch_domain as data_aws_opensearch_domain
    from . import data_aws_opensearchserverless_access_policy as data_aws_opensearchserverless_access_policy
    from . import data_aws_opensearchserverless_collection as data_aws_opensearchserverless_collection
    from . import data_aws_opensearchserverless_collection_group as data_aws_opensearchserverless_collection_group
    from . import data_aws_opensearchserverless_collection_groups as data_aws_opensearchserverless_collection_groups
    from . import data_aws_opensearchserverless_lifecycle_policy as data_aws_opensearchserverless_lifecycle_policy
    from . import data_aws_opensearchserverless_security_config as data_aws_opensearchserverless_security_config
    from . import data_aws_opensearchserverless_security_policy as data_aws_opensearchserverless_security_policy
    from . import data_aws_opensearchserverless_vpc_endpoint as data_aws_opensearchserverless_vpc_endpoint
    from . import data_aws_organizations_account as data_aws_organizations_account
    from . import data_aws_organizations_delegated_administrators as data_aws_organizations_delegated_administrators
    from . import data_aws_organizations_delegated_services as data_aws_organizations_delegated_services
    from . import data_aws_organizations_entity_path as data_aws_organizations_entity_path
    from . import data_aws_organizations_organization as data_aws_organizations_organization
    from . import data_aws_organizations_organizational_unit as data_aws_organizations_organizational_unit
    from . import data_aws_organizations_organizational_unit_child_accounts as data_aws_organizations_organizational_unit_child_accounts
    from . import data_aws_organizations_organizational_unit_descendant_accounts as data_aws_organizations_organizational_unit_descendant_accounts
    from . import data_aws_organizations_organizational_unit_descendant_organizational_units as data_aws_organizations_organizational_unit_descendant_organizational_units
    from . import data_aws_organizations_organizational_units as data_aws_organizations_organizational_units
    from . import data_aws_organizations_policies as data_aws_organizations_policies
    from . import data_aws_organizations_policies_for_target as data_aws_organizations_policies_for_target
    from . import data_aws_organizations_policy as data_aws_organizations_policy
    from . import data_aws_organizations_resource_tags as data_aws_organizations_resource_tags
    from . import data_aws_outposts_asset as data_aws_outposts_asset
    from . import data_aws_outposts_assets as data_aws_outposts_assets
    from . import data_aws_outposts_outpost as data_aws_outposts_outpost
    from . import data_aws_outposts_outpost_instance_type as data_aws_outposts_outpost_instance_type
    from . import data_aws_outposts_outpost_instance_types as data_aws_outposts_outpost_instance_types
    from . import data_aws_outposts_outposts as data_aws_outposts_outposts
    from . import data_aws_outposts_site as data_aws_outposts_site
    from . import data_aws_outposts_sites as data_aws_outposts_sites
    from . import data_aws_partition as data_aws_partition
    from . import data_aws_polly_voices as data_aws_polly_voices
    from . import data_aws_prefix_list as data_aws_prefix_list
    from . import data_aws_pricing_product as data_aws_pricing_product
    from . import data_aws_prometheus_default_scraper_configuration as data_aws_prometheus_default_scraper_configuration
    from . import data_aws_prometheus_workspace as data_aws_prometheus_workspace
    from . import data_aws_prometheus_workspaces as data_aws_prometheus_workspaces
    from . import data_aws_qldb_ledger as data_aws_qldb_ledger
    from . import data_aws_quicksight_analysis as data_aws_quicksight_analysis
    from . import data_aws_quicksight_data_set as data_aws_quicksight_data_set
    from . import data_aws_quicksight_group as data_aws_quicksight_group
    from . import data_aws_quicksight_theme as data_aws_quicksight_theme
    from . import data_aws_quicksight_user as data_aws_quicksight_user
    from . import data_aws_ram_resource_share as data_aws_ram_resource_share
    from . import data_aws_rds_certificate as data_aws_rds_certificate
    from . import data_aws_rds_cluster as data_aws_rds_cluster
    from . import data_aws_rds_cluster_parameter_group as data_aws_rds_cluster_parameter_group
    from . import data_aws_rds_clusters as data_aws_rds_clusters
    from . import data_aws_rds_engine_version as data_aws_rds_engine_version
    from . import data_aws_rds_events as data_aws_rds_events
    from . import data_aws_rds_global_cluster as data_aws_rds_global_cluster
    from . import data_aws_rds_orderable_db_instance as data_aws_rds_orderable_db_instance
    from . import data_aws_rds_reserved_instance_offering as data_aws_rds_reserved_instance_offering
    from . import data_aws_rds_snapshots as data_aws_rds_snapshots
    from . import data_aws_redshift_cluster as data_aws_redshift_cluster
    from . import data_aws_redshift_cluster_credentials as data_aws_redshift_cluster_credentials
    from . import data_aws_redshift_data_shares as data_aws_redshift_data_shares
    from . import data_aws_redshift_orderable_cluster as data_aws_redshift_orderable_cluster
    from . import data_aws_redshift_producer_data_shares as data_aws_redshift_producer_data_shares
    from . import data_aws_redshift_subnet_group as data_aws_redshift_subnet_group
    from . import data_aws_redshiftserverless_credentials as data_aws_redshiftserverless_credentials
    from . import data_aws_redshiftserverless_namespace as data_aws_redshiftserverless_namespace
    from . import data_aws_redshiftserverless_workgroup as data_aws_redshiftserverless_workgroup
    from . import data_aws_region as data_aws_region
    from . import data_aws_regions as data_aws_regions
    from . import data_aws_resiliencehubv2_policy as data_aws_resiliencehubv2_policy
    from . import data_aws_resiliencehubv2_service as data_aws_resiliencehubv2_service
    from . import data_aws_resiliencehubv2_system as data_aws_resiliencehubv2_system
    from . import data_aws_resourceexplorer2_search as data_aws_resourceexplorer2_search
    from . import data_aws_resourcegroupstaggingapi_required_tags as data_aws_resourcegroupstaggingapi_required_tags
    from . import data_aws_resourcegroupstaggingapi_resources as data_aws_resourcegroupstaggingapi_resources
    from . import data_aws_route as data_aws_route
    from . import data_aws_route_table as data_aws_route_table
    from . import data_aws_route_tables as data_aws_route_tables
    from . import data_aws_route53_delegation_set as data_aws_route53_delegation_set
    from . import data_aws_route53_profiles_profile as data_aws_route53_profiles_profile
    from . import data_aws_route53_profiles_profiles as data_aws_route53_profiles_profiles
    from . import data_aws_route53_records as data_aws_route53_records
    from . import data_aws_route53_resolver_endpoint as data_aws_route53_resolver_endpoint
    from . import data_aws_route53_resolver_firewall_config as data_aws_route53_resolver_firewall_config
    from . import data_aws_route53_resolver_firewall_domain_list as data_aws_route53_resolver_firewall_domain_list
    from . import data_aws_route53_resolver_firewall_rule_group as data_aws_route53_resolver_firewall_rule_group
    from . import data_aws_route53_resolver_firewall_rule_group_association as data_aws_route53_resolver_firewall_rule_group_association
    from . import data_aws_route53_resolver_firewall_rules as data_aws_route53_resolver_firewall_rules
    from . import data_aws_route53_resolver_query_log_config as data_aws_route53_resolver_query_log_config
    from . import data_aws_route53_resolver_rule as data_aws_route53_resolver_rule
    from . import data_aws_route53_resolver_rules as data_aws_route53_resolver_rules
    from . import data_aws_route53_traffic_policy_document as data_aws_route53_traffic_policy_document
    from . import data_aws_route53_zone as data_aws_route53_zone
    from . import data_aws_route53_zones as data_aws_route53_zones
    from . import data_aws_s3_access_point as data_aws_s3_access_point
    from . import data_aws_s3_account_public_access_block as data_aws_s3_account_public_access_block
    from . import data_aws_s3_bucket as data_aws_s3_bucket
    from . import data_aws_s3_bucket_notification as data_aws_s3_bucket_notification
    from . import data_aws_s3_bucket_object as data_aws_s3_bucket_object
    from . import data_aws_s3_bucket_object_lock_configuration as data_aws_s3_bucket_object_lock_configuration
    from . import data_aws_s3_bucket_objects as data_aws_s3_bucket_objects
    from . import data_aws_s3_bucket_policy as data_aws_s3_bucket_policy
    from . import data_aws_s3_bucket_replication_configuration as data_aws_s3_bucket_replication_configuration
    from . import data_aws_s3_buckets as data_aws_s3_buckets
    from . import data_aws_s3_control_access_points as data_aws_s3_control_access_points
    from . import data_aws_s3_control_multi_region_access_point as data_aws_s3_control_multi_region_access_point
    from . import data_aws_s3_control_multi_region_access_points as data_aws_s3_control_multi_region_access_points
    from . import data_aws_s3_directory_buckets as data_aws_s3_directory_buckets
    from . import data_aws_s3_files_access_point as data_aws_s3_files_access_point
    from . import data_aws_s3_files_file_system as data_aws_s3_files_file_system
    from . import data_aws_s3_files_file_systems as data_aws_s3_files_file_systems
    from . import data_aws_s3_files_mount_target as data_aws_s3_files_mount_target
    from . import data_aws_s3_object as data_aws_s3_object
    from . import data_aws_s3_objects as data_aws_s3_objects
    from . import data_aws_sagemaker_hub_content as data_aws_sagemaker_hub_content
    from . import data_aws_sagemaker_prebuilt_ecr_image as data_aws_sagemaker_prebuilt_ecr_image
    from . import data_aws_savingsplans_offerings as data_aws_savingsplans_offerings
    from . import data_aws_savingsplans_savings_plan as data_aws_savingsplans_savings_plan
    from . import data_aws_secretsmanager_random_password as data_aws_secretsmanager_random_password
    from . import data_aws_secretsmanager_secret as data_aws_secretsmanager_secret
    from . import data_aws_secretsmanager_secret_rotation as data_aws_secretsmanager_secret_rotation
    from . import data_aws_secretsmanager_secret_version as data_aws_secretsmanager_secret_version
    from . import data_aws_secretsmanager_secret_versions as data_aws_secretsmanager_secret_versions
    from . import data_aws_secretsmanager_secrets as data_aws_secretsmanager_secrets
    from . import data_aws_security_group as data_aws_security_group
    from . import data_aws_security_groups as data_aws_security_groups
    from . import data_aws_securityhub_enabled_standards as data_aws_securityhub_enabled_standards
    from . import data_aws_securityhub_security_controls as data_aws_securityhub_security_controls
    from . import data_aws_securityhub_standards_control_associations as data_aws_securityhub_standards_control_associations
    from . import data_aws_serverlessapplicationrepository_application as data_aws_serverlessapplicationrepository_application
    from . import data_aws_service as data_aws_service
    from . import data_aws_service_discovery_dns_namespace as data_aws_service_discovery_dns_namespace
    from . import data_aws_service_discovery_http_namespace as data_aws_service_discovery_http_namespace
    from . import data_aws_service_discovery_service as data_aws_service_discovery_service
    from . import data_aws_service_principal as data_aws_service_principal
    from . import data_aws_servicecatalog_constraint as data_aws_servicecatalog_constraint
    from . import data_aws_servicecatalog_launch_paths as data_aws_servicecatalog_launch_paths
    from . import data_aws_servicecatalog_portfolio as data_aws_servicecatalog_portfolio
    from . import data_aws_servicecatalog_portfolio_constraints as data_aws_servicecatalog_portfolio_constraints
    from . import data_aws_servicecatalog_product as data_aws_servicecatalog_product
    from . import data_aws_servicecatalog_provisioning_artifacts as data_aws_servicecatalog_provisioning_artifacts
    from . import data_aws_servicecatalogappregistry_application as data_aws_servicecatalogappregistry_application
    from . import data_aws_servicecatalogappregistry_attribute_group as data_aws_servicecatalogappregistry_attribute_group
    from . import data_aws_servicecatalogappregistry_attribute_group_associations as data_aws_servicecatalogappregistry_attribute_group_associations
    from . import data_aws_servicequotas_service as data_aws_servicequotas_service
    from . import data_aws_servicequotas_service_quota as data_aws_servicequotas_service_quota
    from . import data_aws_servicequotas_templates as data_aws_servicequotas_templates
    from . import data_aws_ses_active_receipt_rule_set as data_aws_ses_active_receipt_rule_set
    from . import data_aws_ses_domain_identity as data_aws_ses_domain_identity
    from . import data_aws_ses_email_identity as data_aws_ses_email_identity
    from . import data_aws_sesv2_configuration_set as data_aws_sesv2_configuration_set
    from . import data_aws_sesv2_dedicated_ip_pool as data_aws_sesv2_dedicated_ip_pool
    from . import data_aws_sesv2_email_identity as data_aws_sesv2_email_identity
    from . import data_aws_sesv2_email_identity_mail_from_attributes as data_aws_sesv2_email_identity_mail_from_attributes
    from . import data_aws_sfn_activity as data_aws_sfn_activity
    from . import data_aws_sfn_alias as data_aws_sfn_alias
    from . import data_aws_sfn_state_machine as data_aws_sfn_state_machine
    from . import data_aws_sfn_state_machine_versions as data_aws_sfn_state_machine_versions
    from . import data_aws_shield_protection as data_aws_shield_protection
    from . import data_aws_signer_signing_job as data_aws_signer_signing_job
    from . import data_aws_signer_signing_profile as data_aws_signer_signing_profile
    from . import data_aws_sns_topic as data_aws_sns_topic
    from . import data_aws_spot_datafeed_subscription as data_aws_spot_datafeed_subscription
    from . import data_aws_sqs_queue as data_aws_sqs_queue
    from . import data_aws_sqs_queues as data_aws_sqs_queues
    from . import data_aws_ssm_document as data_aws_ssm_document
    from . import data_aws_ssm_instances as data_aws_ssm_instances
    from . import data_aws_ssm_maintenance_windows as data_aws_ssm_maintenance_windows
    from . import data_aws_ssm_parameter as data_aws_ssm_parameter
    from . import data_aws_ssm_parameters_by_path as data_aws_ssm_parameters_by_path
    from . import data_aws_ssm_patch_baseline as data_aws_ssm_patch_baseline
    from . import data_aws_ssm_patch_baselines as data_aws_ssm_patch_baselines
    from . import data_aws_ssmcontacts_contact as data_aws_ssmcontacts_contact
    from . import data_aws_ssmcontacts_contact_channel as data_aws_ssmcontacts_contact_channel
    from . import data_aws_ssmcontacts_plan as data_aws_ssmcontacts_plan
    from . import data_aws_ssmcontacts_rotation as data_aws_ssmcontacts_rotation
    from . import data_aws_ssmincidents_replication_set as data_aws_ssmincidents_replication_set
    from . import data_aws_ssmincidents_response_plan as data_aws_ssmincidents_response_plan
    from . import data_aws_ssoadmin_application as data_aws_ssoadmin_application
    from . import data_aws_ssoadmin_application_assignments as data_aws_ssoadmin_application_assignments
    from . import data_aws_ssoadmin_application_providers as data_aws_ssoadmin_application_providers
    from . import data_aws_ssoadmin_instances as data_aws_ssoadmin_instances
    from . import data_aws_ssoadmin_permission_set as data_aws_ssoadmin_permission_set
    from . import data_aws_ssoadmin_permission_sets as data_aws_ssoadmin_permission_sets
    from . import data_aws_ssoadmin_principal_application_assignments as data_aws_ssoadmin_principal_application_assignments
    from . import data_aws_storagegateway_local_disk as data_aws_storagegateway_local_disk
    from . import data_aws_subnet as data_aws_subnet
    from . import data_aws_subnets as data_aws_subnets
    from . import data_aws_synthetics_runtime_version as data_aws_synthetics_runtime_version
    from . import data_aws_synthetics_runtime_versions as data_aws_synthetics_runtime_versions
    from . import data_aws_timestreaminfluxdb_db_backups as data_aws_timestreaminfluxdb_db_backups
    from . import data_aws_timestreamwrite_database as data_aws_timestreamwrite_database
    from . import data_aws_timestreamwrite_table as data_aws_timestreamwrite_table
    from . import data_aws_transfer_connector as data_aws_transfer_connector
    from . import data_aws_transfer_server as data_aws_transfer_server
    from . import data_aws_uxc_services as data_aws_uxc_services
    from . import data_aws_verifiedpermissions_policy_store as data_aws_verifiedpermissions_policy_store
    from . import data_aws_vpc as data_aws_vpc
    from . import data_aws_vpc_dhcp_options as data_aws_vpc_dhcp_options
    from . import data_aws_vpc_endpoint as data_aws_vpc_endpoint
    from . import data_aws_vpc_endpoint_associations as data_aws_vpc_endpoint_associations
    from . import data_aws_vpc_endpoint_service as data_aws_vpc_endpoint_service
    from . import data_aws_vpc_ipam as data_aws_vpc_ipam
    from . import data_aws_vpc_ipam_pool as data_aws_vpc_ipam_pool
    from . import data_aws_vpc_ipam_pool_cidrs as data_aws_vpc_ipam_pool_cidrs
    from . import data_aws_vpc_ipam_pools as data_aws_vpc_ipam_pools
    from . import data_aws_vpc_ipam_preview_next_cidr as data_aws_vpc_ipam_preview_next_cidr
    from . import data_aws_vpc_ipams as data_aws_vpc_ipams
    from . import data_aws_vpc_peering_connection as data_aws_vpc_peering_connection
    from . import data_aws_vpc_peering_connections as data_aws_vpc_peering_connections
    from . import data_aws_vpc_security_group_rule as data_aws_vpc_security_group_rule
    from . import data_aws_vpc_security_group_rules as data_aws_vpc_security_group_rules
    from . import data_aws_vpclattice_auth_policy as data_aws_vpclattice_auth_policy
    from . import data_aws_vpclattice_listener as data_aws_vpclattice_listener
    from . import data_aws_vpclattice_resource_policy as data_aws_vpclattice_resource_policy
    from . import data_aws_vpclattice_service as data_aws_vpclattice_service
    from . import data_aws_vpclattice_service_network as data_aws_vpclattice_service_network
    from . import data_aws_vpclattice_service_network_service_associations as data_aws_vpclattice_service_network_service_associations
    from . import data_aws_vpcs as data_aws_vpcs
    from . import data_aws_vpn_connection as data_aws_vpn_connection
    from . import data_aws_vpn_gateway as data_aws_vpn_gateway
    from . import data_aws_waf_ipset as data_aws_waf_ipset
    from . import data_aws_waf_rate_based_rule as data_aws_waf_rate_based_rule
    from . import data_aws_waf_rule as data_aws_waf_rule
    from . import data_aws_waf_subscribed_rule_group as data_aws_waf_subscribed_rule_group
    from . import data_aws_waf_web_acl as data_aws_waf_web_acl
    from . import data_aws_wafregional_ipset as data_aws_wafregional_ipset
    from . import data_aws_wafregional_rate_based_rule as data_aws_wafregional_rate_based_rule
    from . import data_aws_wafregional_rule as data_aws_wafregional_rule
    from . import data_aws_wafregional_subscribed_rule_group as data_aws_wafregional_subscribed_rule_group
    from . import data_aws_wafregional_web_acl as data_aws_wafregional_web_acl
    from . import data_aws_wafv2_ip_set as data_aws_wafv2_ip_set
    from . import data_aws_wafv2_managed_rule_group as data_aws_wafv2_managed_rule_group
    from . import data_aws_wafv2_regex_pattern_set as data_aws_wafv2_regex_pattern_set
    from . import data_aws_wafv2_rule_group as data_aws_wafv2_rule_group
    from . import data_aws_wafv2_web_acl as data_aws_wafv2_web_acl
    from . import data_aws_workspaces_bundle as data_aws_workspaces_bundle
    from . import data_aws_workspaces_directory as data_aws_workspaces_directory
    from . import data_aws_workspaces_image as data_aws_workspaces_image
    from . import data_aws_workspaces_workspace as data_aws_workspaces_workspace
    from . import dataexchange_data_set as dataexchange_data_set
    from . import dataexchange_event_action as dataexchange_event_action
    from . import dataexchange_revision as dataexchange_revision
    from . import dataexchange_revision_assets as dataexchange_revision_assets
    from . import datapipeline_pipeline as datapipeline_pipeline
    from . import datapipeline_pipeline_definition as datapipeline_pipeline_definition
    from . import datasync_agent as datasync_agent
    from . import datasync_location_azure_blob as datasync_location_azure_blob
    from . import datasync_location_efs as datasync_location_efs
    from . import datasync_location_fsx_lustre_file_system as datasync_location_fsx_lustre_file_system
    from . import datasync_location_fsx_ontap_file_system as datasync_location_fsx_ontap_file_system
    from . import datasync_location_fsx_openzfs_file_system as datasync_location_fsx_openzfs_file_system
    from . import datasync_location_fsx_windows_file_system as datasync_location_fsx_windows_file_system
    from . import datasync_location_hdfs as datasync_location_hdfs
    from . import datasync_location_nfs as datasync_location_nfs
    from . import datasync_location_object_storage as datasync_location_object_storage
    from . import datasync_location_s3 as datasync_location_s3
    from . import datasync_location_smb as datasync_location_smb
    from . import datasync_task as datasync_task
    from . import datazone_asset_type as datazone_asset_type
    from . import datazone_domain as datazone_domain
    from . import datazone_environment as datazone_environment
    from . import datazone_environment_blueprint_configuration as datazone_environment_blueprint_configuration
    from . import datazone_environment_profile as datazone_environment_profile
    from . import datazone_form_type as datazone_form_type
    from . import datazone_glossary as datazone_glossary
    from . import datazone_glossary_term as datazone_glossary_term
    from . import datazone_policy_grant as datazone_policy_grant
    from . import datazone_project as datazone_project
    from . import datazone_user_profile as datazone_user_profile
    from . import dax_cluster as dax_cluster
    from . import dax_parameter_group as dax_parameter_group
    from . import dax_subnet_group as dax_subnet_group
    from . import db_cluster_snapshot as db_cluster_snapshot
    from . import db_event_subscription as db_event_subscription
    from . import db_instance as db_instance
    from . import db_instance_automated_backups_replication as db_instance_automated_backups_replication
    from . import db_instance_role_association as db_instance_role_association
    from . import db_option_group as db_option_group
    from . import db_parameter_group as db_parameter_group
    from . import db_proxy as db_proxy
    from . import db_proxy_default_target_group as db_proxy_default_target_group
    from . import db_proxy_endpoint as db_proxy_endpoint
    from . import db_proxy_target as db_proxy_target
    from . import db_snapshot as db_snapshot
    from . import db_snapshot_copy as db_snapshot_copy
    from . import db_subnet_group as db_subnet_group
    from . import default_network_acl as default_network_acl
    from . import default_route_table as default_route_table
    from . import default_security_group as default_security_group
    from . import default_subnet as default_subnet
    from . import default_vpc as default_vpc
    from . import default_vpc_dhcp_options as default_vpc_dhcp_options
    from . import detective_graph as detective_graph
    from . import detective_invitation_accepter as detective_invitation_accepter
    from . import detective_member as detective_member
    from . import detective_organization_admin_account as detective_organization_admin_account
    from . import detective_organization_configuration as detective_organization_configuration
    from . import devicefarm_device_pool as devicefarm_device_pool
    from . import devicefarm_instance_profile as devicefarm_instance_profile
    from . import devicefarm_network_profile as devicefarm_network_profile
    from . import devicefarm_project as devicefarm_project
    from . import devicefarm_test_grid_project as devicefarm_test_grid_project
    from . import devicefarm_upload as devicefarm_upload
    from . import devopsagent_agent_space as devopsagent_agent_space
    from . import devopsagent_asset as devopsagent_asset
    from . import devopsagent_asset_file as devopsagent_asset_file
    from . import devopsguru_event_sources_config as devopsguru_event_sources_config
    from . import devopsguru_notification_channel as devopsguru_notification_channel
    from . import devopsguru_resource_collection as devopsguru_resource_collection
    from . import devopsguru_service_integration as devopsguru_service_integration
    from . import directory_service_conditional_forwarder as directory_service_conditional_forwarder
    from . import directory_service_directory as directory_service_directory
    from . import directory_service_directory_setting as directory_service_directory_setting
    from . import directory_service_ip_route as directory_service_ip_route
    from . import directory_service_ip_routes_exclusive as directory_service_ip_routes_exclusive
    from . import directory_service_log_subscription as directory_service_log_subscription
    from . import directory_service_radius_settings as directory_service_radius_settings
    from . import directory_service_region as directory_service_region
    from . import directory_service_shared_directory as directory_service_shared_directory
    from . import directory_service_shared_directory_accepter as directory_service_shared_directory_accepter
    from . import directory_service_trust as directory_service_trust
    from . import directoryservicedata_group as directoryservicedata_group
    from . import directoryservicedata_user as directoryservicedata_user
    from . import dlm_lifecycle_policy as dlm_lifecycle_policy
    from . import dms_certificate as dms_certificate
    from . import dms_data_provider as dms_data_provider
    from . import dms_endpoint as dms_endpoint
    from . import dms_event_subscription as dms_event_subscription
    from . import dms_instance_profile as dms_instance_profile
    from . import dms_migration_project as dms_migration_project
    from . import dms_replication_config as dms_replication_config
    from . import dms_replication_instance as dms_replication_instance
    from . import dms_replication_subnet_group as dms_replication_subnet_group
    from . import dms_replication_task as dms_replication_task
    from . import dms_s3_endpoint as dms_s3_endpoint
    from . import docdb_cluster as docdb_cluster
    from . import docdb_cluster_instance as docdb_cluster_instance
    from . import docdb_cluster_parameter_group as docdb_cluster_parameter_group
    from . import docdb_cluster_snapshot as docdb_cluster_snapshot
    from . import docdb_event_subscription as docdb_event_subscription
    from . import docdb_global_cluster as docdb_global_cluster
    from . import docdb_subnet_group as docdb_subnet_group
    from . import docdbelastic_cluster as docdbelastic_cluster
    from . import drs_replication_configuration_template as drs_replication_configuration_template
    from . import dsql_cluster as dsql_cluster
    from . import dsql_cluster_peering as dsql_cluster_peering
    from . import dsql_cluster_policy as dsql_cluster_policy
    from . import dsql_stream as dsql_stream
    from . import dx_bgp_peer as dx_bgp_peer
    from . import dx_connection as dx_connection
    from . import dx_connection_association as dx_connection_association
    from . import dx_connection_confirmation as dx_connection_confirmation
    from . import dx_gateway as dx_gateway
    from . import dx_gateway_association as dx_gateway_association
    from . import dx_gateway_association_proposal as dx_gateway_association_proposal
    from . import dx_hosted_connection as dx_hosted_connection
    from . import dx_hosted_private_virtual_interface as dx_hosted_private_virtual_interface
    from . import dx_hosted_private_virtual_interface_accepter as dx_hosted_private_virtual_interface_accepter
    from . import dx_hosted_public_virtual_interface as dx_hosted_public_virtual_interface
    from . import dx_hosted_public_virtual_interface_accepter as dx_hosted_public_virtual_interface_accepter
    from . import dx_hosted_transit_virtual_interface as dx_hosted_transit_virtual_interface
    from . import dx_hosted_transit_virtual_interface_accepter as dx_hosted_transit_virtual_interface_accepter
    from . import dx_lag as dx_lag
    from . import dx_macsec_key_association as dx_macsec_key_association
    from . import dx_private_virtual_interface as dx_private_virtual_interface
    from . import dx_public_virtual_interface as dx_public_virtual_interface
    from . import dx_transit_virtual_interface as dx_transit_virtual_interface
    from . import dynamodb_contributor_insights as dynamodb_contributor_insights
    from . import dynamodb_global_secondary_index as dynamodb_global_secondary_index
    from . import dynamodb_global_table as dynamodb_global_table
    from . import dynamodb_kinesis_streaming_destination as dynamodb_kinesis_streaming_destination
    from . import dynamodb_resource_policy as dynamodb_resource_policy
    from . import dynamodb_table as dynamodb_table
    from . import dynamodb_table_export as dynamodb_table_export
    from . import dynamodb_table_item as dynamodb_table_item
    from . import dynamodb_table_replica as dynamodb_table_replica
    from . import dynamodb_tag as dynamodb_tag
    from . import ebs_default_kms_key as ebs_default_kms_key
    from . import ebs_encryption_by_default as ebs_encryption_by_default
    from . import ebs_fast_snapshot_restore as ebs_fast_snapshot_restore
    from . import ebs_snapshot as ebs_snapshot
    from . import ebs_snapshot_block_public_access as ebs_snapshot_block_public_access
    from . import ebs_snapshot_copy as ebs_snapshot_copy
    from . import ebs_snapshot_import as ebs_snapshot_import
    from . import ebs_volume as ebs_volume
    from . import ebs_volume_copy as ebs_volume_copy
    from . import ec2_allowed_images_settings as ec2_allowed_images_settings
    from . import ec2_availability_zone_group as ec2_availability_zone_group
    from . import ec2_capacity_block_reservation as ec2_capacity_block_reservation
    from . import ec2_capacity_manager as ec2_capacity_manager
    from . import ec2_capacity_reservation as ec2_capacity_reservation
    from . import ec2_carrier_gateway as ec2_carrier_gateway
    from . import ec2_client_vpn_authorization_rule as ec2_client_vpn_authorization_rule
    from . import ec2_client_vpn_endpoint as ec2_client_vpn_endpoint
    from . import ec2_client_vpn_network_association as ec2_client_vpn_network_association
    from . import ec2_client_vpn_route as ec2_client_vpn_route
    from . import ec2_default_credit_specification as ec2_default_credit_specification
    from . import ec2_fleet as ec2_fleet
    from . import ec2_host as ec2_host
    from . import ec2_image_block_public_access as ec2_image_block_public_access
    from . import ec2_instance_connect_endpoint as ec2_instance_connect_endpoint
    from . import ec2_instance_metadata_defaults as ec2_instance_metadata_defaults
    from . import ec2_instance_state as ec2_instance_state
    from . import ec2_local_gateway_route as ec2_local_gateway_route
    from . import ec2_local_gateway_route_table as ec2_local_gateway_route_table
    from . import ec2_local_gateway_route_table_virtual_interface_group_association as ec2_local_gateway_route_table_virtual_interface_group_association
    from . import ec2_local_gateway_route_table_vpc_association as ec2_local_gateway_route_table_vpc_association
    from . import ec2_managed_prefix_list as ec2_managed_prefix_list
    from . import ec2_managed_prefix_list_entry as ec2_managed_prefix_list_entry
    from . import ec2_network_insights_access_scope as ec2_network_insights_access_scope
    from . import ec2_network_insights_analysis as ec2_network_insights_analysis
    from . import ec2_network_insights_path as ec2_network_insights_path
    from . import ec2_secondary_network as ec2_secondary_network
    from . import ec2_secondary_subnet as ec2_secondary_subnet
    from . import ec2_serial_console_access as ec2_serial_console_access
    from . import ec2_subnet_cidr_reservation as ec2_subnet_cidr_reservation
    from . import ec2_tag as ec2_tag
    from . import ec2_traffic_mirror_filter as ec2_traffic_mirror_filter
    from . import ec2_traffic_mirror_filter_rule as ec2_traffic_mirror_filter_rule
    from . import ec2_traffic_mirror_session as ec2_traffic_mirror_session
    from . import ec2_traffic_mirror_target as ec2_traffic_mirror_target
    from . import ec2_transit_gateway as ec2_transit_gateway
    from . import ec2_transit_gateway_connect as ec2_transit_gateway_connect
    from . import ec2_transit_gateway_connect_peer as ec2_transit_gateway_connect_peer
    from . import ec2_transit_gateway_default_route_table_association as ec2_transit_gateway_default_route_table_association
    from . import ec2_transit_gateway_default_route_table_propagation as ec2_transit_gateway_default_route_table_propagation
    from . import ec2_transit_gateway_metering_policy as ec2_transit_gateway_metering_policy
    from . import ec2_transit_gateway_metering_policy_entry as ec2_transit_gateway_metering_policy_entry
    from . import ec2_transit_gateway_multicast_domain as ec2_transit_gateway_multicast_domain
    from . import ec2_transit_gateway_multicast_domain_association as ec2_transit_gateway_multicast_domain_association
    from . import ec2_transit_gateway_multicast_group_member as ec2_transit_gateway_multicast_group_member
    from . import ec2_transit_gateway_multicast_group_source as ec2_transit_gateway_multicast_group_source
    from . import ec2_transit_gateway_peering_attachment as ec2_transit_gateway_peering_attachment
    from . import ec2_transit_gateway_peering_attachment_accepter as ec2_transit_gateway_peering_attachment_accepter
    from . import ec2_transit_gateway_policy_table as ec2_transit_gateway_policy_table
    from . import ec2_transit_gateway_policy_table_association as ec2_transit_gateway_policy_table_association
    from . import ec2_transit_gateway_policy_table_entry as ec2_transit_gateway_policy_table_entry
    from . import ec2_transit_gateway_prefix_list_reference as ec2_transit_gateway_prefix_list_reference
    from . import ec2_transit_gateway_route as ec2_transit_gateway_route
    from . import ec2_transit_gateway_route_table as ec2_transit_gateway_route_table
    from . import ec2_transit_gateway_route_table_association as ec2_transit_gateway_route_table_association
    from . import ec2_transit_gateway_route_table_propagation as ec2_transit_gateway_route_table_propagation
    from . import ec2_transit_gateway_vpc_attachment as ec2_transit_gateway_vpc_attachment
    from . import ec2_transit_gateway_vpc_attachment_accepter as ec2_transit_gateway_vpc_attachment_accepter
    from . import ecr_account_setting as ecr_account_setting
    from . import ecr_lifecycle_policy as ecr_lifecycle_policy
    from . import ecr_pull_through_cache_rule as ecr_pull_through_cache_rule
    from . import ecr_pull_time_update_exclusion as ecr_pull_time_update_exclusion
    from . import ecr_registry_policy as ecr_registry_policy
    from . import ecr_registry_scanning_configuration as ecr_registry_scanning_configuration
    from . import ecr_replication_configuration as ecr_replication_configuration
    from . import ecr_repository as ecr_repository
    from . import ecr_repository_creation_template as ecr_repository_creation_template
    from . import ecr_repository_policy as ecr_repository_policy
    from . import ecrpublic_repository as ecrpublic_repository
    from . import ecrpublic_repository_policy as ecrpublic_repository_policy
    from . import ecs_account_setting_default as ecs_account_setting_default
    from . import ecs_capacity_provider as ecs_capacity_provider
    from . import ecs_cluster as ecs_cluster
    from . import ecs_cluster_capacity_providers as ecs_cluster_capacity_providers
    from . import ecs_daemon as ecs_daemon
    from . import ecs_daemon_task_definition as ecs_daemon_task_definition
    from . import ecs_express_gateway_service as ecs_express_gateway_service
    from . import ecs_service as ecs_service
    from . import ecs_tag as ecs_tag
    from . import ecs_task_definition as ecs_task_definition
    from . import ecs_task_set as ecs_task_set
    from . import efs_access_point as efs_access_point
    from . import efs_backup_policy as efs_backup_policy
    from . import efs_file_system as efs_file_system
    from . import efs_file_system_policy as efs_file_system_policy
    from . import efs_mount_target as efs_mount_target
    from . import efs_replication_configuration as efs_replication_configuration
    from . import egress_only_internet_gateway as egress_only_internet_gateway
    from . import eip as eip
    from . import eip_association as eip_association
    from . import eip_domain_name as eip_domain_name
    from . import eks_access_entry as eks_access_entry
    from . import eks_access_policy_association as eks_access_policy_association
    from . import eks_addon as eks_addon
    from . import eks_capability as eks_capability
    from . import eks_cluster as eks_cluster
    from . import eks_fargate_profile as eks_fargate_profile
    from . import eks_identity_provider_config as eks_identity_provider_config
    from . import eks_node_group as eks_node_group
    from . import eks_pod_identity_association as eks_pod_identity_association
    from . import elastic_beanstalk_application as elastic_beanstalk_application
    from . import elastic_beanstalk_application_version as elastic_beanstalk_application_version
    from . import elastic_beanstalk_configuration_template as elastic_beanstalk_configuration_template
    from . import elastic_beanstalk_environment as elastic_beanstalk_environment
    from . import elasticache_cluster as elasticache_cluster
    from . import elasticache_global_replication_group as elasticache_global_replication_group
    from . import elasticache_parameter_group as elasticache_parameter_group
    from . import elasticache_replication_group as elasticache_replication_group
    from . import elasticache_reserved_cache_node as elasticache_reserved_cache_node
    from . import elasticache_serverless_cache as elasticache_serverless_cache
    from . import elasticache_subnet_group as elasticache_subnet_group
    from . import elasticache_user as elasticache_user
    from . import elasticache_user_group as elasticache_user_group
    from . import elasticache_user_group_association as elasticache_user_group_association
    from . import elasticsearch_domain as elasticsearch_domain
    from . import elasticsearch_domain_policy as elasticsearch_domain_policy
    from . import elasticsearch_domain_saml_options as elasticsearch_domain_saml_options
    from . import elasticsearch_vpc_endpoint as elasticsearch_vpc_endpoint
    from . import elastictranscoder_pipeline as elastictranscoder_pipeline
    from . import elastictranscoder_preset as elastictranscoder_preset
    from . import elb as elb
    from . import elb_attachment as elb_attachment
    from . import emr_block_public_access_configuration as emr_block_public_access_configuration
    from . import emr_cluster as emr_cluster
    from . import emr_instance_fleet as emr_instance_fleet
    from . import emr_instance_group as emr_instance_group
    from . import emr_managed_scaling_policy as emr_managed_scaling_policy
    from . import emr_security_configuration as emr_security_configuration
    from . import emr_studio as emr_studio
    from . import emr_studio_session_mapping as emr_studio_session_mapping
    from . import emrcontainers_job_template as emrcontainers_job_template
    from . import emrcontainers_virtual_cluster as emrcontainers_virtual_cluster
    from . import emrserverless_application as emrserverless_application
    from . import ephemeral_aws_bedrockruntime_apply_guardrail as ephemeral_aws_bedrockruntime_apply_guardrail
    from . import ephemeral_aws_cognito_identity_openid_token_for_developer_identity as ephemeral_aws_cognito_identity_openid_token_for_developer_identity
    from . import ephemeral_aws_ecr_authorization_token as ephemeral_aws_ecr_authorization_token
    from . import ephemeral_aws_ecrpublic_authorization_token as ephemeral_aws_ecrpublic_authorization_token
    from . import ephemeral_aws_eks_cluster_auth as ephemeral_aws_eks_cluster_auth
    from . import ephemeral_aws_kms_secrets as ephemeral_aws_kms_secrets
    from . import ephemeral_aws_lambda_invocation as ephemeral_aws_lambda_invocation
    from . import ephemeral_aws_secretsmanager_random_password as ephemeral_aws_secretsmanager_random_password
    from . import ephemeral_aws_secretsmanager_secret_version as ephemeral_aws_secretsmanager_secret_version
    from . import ephemeral_aws_ssm_parameter as ephemeral_aws_ssm_parameter
    from . import ephemeral_aws_sts_web_identity_token as ephemeral_aws_sts_web_identity_token
    from . import eventbridgev2_event_bus as eventbridgev2_event_bus
    from . import evidently_feature as evidently_feature
    from . import evidently_launch as evidently_launch
    from . import evidently_project as evidently_project
    from . import evidently_segment as evidently_segment
    from . import finspace_kx_cluster as finspace_kx_cluster
    from . import finspace_kx_database as finspace_kx_database
    from . import finspace_kx_dataview as finspace_kx_dataview
    from . import finspace_kx_environment as finspace_kx_environment
    from . import finspace_kx_scaling_group as finspace_kx_scaling_group
    from . import finspace_kx_user as finspace_kx_user
    from . import finspace_kx_volume as finspace_kx_volume
    from . import fis_experiment_template as fis_experiment_template
    from . import fis_safety_lever_state as fis_safety_lever_state
    from . import fis_target_account_configuration as fis_target_account_configuration
    from . import flow_log as flow_log
    from . import fms_admin_account as fms_admin_account
    from . import fms_policy as fms_policy
    from . import fms_resource_set as fms_resource_set
    from . import fsx_backup as fsx_backup
    from . import fsx_data_repository_association as fsx_data_repository_association
    from . import fsx_file_cache as fsx_file_cache
    from . import fsx_lustre_file_system as fsx_lustre_file_system
    from . import fsx_ontap_file_system as fsx_ontap_file_system
    from . import fsx_ontap_storage_virtual_machine as fsx_ontap_storage_virtual_machine
    from . import fsx_ontap_volume as fsx_ontap_volume
    from . import fsx_openzfs_file_system as fsx_openzfs_file_system
    from . import fsx_openzfs_snapshot as fsx_openzfs_snapshot
    from . import fsx_openzfs_volume as fsx_openzfs_volume
    from . import fsx_s3_access_point_attachment as fsx_s3_access_point_attachment
    from . import fsx_windows_file_system as fsx_windows_file_system
    from . import gamelift_alias as gamelift_alias
    from . import gamelift_build as gamelift_build
    from . import gamelift_fleet as gamelift_fleet
    from . import gamelift_game_server_group as gamelift_game_server_group
    from . import gamelift_game_session_queue as gamelift_game_session_queue
    from . import gamelift_script as gamelift_script
    from . import glacier_vault as glacier_vault
    from . import glacier_vault_lock as glacier_vault_lock
    from . import globalaccelerator_accelerator as globalaccelerator_accelerator
    from . import globalaccelerator_cross_account_attachment as globalaccelerator_cross_account_attachment
    from . import globalaccelerator_custom_routing_accelerator as globalaccelerator_custom_routing_accelerator
    from . import globalaccelerator_custom_routing_endpoint_group as globalaccelerator_custom_routing_endpoint_group
    from . import globalaccelerator_custom_routing_listener as globalaccelerator_custom_routing_listener
    from . import globalaccelerator_endpoint_group as globalaccelerator_endpoint_group
    from . import globalaccelerator_listener as globalaccelerator_listener
    from . import glue_catalog as glue_catalog
    from . import glue_catalog_database as glue_catalog_database
    from . import glue_catalog_table as glue_catalog_table
    from . import glue_catalog_table_optimizer as glue_catalog_table_optimizer
    from . import glue_classifier as glue_classifier
    from . import glue_connection as glue_connection
    from . import glue_crawler as glue_crawler
    from . import glue_data_catalog_encryption_settings as glue_data_catalog_encryption_settings
    from . import glue_data_quality_ruleset as glue_data_quality_ruleset
    from . import glue_dev_endpoint as glue_dev_endpoint
    from . import glue_job as glue_job
    from . import glue_ml_transform as glue_ml_transform
    from . import glue_partition as glue_partition
    from . import glue_partition_index as glue_partition_index
    from . import glue_registry as glue_registry
    from . import glue_resource_policy as glue_resource_policy
    from . import glue_schema as glue_schema
    from . import glue_security_configuration as glue_security_configuration
    from . import glue_trigger as glue_trigger
    from . import glue_user_defined_function as glue_user_defined_function
    from . import glue_workflow as glue_workflow
    from . import grafana_license_association as grafana_license_association
    from . import grafana_role_association as grafana_role_association
    from . import grafana_workspace as grafana_workspace
    from . import grafana_workspace_api_key as grafana_workspace_api_key
    from . import grafana_workspace_saml_configuration as grafana_workspace_saml_configuration
    from . import grafana_workspace_service_account as grafana_workspace_service_account
    from . import grafana_workspace_service_account_token as grafana_workspace_service_account_token
    from . import guardduty_detector as guardduty_detector
    from . import guardduty_detector_feature as guardduty_detector_feature
    from . import guardduty_filter as guardduty_filter
    from . import guardduty_invite_accepter as guardduty_invite_accepter
    from . import guardduty_ipset as guardduty_ipset
    from . import guardduty_malware_protection_plan as guardduty_malware_protection_plan
    from . import guardduty_member as guardduty_member
    from . import guardduty_member_detector_feature as guardduty_member_detector_feature
    from . import guardduty_organization_admin_account as guardduty_organization_admin_account
    from . import guardduty_organization_configuration as guardduty_organization_configuration
    from . import guardduty_organization_configuration_feature as guardduty_organization_configuration_feature
    from . import guardduty_publishing_destination as guardduty_publishing_destination
    from . import guardduty_threatintelset as guardduty_threatintelset
    from . import iam_access_key as iam_access_key
    from . import iam_account_alias as iam_account_alias
    from . import iam_account_password_policy as iam_account_password_policy
    from . import iam_group as iam_group
    from . import iam_group_membership as iam_group_membership
    from . import iam_group_policies_exclusive as iam_group_policies_exclusive
    from . import iam_group_policy as iam_group_policy
    from . import iam_group_policy_attachment as iam_group_policy_attachment
    from . import iam_group_policy_attachments_exclusive as iam_group_policy_attachments_exclusive
    from . import iam_instance_profile as iam_instance_profile
    from . import iam_openid_connect_provider as iam_openid_connect_provider
    from . import iam_organizations_features as iam_organizations_features
    from . import iam_outbound_web_identity_federation as iam_outbound_web_identity_federation
    from . import iam_policy as iam_policy
    from . import iam_policy_attachment as iam_policy_attachment
    from . import iam_role as iam_role
    from . import iam_role_policies_exclusive as iam_role_policies_exclusive
    from . import iam_role_policy as iam_role_policy
    from . import iam_role_policy_attachment as iam_role_policy_attachment
    from . import iam_role_policy_attachments_exclusive as iam_role_policy_attachments_exclusive
    from . import iam_saml_provider as iam_saml_provider
    from . import iam_security_token_service_preferences as iam_security_token_service_preferences
    from . import iam_server_certificate as iam_server_certificate
    from . import iam_service_linked_role as iam_service_linked_role
    from . import iam_service_specific_credential as iam_service_specific_credential
    from . import iam_signing_certificate as iam_signing_certificate
    from . import iam_user as iam_user
    from . import iam_user_group_membership as iam_user_group_membership
    from . import iam_user_login_profile as iam_user_login_profile
    from . import iam_user_policies_exclusive as iam_user_policies_exclusive
    from . import iam_user_policy as iam_user_policy
    from . import iam_user_policy_attachment as iam_user_policy_attachment
    from . import iam_user_policy_attachments_exclusive as iam_user_policy_attachments_exclusive
    from . import iam_user_ssh_key as iam_user_ssh_key
    from . import iam_virtual_mfa_device as iam_virtual_mfa_device
    from . import identitystore_group as identitystore_group
    from . import identitystore_group_membership as identitystore_group_membership
    from . import identitystore_user as identitystore_user
    from . import imagebuilder_component as imagebuilder_component
    from . import imagebuilder_container_recipe as imagebuilder_container_recipe
    from . import imagebuilder_distribution_configuration as imagebuilder_distribution_configuration
    from . import imagebuilder_image as imagebuilder_image
    from . import imagebuilder_image_pipeline as imagebuilder_image_pipeline
    from . import imagebuilder_image_recipe as imagebuilder_image_recipe
    from . import imagebuilder_infrastructure_configuration as imagebuilder_infrastructure_configuration
    from . import imagebuilder_lifecycle_policy as imagebuilder_lifecycle_policy
    from . import imagebuilder_workflow as imagebuilder_workflow
    from . import inspector_assessment_target as inspector_assessment_target
    from . import inspector_assessment_template as inspector_assessment_template
    from . import inspector_resource_group as inspector_resource_group
    from . import inspector2_delegated_admin_account as inspector2_delegated_admin_account
    from . import inspector2_enabler as inspector2_enabler
    from . import inspector2_filter as inspector2_filter
    from . import inspector2_member_association as inspector2_member_association
    from . import inspector2_organization_configuration as inspector2_organization_configuration
    from . import instance as instance
    from . import internet_gateway as internet_gateway
    from . import internet_gateway_attachment as internet_gateway_attachment
    from . import internetmonitor_monitor as internetmonitor_monitor
    from . import invoicing_invoice_unit as invoicing_invoice_unit
    from . import iot_authorizer as iot_authorizer
    from . import iot_billing_group as iot_billing_group
    from . import iot_ca_certificate as iot_ca_certificate
    from . import iot_certificate as iot_certificate
    from . import iot_domain_configuration as iot_domain_configuration
    from . import iot_event_configurations as iot_event_configurations
    from . import iot_indexing_configuration as iot_indexing_configuration
    from . import iot_logging_options as iot_logging_options
    from . import iot_policy as iot_policy
    from . import iot_policy_attachment as iot_policy_attachment
    from . import iot_provisioning_template as iot_provisioning_template
    from . import iot_role_alias as iot_role_alias
    from . import iot_thing as iot_thing
    from . import iot_thing_group as iot_thing_group
    from . import iot_thing_group_membership as iot_thing_group_membership
    from . import iot_thing_principal_attachment as iot_thing_principal_attachment
    from . import iot_thing_type as iot_thing_type
    from . import iot_topic_rule as iot_topic_rule
    from . import iot_topic_rule_destination as iot_topic_rule_destination
    from . import ivs_channel as ivs_channel
    from . import ivs_playback_key_pair as ivs_playback_key_pair
    from . import ivs_recording_configuration as ivs_recording_configuration
    from . import ivschat_logging_configuration as ivschat_logging_configuration
    from . import ivschat_room as ivschat_room
    from . import kendra_data_source as kendra_data_source
    from . import kendra_experience as kendra_experience
    from . import kendra_faq as kendra_faq
    from . import kendra_index as kendra_index
    from . import kendra_query_suggestions_block_list as kendra_query_suggestions_block_list
    from . import kendra_thesaurus as kendra_thesaurus
    from . import key_pair as key_pair
    from . import keyspaces_keyspace as keyspaces_keyspace
    from . import keyspaces_table as keyspaces_table
    from . import kinesis_account_settings as kinesis_account_settings
    from . import kinesis_analytics_application as kinesis_analytics_application
    from . import kinesis_firehose_delivery_stream as kinesis_firehose_delivery_stream
    from . import kinesis_resource_policy as kinesis_resource_policy
    from . import kinesis_stream as kinesis_stream
    from . import kinesis_stream_consumer as kinesis_stream_consumer
    from . import kinesis_video_stream as kinesis_video_stream
    from . import kinesisanalyticsv2_application as kinesisanalyticsv2_application
    from . import kinesisanalyticsv2_application_snapshot as kinesisanalyticsv2_application_snapshot
    from . import kms_alias as kms_alias
    from . import kms_ciphertext as kms_ciphertext
    from . import kms_custom_key_store as kms_custom_key_store
    from . import kms_external_key as kms_external_key
    from . import kms_grant as kms_grant
    from . import kms_key as kms_key
    from . import kms_key_policy as kms_key_policy
    from . import kms_replica_external_key as kms_replica_external_key
    from . import kms_replica_key as kms_replica_key
    from . import lakeformation_data_cells_filter as lakeformation_data_cells_filter
    from . import lakeformation_data_lake_settings as lakeformation_data_lake_settings
    from . import lakeformation_identity_center_configuration as lakeformation_identity_center_configuration
    from . import lakeformation_lf_tag as lakeformation_lf_tag
    from . import lakeformation_lf_tag_expression as lakeformation_lf_tag_expression
    from . import lakeformation_opt_in as lakeformation_opt_in
    from . import lakeformation_permissions as lakeformation_permissions
    from . import lakeformation_resource as lakeformation_resource
    from . import lakeformation_resource_lf_tag as lakeformation_resource_lf_tag
    from . import lakeformation_resource_lf_tags as lakeformation_resource_lf_tags
    from . import lambda_alias as lambda_alias
    from . import lambda_capacity_provider as lambda_capacity_provider
    from . import lambda_code_signing_config as lambda_code_signing_config
    from . import lambda_event_source_mapping as lambda_event_source_mapping
    from . import lambda_function as lambda_function
    from . import lambda_function_event_invoke_config as lambda_function_event_invoke_config
    from . import lambda_function_recursion_config as lambda_function_recursion_config
    from . import lambda_function_scaling_config as lambda_function_scaling_config
    from . import lambda_function_url as lambda_function_url
    from . import lambda_invocation as lambda_invocation
    from . import lambda_layer_version as lambda_layer_version
    from . import lambda_layer_version_permission as lambda_layer_version_permission
    from . import lambda_permission as lambda_permission
    from . import lambda_provisioned_concurrency_config as lambda_provisioned_concurrency_config
    from . import lambda_resource_policy as lambda_resource_policy
    from . import lambda_runtime_management_config as lambda_runtime_management_config
    from . import lambdacore_network_connector as lambdacore_network_connector
    from . import lambdamicrovms_image as lambdamicrovms_image
    from . import lambdamicrovms_microvm as lambdamicrovms_microvm
    from . import lambdaweb_function as lambdaweb_function
    from . import lambdaweb_function_endpoint as lambdaweb_function_endpoint
    from . import lambdaweb_function_revision as lambdaweb_function_revision
    from . import lambdaweb_resource_policy as lambdaweb_resource_policy
    from . import launch_configuration as launch_configuration
    from . import launch_template as launch_template
    from . import lb as lb
    from . import lb_cookie_stickiness_policy as lb_cookie_stickiness_policy
    from . import lb_listener as lb_listener
    from . import lb_listener_certificate as lb_listener_certificate
    from . import lb_listener_rule as lb_listener_rule
    from . import lb_ssl_negotiation_policy as lb_ssl_negotiation_policy
    from . import lb_target_group as lb_target_group
    from . import lb_target_group_attachment as lb_target_group_attachment
    from . import lb_trust_store as lb_trust_store
    from . import lb_trust_store_revocation as lb_trust_store_revocation
    from . import lex_bot as lex_bot
    from . import lex_bot_alias as lex_bot_alias
    from . import lex_intent as lex_intent
    from . import lex_slot_type as lex_slot_type
    from . import lexv2_models_bot as lexv2_models_bot
    from . import lexv2_models_bot_locale as lexv2_models_bot_locale
    from . import lexv2_models_bot_version as lexv2_models_bot_version
    from . import lexv2_models_intent as lexv2_models_intent
    from . import lexv2_models_slot as lexv2_models_slot
    from . import lexv2_models_slot_type as lexv2_models_slot_type
    from . import licensemanager_association as licensemanager_association
    from . import licensemanager_grant as licensemanager_grant
    from . import licensemanager_grant_accepter as licensemanager_grant_accepter
    from . import licensemanager_license_configuration as licensemanager_license_configuration
    from . import lightsail_bucket as lightsail_bucket
    from . import lightsail_bucket_access_key as lightsail_bucket_access_key
    from . import lightsail_bucket_resource_access as lightsail_bucket_resource_access
    from . import lightsail_certificate as lightsail_certificate
    from . import lightsail_container_service as lightsail_container_service
    from . import lightsail_container_service_deployment_version as lightsail_container_service_deployment_version
    from . import lightsail_database as lightsail_database
    from . import lightsail_disk as lightsail_disk
    from . import lightsail_disk_attachment as lightsail_disk_attachment
    from . import lightsail_distribution as lightsail_distribution
    from . import lightsail_domain as lightsail_domain
    from . import lightsail_domain_entry as lightsail_domain_entry
    from . import lightsail_instance as lightsail_instance
    from . import lightsail_instance_public_ports as lightsail_instance_public_ports
    from . import lightsail_key_pair as lightsail_key_pair
    from . import lightsail_lb as lightsail_lb
    from . import lightsail_lb_attachment as lightsail_lb_attachment
    from . import lightsail_lb_certificate as lightsail_lb_certificate
    from . import lightsail_lb_certificate_attachment as lightsail_lb_certificate_attachment
    from . import lightsail_lb_https_redirection_policy as lightsail_lb_https_redirection_policy
    from . import lightsail_lb_stickiness_policy as lightsail_lb_stickiness_policy
    from . import lightsail_static_ip as lightsail_static_ip
    from . import lightsail_static_ip_attachment as lightsail_static_ip_attachment
    from . import load_balancer_backend_server_policy as load_balancer_backend_server_policy
    from . import load_balancer_listener_policy as load_balancer_listener_policy
    from . import load_balancer_policy as load_balancer_policy
    from . import location_geofence_collection as location_geofence_collection
    from . import location_map as location_map
    from . import location_place_index as location_place_index
    from . import location_route_calculator as location_route_calculator
    from . import location_tracker as location_tracker
    from . import location_tracker_association as location_tracker_association
    from . import m2_application as m2_application
    from . import m2_deployment as m2_deployment
    from . import m2_environment as m2_environment
    from . import macie2_account as macie2_account
    from . import macie2_classification_export_configuration as macie2_classification_export_configuration
    from . import macie2_classification_job as macie2_classification_job
    from . import macie2_custom_data_identifier as macie2_custom_data_identifier
    from . import macie2_findings_filter as macie2_findings_filter
    from . import macie2_invitation_accepter as macie2_invitation_accepter
    from . import macie2_member as macie2_member
    from . import macie2_organization_admin_account as macie2_organization_admin_account
    from . import macie2_organization_configuration as macie2_organization_configuration
    from . import mailmanager_archive as mailmanager_archive
    from . import mailmanager_ingress_point as mailmanager_ingress_point
    from . import mailmanager_relay as mailmanager_relay
    from . import mailmanager_rule_set as mailmanager_rule_set
    from . import mailmanager_traffic_policy as mailmanager_traffic_policy
    from . import main_route_table_association as main_route_table_association
    from . import media_convert_queue as media_convert_queue
    from . import media_package_channel as media_package_channel
    from . import media_packagev2_channel_group as media_packagev2_channel_group
    from . import media_store_container as media_store_container
    from . import media_store_container_policy as media_store_container_policy
    from . import medialive_channel as medialive_channel
    from . import medialive_input as medialive_input
    from . import medialive_input_security_group as medialive_input_security_group
    from . import medialive_multiplex as medialive_multiplex
    from . import medialive_multiplex_program as medialive_multiplex_program
    from . import memorydb_acl as memorydb_acl
    from . import memorydb_cluster as memorydb_cluster
    from . import memorydb_multi_region_cluster as memorydb_multi_region_cluster
    from . import memorydb_parameter_group as memorydb_parameter_group
    from . import memorydb_snapshot as memorydb_snapshot
    from . import memorydb_subnet_group as memorydb_subnet_group
    from . import memorydb_user as memorydb_user
    from . import mq_broker as mq_broker
    from . import mq_configuration as mq_configuration
    from . import msk_channel as msk_channel
    from . import msk_cluster as msk_cluster
    from . import msk_cluster_policy as msk_cluster_policy
    from . import msk_configuration as msk_configuration
    from . import msk_replicator as msk_replicator
    from . import msk_scram_secret_association as msk_scram_secret_association
    from . import msk_serverless_cluster as msk_serverless_cluster
    from . import msk_single_scram_secret_association as msk_single_scram_secret_association
    from . import msk_topic as msk_topic
    from . import msk_vpc_connection as msk_vpc_connection
    from . import mskconnect_connector as mskconnect_connector
    from . import mskconnect_custom_plugin as mskconnect_custom_plugin
    from . import mskconnect_worker_configuration as mskconnect_worker_configuration
    from . import mwaa_environment as mwaa_environment
    from . import nat_gateway as nat_gateway
    from . import nat_gateway_eip_association as nat_gateway_eip_association
    from . import neptune_cluster as neptune_cluster
    from . import neptune_cluster_endpoint as neptune_cluster_endpoint
    from . import neptune_cluster_instance as neptune_cluster_instance
    from . import neptune_cluster_parameter_group as neptune_cluster_parameter_group
    from . import neptune_cluster_snapshot as neptune_cluster_snapshot
    from . import neptune_event_subscription as neptune_event_subscription
    from . import neptune_global_cluster as neptune_global_cluster
    from . import neptune_parameter_group as neptune_parameter_group
    from . import neptune_subnet_group as neptune_subnet_group
    from . import neptunegraph_graph as neptunegraph_graph
    from . import neptunegraph_private_graph_endpoint as neptunegraph_private_graph_endpoint
    from . import network_acl as network_acl
    from . import network_acl_association as network_acl_association
    from . import network_acl_rule as network_acl_rule
    from . import network_interface as network_interface
    from . import network_interface_attachment as network_interface_attachment
    from . import network_interface_permission as network_interface_permission
    from . import network_interface_sg_attachment as network_interface_sg_attachment
    from . import networkfirewall_container_association as networkfirewall_container_association
    from . import networkfirewall_firewall as networkfirewall_firewall
    from . import networkfirewall_firewall_policy as networkfirewall_firewall_policy
    from . import networkfirewall_firewall_transit_gateway_attachment_accepter as networkfirewall_firewall_transit_gateway_attachment_accepter
    from . import networkfirewall_logging_configuration as networkfirewall_logging_configuration
    from . import networkfirewall_resource_policy as networkfirewall_resource_policy
    from . import networkfirewall_rule_group as networkfirewall_rule_group
    from . import networkfirewall_tls_inspection_configuration as networkfirewall_tls_inspection_configuration
    from . import networkfirewall_vpc_endpoint_association as networkfirewall_vpc_endpoint_association
    from . import networkflowmonitor_monitor as networkflowmonitor_monitor
    from . import networkflowmonitor_scope as networkflowmonitor_scope
    from . import networkmanager_attachment_accepter as networkmanager_attachment_accepter
    from . import networkmanager_attachment_routing_policy_label as networkmanager_attachment_routing_policy_label
    from . import networkmanager_connect_attachment as networkmanager_connect_attachment
    from . import networkmanager_connect_peer as networkmanager_connect_peer
    from . import networkmanager_connection as networkmanager_connection
    from . import networkmanager_core_network as networkmanager_core_network
    from . import networkmanager_core_network_policy_attachment as networkmanager_core_network_policy_attachment
    from . import networkmanager_customer_gateway_association as networkmanager_customer_gateway_association
    from . import networkmanager_device as networkmanager_device
    from . import networkmanager_dx_gateway_attachment as networkmanager_dx_gateway_attachment
    from . import networkmanager_global_network as networkmanager_global_network
    from . import networkmanager_link as networkmanager_link
    from . import networkmanager_link_association as networkmanager_link_association
    from . import networkmanager_prefix_list_association as networkmanager_prefix_list_association
    from . import networkmanager_site as networkmanager_site
    from . import networkmanager_site_to_site_vpn_attachment as networkmanager_site_to_site_vpn_attachment
    from . import networkmanager_transit_gateway_connect_peer_association as networkmanager_transit_gateway_connect_peer_association
    from . import networkmanager_transit_gateway_peering as networkmanager_transit_gateway_peering
    from . import networkmanager_transit_gateway_registration as networkmanager_transit_gateway_registration
    from . import networkmanager_transit_gateway_route_table_attachment as networkmanager_transit_gateway_route_table_attachment
    from . import networkmanager_vpc_attachment as networkmanager_vpc_attachment
    from . import networkmonitor_monitor as networkmonitor_monitor
    from . import networkmonitor_probe as networkmonitor_probe
    from . import networksecuritymanager_admin_account as networksecuritymanager_admin_account
    from . import networksecuritymanager_deployment as networksecuritymanager_deployment
    from . import networksecuritymanager_policy as networksecuritymanager_policy
    from . import networksecuritymanager_rule as networksecuritymanager_rule
    from . import networksecuritymanager_scope as networksecuritymanager_scope
    from . import networksecuritymanager_template as networksecuritymanager_template
    from . import notifications_channel_association as notifications_channel_association
    from . import notifications_event_rule as notifications_event_rule
    from . import notifications_managed_notification_account_contact_association as notifications_managed_notification_account_contact_association
    from . import notifications_managed_notification_additional_channel_association as notifications_managed_notification_additional_channel_association
    from . import notifications_notification_configuration as notifications_notification_configuration
    from . import notifications_notification_hub as notifications_notification_hub
    from . import notifications_organizational_unit_association as notifications_organizational_unit_association
    from . import notifications_organizations_access as notifications_organizations_access
    from . import notificationscontacts_email_contact as notificationscontacts_email_contact
    from . import oam_link as oam_link
    from . import oam_sink as oam_sink
    from . import oam_sink_policy as oam_sink_policy
    from . import observabilityadmin_centralization_rule_for_organization as observabilityadmin_centralization_rule_for_organization
    from . import observabilityadmin_dataset_integration as observabilityadmin_dataset_integration
    from . import observabilityadmin_s3_table_integration as observabilityadmin_s3_table_integration
    from . import observabilityadmin_telemetry_enrichment as observabilityadmin_telemetry_enrichment
    from . import observabilityadmin_telemetry_evaluation as observabilityadmin_telemetry_evaluation
    from . import observabilityadmin_telemetry_evaluation_for_organization as observabilityadmin_telemetry_evaluation_for_organization
    from . import observabilityadmin_telemetry_pipeline as observabilityadmin_telemetry_pipeline
    from . import observabilityadmin_telemetry_rule as observabilityadmin_telemetry_rule
    from . import observabilityadmin_telemetry_rule_for_organization as observabilityadmin_telemetry_rule_for_organization
    from . import odb_autonomous_database as odb_autonomous_database
    from . import odb_autonomous_database_secrets_manager_integration as odb_autonomous_database_secrets_manager_integration
    from . import odb_cloud_autonomous_vm_cluster as odb_cloud_autonomous_vm_cluster
    from . import odb_cloud_exadata_infrastructure as odb_cloud_exadata_infrastructure
    from . import odb_cloud_vm_cluster as odb_cloud_vm_cluster
    from . import odb_iam_role_association as odb_iam_role_association
    from . import odb_network as odb_network
    from . import odb_network_peering_connection as odb_network_peering_connection
    from . import opensearch_application as opensearch_application
    from . import opensearch_authorize_vpc_endpoint_access as opensearch_authorize_vpc_endpoint_access
    from . import opensearch_domain as opensearch_domain
    from . import opensearch_domain_policy as opensearch_domain_policy
    from . import opensearch_domain_saml_options as opensearch_domain_saml_options
    from . import opensearch_inbound_connection_accepter as opensearch_inbound_connection_accepter
    from . import opensearch_outbound_connection as opensearch_outbound_connection
    from . import opensearch_package as opensearch_package
    from . import opensearch_package_association as opensearch_package_association
    from . import opensearch_vpc_endpoint as opensearch_vpc_endpoint
    from . import opensearchserverless_access_policy as opensearchserverless_access_policy
    from . import opensearchserverless_collection as opensearchserverless_collection
    from . import opensearchserverless_collection_group as opensearchserverless_collection_group
    from . import opensearchserverless_lifecycle_policy as opensearchserverless_lifecycle_policy
    from . import opensearchserverless_security_config as opensearchserverless_security_config
    from . import opensearchserverless_security_policy as opensearchserverless_security_policy
    from . import opensearchserverless_vpc_endpoint as opensearchserverless_vpc_endpoint
    from . import organizations_account as organizations_account
    from . import organizations_aws_service_access as organizations_aws_service_access
    from . import organizations_delegated_administrator as organizations_delegated_administrator
    from . import organizations_organization as organizations_organization
    from . import organizations_organizational_unit as organizations_organizational_unit
    from . import organizations_policy as organizations_policy
    from . import organizations_policy_attachment as organizations_policy_attachment
    from . import organizations_resource_policy as organizations_resource_policy
    from . import organizations_tag as organizations_tag
    from . import osis_pipeline as osis_pipeline
    from . import osis_pipeline_endpoint as osis_pipeline_endpoint
    from . import osis_resource_policy as osis_resource_policy
    from . import outposts_capacity_task as outposts_capacity_task
    from . import paymentcryptography_key as paymentcryptography_key
    from . import paymentcryptography_key_alias as paymentcryptography_key_alias
    from . import pinpoint_adm_channel as pinpoint_adm_channel
    from . import pinpoint_apns_channel as pinpoint_apns_channel
    from . import pinpoint_apns_sandbox_channel as pinpoint_apns_sandbox_channel
    from . import pinpoint_apns_voip_channel as pinpoint_apns_voip_channel
    from . import pinpoint_apns_voip_sandbox_channel as pinpoint_apns_voip_sandbox_channel
    from . import pinpoint_app as pinpoint_app
    from . import pinpoint_baidu_channel as pinpoint_baidu_channel
    from . import pinpoint_email_channel as pinpoint_email_channel
    from . import pinpoint_email_template as pinpoint_email_template
    from . import pinpoint_event_stream as pinpoint_event_stream
    from . import pinpoint_gcm_channel as pinpoint_gcm_channel
    from . import pinpoint_sms_channel as pinpoint_sms_channel
    from . import pinpointsmsvoicev2_account_default_protect_configuration as pinpointsmsvoicev2_account_default_protect_configuration
    from . import pinpointsmsvoicev2_configuration_set as pinpointsmsvoicev2_configuration_set
    from . import pinpointsmsvoicev2_event_destination as pinpointsmsvoicev2_event_destination
    from . import pinpointsmsvoicev2_keyword as pinpointsmsvoicev2_keyword
    from . import pinpointsmsvoicev2_opt_out_list as pinpointsmsvoicev2_opt_out_list
    from . import pinpointsmsvoicev2_phone_number as pinpointsmsvoicev2_phone_number
    from . import pinpointsmsvoicev2_pool as pinpointsmsvoicev2_pool
    from . import pinpointsmsvoicev2_protect_configuration as pinpointsmsvoicev2_protect_configuration
    from . import pinpointsmsvoicev2_protect_configuration_association as pinpointsmsvoicev2_protect_configuration_association
    from . import pinpointsmsvoicev2_resource_policy as pinpointsmsvoicev2_resource_policy
    from . import pinpointsmsvoicev2_sender_id as pinpointsmsvoicev2_sender_id
    from . import pipes_pipe as pipes_pipe
    from . import placement_group as placement_group
    from . import pricingplanmanager_subscription as pricingplanmanager_subscription
    from . import prometheus_alert_manager_definition as prometheus_alert_manager_definition
    from . import prometheus_anomaly_detector as prometheus_anomaly_detector
    from . import prometheus_query_logging_configuration as prometheus_query_logging_configuration
    from . import prometheus_resource_policy as prometheus_resource_policy
    from . import prometheus_rule_group_namespace as prometheus_rule_group_namespace
    from . import prometheus_scraper as prometheus_scraper
    from . import prometheus_scraper_logging_configuration as prometheus_scraper_logging_configuration
    from . import prometheus_workspace as prometheus_workspace
    from . import prometheus_workspace_configuration as prometheus_workspace_configuration
    from . import provider as provider
    from . import provider_functions as provider_functions
    from . import proxy_protocol_policy as proxy_protocol_policy
    from . import qbusiness_application as qbusiness_application
    from . import qldb_ledger as qldb_ledger
    from . import qldb_stream as qldb_stream
    from . import quicksight_account_custom_permission as quicksight_account_custom_permission
    from . import quicksight_account_settings as quicksight_account_settings
    from . import quicksight_account_subscription as quicksight_account_subscription
    from . import quicksight_analysis as quicksight_analysis
    from . import quicksight_custom_permissions as quicksight_custom_permissions
    from . import quicksight_dashboard as quicksight_dashboard
    from . import quicksight_data_set as quicksight_data_set
    from . import quicksight_data_source as quicksight_data_source
    from . import quicksight_folder as quicksight_folder
    from . import quicksight_folder_membership as quicksight_folder_membership
    from . import quicksight_group as quicksight_group
    from . import quicksight_group_membership as quicksight_group_membership
    from . import quicksight_iam_policy_assignment as quicksight_iam_policy_assignment
    from . import quicksight_ingestion as quicksight_ingestion
    from . import quicksight_ip_restriction as quicksight_ip_restriction
    from . import quicksight_key_registration as quicksight_key_registration
    from . import quicksight_namespace as quicksight_namespace
    from . import quicksight_refresh_schedule as quicksight_refresh_schedule
    from . import quicksight_role_custom_permission as quicksight_role_custom_permission
    from . import quicksight_role_membership as quicksight_role_membership
    from . import quicksight_template as quicksight_template
    from . import quicksight_template_alias as quicksight_template_alias
    from . import quicksight_theme as quicksight_theme
    from . import quicksight_user as quicksight_user
    from . import quicksight_user_custom_permission as quicksight_user_custom_permission
    from . import quicksight_vpc_connection as quicksight_vpc_connection
    from . import ram_permission as ram_permission
    from . import ram_principal_association as ram_principal_association
    from . import ram_resource_association as ram_resource_association
    from . import ram_resource_share as ram_resource_share
    from . import ram_resource_share_accepter as ram_resource_share_accepter
    from . import ram_resource_share_associations_exclusive as ram_resource_share_associations_exclusive
    from . import ram_sharing_with_organization as ram_sharing_with_organization
    from . import rbin_rule as rbin_rule
    from . import rds_certificate as rds_certificate
    from . import rds_cluster as rds_cluster
    from . import rds_cluster_activity_stream as rds_cluster_activity_stream
    from . import rds_cluster_endpoint as rds_cluster_endpoint
    from . import rds_cluster_instance as rds_cluster_instance
    from . import rds_cluster_parameter_group as rds_cluster_parameter_group
    from . import rds_cluster_role_association as rds_cluster_role_association
    from . import rds_cluster_snapshot_copy as rds_cluster_snapshot_copy
    from . import rds_custom_db_engine_version as rds_custom_db_engine_version
    from . import rds_export_task as rds_export_task
    from . import rds_global_cluster as rds_global_cluster
    from . import rds_instance_state as rds_instance_state
    from . import rds_integration as rds_integration
    from . import rds_reserved_instance as rds_reserved_instance
    from . import rds_shard_group as rds_shard_group
    from . import rds_tenant_database as rds_tenant_database
    from . import redshift_authentication_profile as redshift_authentication_profile
    from . import redshift_cluster as redshift_cluster
    from . import redshift_cluster_iam_roles as redshift_cluster_iam_roles
    from . import redshift_cluster_snapshot as redshift_cluster_snapshot
    from . import redshift_data_share_authorization as redshift_data_share_authorization
    from . import redshift_data_share_consumer_association as redshift_data_share_consumer_association
    from . import redshift_endpoint_access as redshift_endpoint_access
    from . import redshift_endpoint_authorization as redshift_endpoint_authorization
    from . import redshift_event_subscription as redshift_event_subscription
    from . import redshift_hsm_client_certificate as redshift_hsm_client_certificate
    from . import redshift_hsm_configuration as redshift_hsm_configuration
    from . import redshift_idc_application as redshift_idc_application
    from . import redshift_integration as redshift_integration
    from . import redshift_logging as redshift_logging
    from . import redshift_namespace_registration as redshift_namespace_registration
    from . import redshift_parameter_group as redshift_parameter_group
    from . import redshift_partner as redshift_partner
    from . import redshift_resource_policy as redshift_resource_policy
    from . import redshift_scheduled_action as redshift_scheduled_action
    from . import redshift_snapshot_copy as redshift_snapshot_copy
    from . import redshift_snapshot_copy_grant as redshift_snapshot_copy_grant
    from . import redshift_snapshot_schedule as redshift_snapshot_schedule
    from . import redshift_snapshot_schedule_association as redshift_snapshot_schedule_association
    from . import redshift_subnet_group as redshift_subnet_group
    from . import redshift_usage_limit as redshift_usage_limit
    from . import redshiftdata_statement as redshiftdata_statement
    from . import redshiftserverless_custom_domain_association as redshiftserverless_custom_domain_association
    from . import redshiftserverless_endpoint_access as redshiftserverless_endpoint_access
    from . import redshiftserverless_namespace as redshiftserverless_namespace
    from . import redshiftserverless_resource_policy as redshiftserverless_resource_policy
    from . import redshiftserverless_snapshot as redshiftserverless_snapshot
    from . import redshiftserverless_usage_limit as redshiftserverless_usage_limit
    from . import redshiftserverless_workgroup as redshiftserverless_workgroup
    from . import rekognition_collection as rekognition_collection
    from . import rekognition_project as rekognition_project
    from . import rekognition_stream_processor as rekognition_stream_processor
    from . import resiliencehub_resiliency_policy as resiliencehub_resiliency_policy
    from . import resiliencehubv2_assertion as resiliencehubv2_assertion
    from . import resiliencehubv2_input_source as resiliencehubv2_input_source
    from . import resiliencehubv2_policy as resiliencehubv2_policy
    from . import resiliencehubv2_service as resiliencehubv2_service
    from . import resiliencehubv2_service_function as resiliencehubv2_service_function
    from . import resiliencehubv2_system as resiliencehubv2_system
    from . import resiliencehubv2_user_journey as resiliencehubv2_user_journey
    from . import resourceexplorer2_index as resourceexplorer2_index
    from . import resourceexplorer2_view as resourceexplorer2_view
    from . import resourcegroups_group as resourcegroups_group
    from . import resourcegroups_resource as resourcegroups_resource
    from . import rolesanywhere_profile as rolesanywhere_profile
    from . import rolesanywhere_trust_anchor as rolesanywhere_trust_anchor
    from . import route as route
    from . import route_table as route_table
    from . import route_table_association as route_table_association
    from . import route53_cidr_collection as route53_cidr_collection
    from . import route53_cidr_location as route53_cidr_location
    from . import route53_delegation_set as route53_delegation_set
    from . import route53_domains_delegation_signer_record as route53_domains_delegation_signer_record
    from . import route53_domains_domain as route53_domains_domain
    from . import route53_domains_registered_domain as route53_domains_registered_domain
    from . import route53_health_check as route53_health_check
    from . import route53_hosted_zone_dnssec as route53_hosted_zone_dnssec
    from . import route53_key_signing_key as route53_key_signing_key
    from . import route53_profiles_association as route53_profiles_association
    from . import route53_profiles_profile as route53_profiles_profile
    from . import route53_profiles_resource_association as route53_profiles_resource_association
    from . import route53_query_log as route53_query_log
    from . import route53_record as route53_record
    from . import route53_records_exclusive as route53_records_exclusive
    from . import route53_recoverycontrolconfig_cluster as route53_recoverycontrolconfig_cluster
    from . import route53_recoverycontrolconfig_control_panel as route53_recoverycontrolconfig_control_panel
    from . import route53_recoverycontrolconfig_routing_control as route53_recoverycontrolconfig_routing_control
    from . import route53_recoverycontrolconfig_safety_rule as route53_recoverycontrolconfig_safety_rule
    from . import route53_recoveryreadiness_cell as route53_recoveryreadiness_cell
    from . import route53_recoveryreadiness_readiness_check as route53_recoveryreadiness_readiness_check
    from . import route53_recoveryreadiness_recovery_group as route53_recoveryreadiness_recovery_group
    from . import route53_recoveryreadiness_resource_set as route53_recoveryreadiness_resource_set
    from . import route53_resolver_config as route53_resolver_config
    from . import route53_resolver_dnssec_config as route53_resolver_dnssec_config
    from . import route53_resolver_endpoint as route53_resolver_endpoint
    from . import route53_resolver_firewall_config as route53_resolver_firewall_config
    from . import route53_resolver_firewall_domain_list as route53_resolver_firewall_domain_list
    from . import route53_resolver_firewall_rule as route53_resolver_firewall_rule
    from . import route53_resolver_firewall_rule_group as route53_resolver_firewall_rule_group
    from . import route53_resolver_firewall_rule_group_association as route53_resolver_firewall_rule_group_association
    from . import route53_resolver_query_log_config as route53_resolver_query_log_config
    from . import route53_resolver_query_log_config_association as route53_resolver_query_log_config_association
    from . import route53_resolver_rule as route53_resolver_rule
    from . import route53_resolver_rule_association as route53_resolver_rule_association
    from . import route53_traffic_policy as route53_traffic_policy
    from . import route53_traffic_policy_instance as route53_traffic_policy_instance
    from . import route53_vpc_association_authorization as route53_vpc_association_authorization
    from . import route53_zone as route53_zone
    from . import route53_zone_association as route53_zone_association
    from . import rum_app_monitor as rum_app_monitor
    from . import rum_metrics_destination as rum_metrics_destination
    from . import s3_access_point as s3_access_point
    from . import s3_account_public_access_block as s3_account_public_access_block
    from . import s3_bucket as s3_bucket
    from . import s3_bucket_abac as s3_bucket_abac
    from . import s3_bucket_accelerate_configuration as s3_bucket_accelerate_configuration
    from . import s3_bucket_acl as s3_bucket_acl
    from . import s3_bucket_analytics_configuration as s3_bucket_analytics_configuration
    from . import s3_bucket_cors_configuration as s3_bucket_cors_configuration
    from . import s3_bucket_intelligent_tiering_configuration as s3_bucket_intelligent_tiering_configuration
    from . import s3_bucket_inventory as s3_bucket_inventory
    from . import s3_bucket_lifecycle_configuration as s3_bucket_lifecycle_configuration
    from . import s3_bucket_logging as s3_bucket_logging
    from . import s3_bucket_metadata_configuration as s3_bucket_metadata_configuration
    from . import s3_bucket_metric as s3_bucket_metric
    from . import s3_bucket_notification as s3_bucket_notification
    from . import s3_bucket_object as s3_bucket_object
    from . import s3_bucket_object_lock_configuration as s3_bucket_object_lock_configuration
    from . import s3_bucket_ownership_controls as s3_bucket_ownership_controls
    from . import s3_bucket_policy as s3_bucket_policy
    from . import s3_bucket_public_access_block as s3_bucket_public_access_block
    from . import s3_bucket_replication_configuration as s3_bucket_replication_configuration
    from . import s3_bucket_request_payment_configuration as s3_bucket_request_payment_configuration
    from . import s3_bucket_server_side_encryption_configuration as s3_bucket_server_side_encryption_configuration
    from . import s3_bucket_versioning as s3_bucket_versioning
    from . import s3_bucket_website_configuration as s3_bucket_website_configuration
    from . import s3_control_access_grant as s3_control_access_grant
    from . import s3_control_access_grants_instance as s3_control_access_grants_instance
    from . import s3_control_access_grants_instance_resource_policy as s3_control_access_grants_instance_resource_policy
    from . import s3_control_access_grants_location as s3_control_access_grants_location
    from . import s3_control_access_point_policy as s3_control_access_point_policy
    from . import s3_control_bucket as s3_control_bucket
    from . import s3_control_bucket_lifecycle_configuration as s3_control_bucket_lifecycle_configuration
    from . import s3_control_bucket_policy as s3_control_bucket_policy
    from . import s3_control_directory_bucket_access_point_scope as s3_control_directory_bucket_access_point_scope
    from . import s3_control_multi_region_access_point as s3_control_multi_region_access_point
    from . import s3_control_multi_region_access_point_policy as s3_control_multi_region_access_point_policy
    from . import s3_control_multi_region_access_point_routes as s3_control_multi_region_access_point_routes
    from . import s3_control_object_lambda_access_point as s3_control_object_lambda_access_point
    from . import s3_control_object_lambda_access_point_policy as s3_control_object_lambda_access_point_policy
    from . import s3_control_storage_lens_configuration as s3_control_storage_lens_configuration
    from . import s3_directory_bucket as s3_directory_bucket
    from . import s3_files_access_point as s3_files_access_point
    from . import s3_files_file_system as s3_files_file_system
    from . import s3_files_file_system_policy as s3_files_file_system_policy
    from . import s3_files_mount_target as s3_files_mount_target
    from . import s3_files_synchronization_configuration as s3_files_synchronization_configuration
    from . import s3_object as s3_object
    from . import s3_object_copy as s3_object_copy
    from . import s3_outposts_endpoint as s3_outposts_endpoint
    from . import s3_tables_namespace as s3_tables_namespace
    from . import s3_tables_table as s3_tables_table
    from . import s3_tables_table_bucket as s3_tables_table_bucket
    from . import s3_tables_table_bucket_policy as s3_tables_table_bucket_policy
    from . import s3_tables_table_bucket_replication as s3_tables_table_bucket_replication
    from . import s3_tables_table_policy as s3_tables_table_policy
    from . import s3_tables_table_replication as s3_tables_table_replication
    from . import s3_vectors_index as s3_vectors_index
    from . import s3_vectors_vector_bucket as s3_vectors_vector_bucket
    from . import s3_vectors_vector_bucket_policy as s3_vectors_vector_bucket_policy
    from . import sagemaker_algorithm as sagemaker_algorithm
    from . import sagemaker_app as sagemaker_app
    from . import sagemaker_app_image_config as sagemaker_app_image_config
    from . import sagemaker_code_repository as sagemaker_code_repository
    from . import sagemaker_data_quality_job_definition as sagemaker_data_quality_job_definition
    from . import sagemaker_device as sagemaker_device
    from . import sagemaker_device_fleet as sagemaker_device_fleet
    from . import sagemaker_domain as sagemaker_domain
    from . import sagemaker_endpoint as sagemaker_endpoint
    from . import sagemaker_endpoint_configuration as sagemaker_endpoint_configuration
    from . import sagemaker_feature_group as sagemaker_feature_group
    from . import sagemaker_flow_definition as sagemaker_flow_definition
    from . import sagemaker_hub as sagemaker_hub
    from . import sagemaker_hub_content_reference as sagemaker_hub_content_reference
    from . import sagemaker_human_task_ui as sagemaker_human_task_ui
    from . import sagemaker_hyper_parameter_tuning_job as sagemaker_hyper_parameter_tuning_job
    from . import sagemaker_image as sagemaker_image
    from . import sagemaker_image_version as sagemaker_image_version
    from . import sagemaker_inference_component as sagemaker_inference_component
    from . import sagemaker_labeling_job as sagemaker_labeling_job
    from . import sagemaker_mlflow_app as sagemaker_mlflow_app
    from . import sagemaker_mlflow_tracking_server as sagemaker_mlflow_tracking_server
    from . import sagemaker_model as sagemaker_model
    from . import sagemaker_model_card as sagemaker_model_card
    from . import sagemaker_model_card_export_job as sagemaker_model_card_export_job
    from . import sagemaker_model_package_group as sagemaker_model_package_group
    from . import sagemaker_model_package_group_policy as sagemaker_model_package_group_policy
    from . import sagemaker_monitoring_schedule as sagemaker_monitoring_schedule
    from . import sagemaker_notebook_instance as sagemaker_notebook_instance
    from . import sagemaker_notebook_instance_lifecycle_configuration as sagemaker_notebook_instance_lifecycle_configuration
    from . import sagemaker_pipeline as sagemaker_pipeline
    from . import sagemaker_project as sagemaker_project
    from . import sagemaker_servicecatalog_portfolio_status as sagemaker_servicecatalog_portfolio_status
    from . import sagemaker_space as sagemaker_space
    from . import sagemaker_studio_lifecycle_config as sagemaker_studio_lifecycle_config
    from . import sagemaker_training_job as sagemaker_training_job
    from . import sagemaker_user_profile as sagemaker_user_profile
    from . import sagemaker_workforce as sagemaker_workforce
    from . import sagemaker_workteam as sagemaker_workteam
    from . import savingsplans_savings_plan as savingsplans_savings_plan
    from . import scheduler_schedule as scheduler_schedule
    from . import scheduler_schedule_group as scheduler_schedule_group
    from . import schemas_discoverer as schemas_discoverer
    from . import schemas_registry as schemas_registry
    from . import schemas_registry_policy as schemas_registry_policy
    from . import schemas_schema as schemas_schema
    from . import secretsmanager_secret as secretsmanager_secret
    from . import secretsmanager_secret_policy as secretsmanager_secret_policy
    from . import secretsmanager_secret_rotation as secretsmanager_secret_rotation
    from . import secretsmanager_secret_version as secretsmanager_secret_version
    from . import secretsmanager_tag as secretsmanager_tag
    from . import security_group as security_group
    from . import security_group_rule as security_group_rule
    from . import securityhub_account as securityhub_account
    from . import securityhub_account_v2 as securityhub_account_v2
    from . import securityhub_action_target as securityhub_action_target
    from . import securityhub_aggregator_v2 as securityhub_aggregator_v2
    from . import securityhub_automation_rule as securityhub_automation_rule
    from . import securityhub_automation_rule_v2 as securityhub_automation_rule_v2
    from . import securityhub_configuration_policy as securityhub_configuration_policy
    from . import securityhub_configuration_policy_association as securityhub_configuration_policy_association
    from . import securityhub_connector_v2 as securityhub_connector_v2
    from . import securityhub_feature_v2 as securityhub_feature_v2
    from . import securityhub_finding_aggregator as securityhub_finding_aggregator
    from . import securityhub_insight as securityhub_insight
    from . import securityhub_invite_accepter as securityhub_invite_accepter
    from . import securityhub_member as securityhub_member
    from . import securityhub_organization_admin_account as securityhub_organization_admin_account
    from . import securityhub_organization_configuration as securityhub_organization_configuration
    from . import securityhub_product_subscription as securityhub_product_subscription
    from . import securityhub_standards_control as securityhub_standards_control
    from . import securityhub_standards_control_association as securityhub_standards_control_association
    from . import securityhub_standards_subscription as securityhub_standards_subscription
    from . import securitylake_aws_log_source as securitylake_aws_log_source
    from . import securitylake_custom_log_source as securitylake_custom_log_source
    from . import securitylake_data_lake as securitylake_data_lake
    from . import securitylake_subscriber as securitylake_subscriber
    from . import securitylake_subscriber_notification as securitylake_subscriber_notification
    from . import serverlessapplicationrepository_cloudformation_stack as serverlessapplicationrepository_cloudformation_stack
    from . import service_discovery_http_namespace as service_discovery_http_namespace
    from . import service_discovery_instance as service_discovery_instance
    from . import service_discovery_private_dns_namespace as service_discovery_private_dns_namespace
    from . import service_discovery_public_dns_namespace as service_discovery_public_dns_namespace
    from . import service_discovery_service as service_discovery_service
    from . import servicecatalog_budget_resource_association as servicecatalog_budget_resource_association
    from . import servicecatalog_constraint as servicecatalog_constraint
    from . import servicecatalog_organizations_access as servicecatalog_organizations_access
    from . import servicecatalog_portfolio as servicecatalog_portfolio
    from . import servicecatalog_portfolio_share as servicecatalog_portfolio_share
    from . import servicecatalog_principal_portfolio_association as servicecatalog_principal_portfolio_association
    from . import servicecatalog_product as servicecatalog_product
    from . import servicecatalog_product_portfolio_association as servicecatalog_product_portfolio_association
    from . import servicecatalog_provisioned_product as servicecatalog_provisioned_product
    from . import servicecatalog_provisioning_artifact as servicecatalog_provisioning_artifact
    from . import servicecatalog_service_action as servicecatalog_service_action
    from . import servicecatalog_tag_option as servicecatalog_tag_option
    from . import servicecatalog_tag_option_resource_association as servicecatalog_tag_option_resource_association
    from . import servicecatalogappregistry_application as servicecatalogappregistry_application
    from . import servicecatalogappregistry_attribute_group as servicecatalogappregistry_attribute_group
    from . import servicecatalogappregistry_attribute_group_association as servicecatalogappregistry_attribute_group_association
    from . import servicequotas_auto_management as servicequotas_auto_management
    from . import servicequotas_service_quota as servicequotas_service_quota
    from . import servicequotas_template as servicequotas_template
    from . import servicequotas_template_association as servicequotas_template_association
    from . import ses_active_receipt_rule_set as ses_active_receipt_rule_set
    from . import ses_configuration_set as ses_configuration_set
    from . import ses_domain_dkim as ses_domain_dkim
    from . import ses_domain_identity as ses_domain_identity
    from . import ses_domain_identity_verification as ses_domain_identity_verification
    from . import ses_domain_mail_from as ses_domain_mail_from
    from . import ses_email_identity as ses_email_identity
    from . import ses_event_destination as ses_event_destination
    from . import ses_identity_notification_topic as ses_identity_notification_topic
    from . import ses_identity_policy as ses_identity_policy
    from . import ses_receipt_filter as ses_receipt_filter
    from . import ses_receipt_rule as ses_receipt_rule
    from . import ses_receipt_rule_set as ses_receipt_rule_set
    from . import ses_template as ses_template
    from . import sesv2_account_suppression_attributes as sesv2_account_suppression_attributes
    from . import sesv2_account_vdm_attributes as sesv2_account_vdm_attributes
    from . import sesv2_configuration_set as sesv2_configuration_set
    from . import sesv2_configuration_set_event_destination as sesv2_configuration_set_event_destination
    from . import sesv2_contact_list as sesv2_contact_list
    from . import sesv2_dedicated_ip_assignment as sesv2_dedicated_ip_assignment
    from . import sesv2_dedicated_ip_pool as sesv2_dedicated_ip_pool
    from . import sesv2_email_identity as sesv2_email_identity
    from . import sesv2_email_identity_feedback_attributes as sesv2_email_identity_feedback_attributes
    from . import sesv2_email_identity_mail_from_attributes as sesv2_email_identity_mail_from_attributes
    from . import sesv2_email_identity_policy as sesv2_email_identity_policy
    from . import sesv2_multi_region_endpoint as sesv2_multi_region_endpoint
    from . import sesv2_tenant as sesv2_tenant
    from . import sesv2_tenant_resource_association as sesv2_tenant_resource_association
    from . import sfn_activity as sfn_activity
    from . import sfn_alias as sfn_alias
    from . import sfn_state_machine as sfn_state_machine
    from . import shield_application_layer_automatic_response as shield_application_layer_automatic_response
    from . import shield_drt_access_log_bucket_association as shield_drt_access_log_bucket_association
    from . import shield_drt_access_role_arn_association as shield_drt_access_role_arn_association
    from . import shield_proactive_engagement as shield_proactive_engagement
    from . import shield_protection as shield_protection
    from . import shield_protection_group as shield_protection_group
    from . import shield_protection_health_check_association as shield_protection_health_check_association
    from . import shield_subscription as shield_subscription
    from . import signer_signing_job as signer_signing_job
    from . import signer_signing_profile as signer_signing_profile
    from . import signer_signing_profile_permission as signer_signing_profile_permission
    from . import snapshot_create_volume_permission as snapshot_create_volume_permission
    from . import sns_platform_application as sns_platform_application
    from . import sns_sms_preferences as sns_sms_preferences
    from . import sns_topic as sns_topic
    from . import sns_topic_data_protection_policy as sns_topic_data_protection_policy
    from . import sns_topic_policy as sns_topic_policy
    from . import sns_topic_subscription as sns_topic_subscription
    from . import spot_datafeed_subscription as spot_datafeed_subscription
    from . import spot_fleet_request as spot_fleet_request
    from . import spot_instance_request as spot_instance_request
    from . import sqs_queue as sqs_queue
    from . import sqs_queue_policy as sqs_queue_policy
    from . import sqs_queue_redrive_allow_policy as sqs_queue_redrive_allow_policy
    from . import sqs_queue_redrive_policy as sqs_queue_redrive_policy
    from . import ssm_activation as ssm_activation
    from . import ssm_association as ssm_association
    from . import ssm_default_patch_baseline as ssm_default_patch_baseline
    from . import ssm_document as ssm_document
    from . import ssm_maintenance_window as ssm_maintenance_window
    from . import ssm_maintenance_window_target as ssm_maintenance_window_target
    from . import ssm_maintenance_window_task as ssm_maintenance_window_task
    from . import ssm_parameter as ssm_parameter
    from . import ssm_patch_baseline as ssm_patch_baseline
    from . import ssm_patch_group as ssm_patch_group
    from . import ssm_resource_data_sync as ssm_resource_data_sync
    from . import ssm_service_setting as ssm_service_setting
    from . import ssmcontacts_contact as ssmcontacts_contact
    from . import ssmcontacts_contact_channel as ssmcontacts_contact_channel
    from . import ssmcontacts_plan as ssmcontacts_plan
    from . import ssmcontacts_rotation as ssmcontacts_rotation
    from . import ssmincidents_replication_set as ssmincidents_replication_set
    from . import ssmincidents_response_plan as ssmincidents_response_plan
    from . import ssmquicksetup_configuration_manager as ssmquicksetup_configuration_manager
    from . import ssoadmin_account_assignment as ssoadmin_account_assignment
    from . import ssoadmin_application as ssoadmin_application
    from . import ssoadmin_application_access_scope as ssoadmin_application_access_scope
    from . import ssoadmin_application_assignment as ssoadmin_application_assignment
    from . import ssoadmin_application_assignment_configuration as ssoadmin_application_assignment_configuration
    from . import ssoadmin_customer_managed_policy_attachment as ssoadmin_customer_managed_policy_attachment
    from . import ssoadmin_customer_managed_policy_attachments_exclusive as ssoadmin_customer_managed_policy_attachments_exclusive
    from . import ssoadmin_instance_access_control_attributes as ssoadmin_instance_access_control_attributes
    from . import ssoadmin_managed_policy_attachment as ssoadmin_managed_policy_attachment
    from . import ssoadmin_managed_policy_attachments_exclusive as ssoadmin_managed_policy_attachments_exclusive
    from . import ssoadmin_permission_set as ssoadmin_permission_set
    from . import ssoadmin_permission_set_inline_policy as ssoadmin_permission_set_inline_policy
    from . import ssoadmin_permissions_boundary_attachment as ssoadmin_permissions_boundary_attachment
    from . import ssoadmin_region as ssoadmin_region
    from . import ssoadmin_trusted_token_issuer as ssoadmin_trusted_token_issuer
    from . import storagegateway_cache as storagegateway_cache
    from . import storagegateway_cached_iscsi_volume as storagegateway_cached_iscsi_volume
    from . import storagegateway_file_system_association as storagegateway_file_system_association
    from . import storagegateway_gateway as storagegateway_gateway
    from . import storagegateway_nfs_file_share as storagegateway_nfs_file_share
    from . import storagegateway_smb_file_share as storagegateway_smb_file_share
    from . import storagegateway_stored_iscsi_volume as storagegateway_stored_iscsi_volume
    from . import storagegateway_tape_pool as storagegateway_tape_pool
    from . import storagegateway_upload_buffer as storagegateway_upload_buffer
    from . import storagegateway_working_storage as storagegateway_working_storage
    from . import subnet as subnet
    from . import swf_domain as swf_domain
    from . import synthetics_canary as synthetics_canary
    from . import synthetics_group as synthetics_group
    from . import synthetics_group_association as synthetics_group_association
    from . import timestreaminfluxdb_db_backup as timestreaminfluxdb_db_backup
    from . import timestreaminfluxdb_db_cluster as timestreaminfluxdb_db_cluster
    from . import timestreaminfluxdb_db_instance as timestreaminfluxdb_db_instance
    from . import timestreamquery_scheduled_query as timestreamquery_scheduled_query
    from . import timestreamwrite_database as timestreamwrite_database
    from . import timestreamwrite_table as timestreamwrite_table
    from . import transcribe_language_model as transcribe_language_model
    from . import transcribe_medical_vocabulary as transcribe_medical_vocabulary
    from . import transcribe_vocabulary as transcribe_vocabulary
    from . import transcribe_vocabulary_filter as transcribe_vocabulary_filter
    from . import transfer_access as transfer_access
    from . import transfer_agreement as transfer_agreement
    from . import transfer_certificate as transfer_certificate
    from . import transfer_connector as transfer_connector
    from . import transfer_host_key as transfer_host_key
    from . import transfer_profile as transfer_profile
    from . import transfer_server as transfer_server
    from . import transfer_ssh_key as transfer_ssh_key
    from . import transfer_tag as transfer_tag
    from . import transfer_user as transfer_user
    from . import transfer_web_app as transfer_web_app
    from . import transfer_web_app_customization as transfer_web_app_customization
    from . import transfer_workflow as transfer_workflow
    from . import uxc_account_customizations as uxc_account_customizations
    from . import verifiedaccess_endpoint as verifiedaccess_endpoint
    from . import verifiedaccess_group as verifiedaccess_group
    from . import verifiedaccess_instance as verifiedaccess_instance
    from . import verifiedaccess_instance_logging_configuration as verifiedaccess_instance_logging_configuration
    from . import verifiedaccess_instance_trust_provider_attachment as verifiedaccess_instance_trust_provider_attachment
    from . import verifiedaccess_trust_provider as verifiedaccess_trust_provider
    from . import verifiedpermissions_identity_source as verifiedpermissions_identity_source
    from . import verifiedpermissions_policy as verifiedpermissions_policy
    from . import verifiedpermissions_policy_store as verifiedpermissions_policy_store
    from . import verifiedpermissions_policy_template as verifiedpermissions_policy_template
    from . import verifiedpermissions_schema as verifiedpermissions_schema
    from . import volume_attachment as volume_attachment
    from . import vpc as vpc
    from . import vpc_block_public_access_exclusion as vpc_block_public_access_exclusion
    from . import vpc_block_public_access_options as vpc_block_public_access_options
    from . import vpc_dhcp_options as vpc_dhcp_options
    from . import vpc_dhcp_options_association as vpc_dhcp_options_association
    from . import vpc_encryption_control as vpc_encryption_control
    from . import vpc_endpoint as vpc_endpoint
    from . import vpc_endpoint_connection_accepter as vpc_endpoint_connection_accepter
    from . import vpc_endpoint_connection_notification as vpc_endpoint_connection_notification
    from . import vpc_endpoint_policy as vpc_endpoint_policy
    from . import vpc_endpoint_private_dns as vpc_endpoint_private_dns
    from . import vpc_endpoint_route_table_association as vpc_endpoint_route_table_association
    from . import vpc_endpoint_security_group_association as vpc_endpoint_security_group_association
    from . import vpc_endpoint_service as vpc_endpoint_service
    from . import vpc_endpoint_service_allowed_principal as vpc_endpoint_service_allowed_principal
    from . import vpc_endpoint_service_private_dns_verification as vpc_endpoint_service_private_dns_verification
    from . import vpc_endpoint_subnet_association as vpc_endpoint_subnet_association
    from . import vpc_ipam as vpc_ipam
    from . import vpc_ipam_organization_admin_account as vpc_ipam_organization_admin_account
    from . import vpc_ipam_pool as vpc_ipam_pool
    from . import vpc_ipam_pool_cidr as vpc_ipam_pool_cidr
    from . import vpc_ipam_pool_cidr_allocation as vpc_ipam_pool_cidr_allocation
    from . import vpc_ipam_preview_next_cidr as vpc_ipam_preview_next_cidr
    from . import vpc_ipam_resource_discovery as vpc_ipam_resource_discovery
    from . import vpc_ipam_resource_discovery_association as vpc_ipam_resource_discovery_association
    from . import vpc_ipam_scope as vpc_ipam_scope
    from . import vpc_ipv4_cidr_block_association as vpc_ipv4_cidr_block_association
    from . import vpc_ipv6_cidr_block_association as vpc_ipv6_cidr_block_association
    from . import vpc_network_performance_metric_subscription as vpc_network_performance_metric_subscription
    from . import vpc_peering_connection as vpc_peering_connection
    from . import vpc_peering_connection_accepter as vpc_peering_connection_accepter
    from . import vpc_peering_connection_options as vpc_peering_connection_options
    from . import vpc_route_server as vpc_route_server
    from . import vpc_route_server_endpoint as vpc_route_server_endpoint
    from . import vpc_route_server_peer as vpc_route_server_peer
    from . import vpc_route_server_propagation as vpc_route_server_propagation
    from . import vpc_route_server_vpc_association as vpc_route_server_vpc_association
    from . import vpc_security_group_egress_rule as vpc_security_group_egress_rule
    from . import vpc_security_group_ingress_rule as vpc_security_group_ingress_rule
    from . import vpc_security_group_rules_exclusive as vpc_security_group_rules_exclusive
    from . import vpc_security_group_vpc_association as vpc_security_group_vpc_association
    from . import vpclattice_access_log_subscription as vpclattice_access_log_subscription
    from . import vpclattice_auth_policy as vpclattice_auth_policy
    from . import vpclattice_domain_verification as vpclattice_domain_verification
    from . import vpclattice_listener as vpclattice_listener
    from . import vpclattice_listener_rule as vpclattice_listener_rule
    from . import vpclattice_resource_configuration as vpclattice_resource_configuration
    from . import vpclattice_resource_gateway as vpclattice_resource_gateway
    from . import vpclattice_resource_policy as vpclattice_resource_policy
    from . import vpclattice_service as vpclattice_service
    from . import vpclattice_service_network as vpclattice_service_network
    from . import vpclattice_service_network_resource_association as vpclattice_service_network_resource_association
    from . import vpclattice_service_network_service_association as vpclattice_service_network_service_association
    from . import vpclattice_service_network_vpc_association as vpclattice_service_network_vpc_association
    from . import vpclattice_target_group as vpclattice_target_group
    from . import vpclattice_target_group_attachment as vpclattice_target_group_attachment
    from . import vpn_concentrator as vpn_concentrator
    from . import vpn_connection as vpn_connection
    from . import vpn_connection_route as vpn_connection_route
    from . import vpn_gateway as vpn_gateway
    from . import vpn_gateway_attachment as vpn_gateway_attachment
    from . import vpn_gateway_route_propagation as vpn_gateway_route_propagation
    from . import waf_byte_match_set as waf_byte_match_set
    from . import waf_geo_match_set as waf_geo_match_set
    from . import waf_ipset as waf_ipset
    from . import waf_rate_based_rule as waf_rate_based_rule
    from . import waf_regex_match_set as waf_regex_match_set
    from . import waf_regex_pattern_set as waf_regex_pattern_set
    from . import waf_rule as waf_rule
    from . import waf_rule_group as waf_rule_group
    from . import waf_size_constraint_set as waf_size_constraint_set
    from . import waf_sql_injection_match_set as waf_sql_injection_match_set
    from . import waf_web_acl as waf_web_acl
    from . import waf_xss_match_set as waf_xss_match_set
    from . import wafregional_byte_match_set as wafregional_byte_match_set
    from . import wafregional_geo_match_set as wafregional_geo_match_set
    from . import wafregional_ipset as wafregional_ipset
    from . import wafregional_rate_based_rule as wafregional_rate_based_rule
    from . import wafregional_regex_match_set as wafregional_regex_match_set
    from . import wafregional_regex_pattern_set as wafregional_regex_pattern_set
    from . import wafregional_rule as wafregional_rule
    from . import wafregional_rule_group as wafregional_rule_group
    from . import wafregional_size_constraint_set as wafregional_size_constraint_set
    from . import wafregional_sql_injection_match_set as wafregional_sql_injection_match_set
    from . import wafregional_web_acl as wafregional_web_acl
    from . import wafregional_web_acl_association as wafregional_web_acl_association
    from . import wafregional_xss_match_set as wafregional_xss_match_set
    from . import wafv2_api_key as wafv2_api_key
    from . import wafv2_ip_set as wafv2_ip_set
    from . import wafv2_regex_pattern_set as wafv2_regex_pattern_set
    from . import wafv2_rule_group as wafv2_rule_group
    from . import wafv2_web_acl as wafv2_web_acl
    from . import wafv2_web_acl_association as wafv2_web_acl_association
    from . import wafv2_web_acl_logging_configuration as wafv2_web_acl_logging_configuration
    from . import wafv2_web_acl_rule as wafv2_web_acl_rule
    from . import wafv2_web_acl_rule_group_association as wafv2_web_acl_rule_group_association
    from . import workmail_default_domain as workmail_default_domain
    from . import workmail_domain as workmail_domain
    from . import workmail_group as workmail_group
    from . import workmail_organization as workmail_organization
    from . import workmail_user as workmail_user
    from . import workspaces_connection_alias as workspaces_connection_alias
    from . import workspaces_directory as workspaces_directory
    from . import workspaces_ip_group as workspaces_ip_group
    from . import workspaces_pool as workspaces_pool
    from . import workspaces_workspace as workspaces_workspace
    from . import workspacesweb_browser_settings as workspacesweb_browser_settings
    from . import workspacesweb_browser_settings_association as workspacesweb_browser_settings_association
    from . import workspacesweb_data_protection_settings as workspacesweb_data_protection_settings
    from . import workspacesweb_data_protection_settings_association as workspacesweb_data_protection_settings_association
    from . import workspacesweb_identity_provider as workspacesweb_identity_provider
    from . import workspacesweb_ip_access_settings as workspacesweb_ip_access_settings
    from . import workspacesweb_ip_access_settings_association as workspacesweb_ip_access_settings_association
    from . import workspacesweb_network_settings as workspacesweb_network_settings
    from . import workspacesweb_network_settings_association as workspacesweb_network_settings_association
    from . import workspacesweb_portal as workspacesweb_portal
    from . import workspacesweb_session_logger as workspacesweb_session_logger
    from . import workspacesweb_session_logger_association as workspacesweb_session_logger_association
    from . import workspacesweb_trust_store as workspacesweb_trust_store
    from . import workspacesweb_trust_store_association as workspacesweb_trust_store_association
    from . import workspacesweb_user_access_logging_settings as workspacesweb_user_access_logging_settings
    from . import workspacesweb_user_access_logging_settings_association as workspacesweb_user_access_logging_settings_association
    from . import workspacesweb_user_settings as workspacesweb_user_settings
    from . import workspacesweb_user_settings_association as workspacesweb_user_settings_association
    from . import xray_encryption_config as xray_encryption_config
    from . import xray_group as xray_group
    from . import xray_indexing_rule as xray_indexing_rule
    from . import xray_resource_policy as xray_resource_policy
    from . import xray_sampling_rule as xray_sampling_rule
    from . import xray_trace_segment_destination as xray_trace_segment_destination

publication.publish()

_SUBMODULES = {
    "accessanalyzer_analyzer",
    "accessanalyzer_archive_rule",
    "account_alternate_contact",
    "account_primary_contact",
    "account_region",
    "accountaccess_application",
    "accountaccess_entitlement",
    "acm_certificate",
    "acm_certificate_validation",
    "acmpca_certificate",
    "acmpca_certificate_authority",
    "acmpca_certificate_authority_certificate",
    "acmpca_permission",
    "acmpca_policy",
    "agentregistry_registry",
    "alb",
    "alb_listener",
    "alb_listener_certificate",
    "alb_listener_rule",
    "alb_target_group",
    "alb_target_group_attachment",
    "ami",
    "ami_copy",
    "ami_from_instance",
    "ami_launch_permission",
    "amplify_app",
    "amplify_backend_environment",
    "amplify_branch",
    "amplify_domain_association",
    "amplify_webhook",
    "api_gateway_account",
    "api_gateway_api_key",
    "api_gateway_authorizer",
    "api_gateway_base_path_mapping",
    "api_gateway_client_certificate",
    "api_gateway_deployment",
    "api_gateway_documentation_part",
    "api_gateway_documentation_version",
    "api_gateway_domain_name",
    "api_gateway_domain_name_access_association",
    "api_gateway_gateway_response",
    "api_gateway_integration",
    "api_gateway_integration_response",
    "api_gateway_method",
    "api_gateway_method_response",
    "api_gateway_method_settings",
    "api_gateway_model",
    "api_gateway_request_validator",
    "api_gateway_resource",
    "api_gateway_rest_api",
    "api_gateway_rest_api_policy",
    "api_gateway_rest_api_put",
    "api_gateway_stage",
    "api_gateway_usage_plan",
    "api_gateway_usage_plan_key",
    "api_gateway_vpc_link",
    "apigatewayv2_api",
    "apigatewayv2_api_mapping",
    "apigatewayv2_authorizer",
    "apigatewayv2_deployment",
    "apigatewayv2_domain_name",
    "apigatewayv2_integration",
    "apigatewayv2_integration_response",
    "apigatewayv2_model",
    "apigatewayv2_route",
    "apigatewayv2_route_response",
    "apigatewayv2_routing_rule",
    "apigatewayv2_stage",
    "apigatewayv2_vpc_link",
    "app_cookie_stickiness_policy",
    "appautoscaling_policy",
    "appautoscaling_scheduled_action",
    "appautoscaling_target",
    "appconfig_application",
    "appconfig_configuration_profile",
    "appconfig_deployment",
    "appconfig_deployment_strategy",
    "appconfig_environment",
    "appconfig_extension",
    "appconfig_extension_association",
    "appconfig_hosted_configuration_version",
    "appfabric_app_authorization",
    "appfabric_app_authorization_connection",
    "appfabric_app_bundle",
    "appfabric_ingestion",
    "appfabric_ingestion_destination",
    "appflow_connector_profile",
    "appflow_flow",
    "appintegrations_data_integration",
    "appintegrations_event_integration",
    "applicationinsights_application",
    "appmesh_gateway_route",
    "appmesh_mesh",
    "appmesh_route",
    "appmesh_virtual_gateway",
    "appmesh_virtual_node",
    "appmesh_virtual_router",
    "appmesh_virtual_service",
    "apprunner_auto_scaling_configuration_version",
    "apprunner_connection",
    "apprunner_custom_domain_association",
    "apprunner_default_auto_scaling_configuration_version",
    "apprunner_deployment",
    "apprunner_observability_configuration",
    "apprunner_service",
    "apprunner_vpc_connector",
    "apprunner_vpc_ingress_connection",
    "appstream_directory_config",
    "appstream_fleet",
    "appstream_fleet_stack_association",
    "appstream_image_builder",
    "appstream_stack",
    "appstream_user",
    "appstream_user_stack_association",
    "appsync_api",
    "appsync_api_cache",
    "appsync_api_key",
    "appsync_channel_namespace",
    "appsync_datasource",
    "appsync_domain_name",
    "appsync_domain_name_api_association",
    "appsync_function",
    "appsync_graphql_api",
    "appsync_resolver",
    "appsync_source_api_association",
    "appsync_type",
    "arcregionswitch_plan",
    "arczonalshift_autoshift_observer_notification_status",
    "arczonalshift_zonal_autoshift_configuration",
    "athena_capacity_reservation",
    "athena_data_catalog",
    "athena_database",
    "athena_named_query",
    "athena_prepared_statement",
    "athena_workgroup",
    "auditmanager_account_registration",
    "auditmanager_assessment",
    "auditmanager_assessment_delegation",
    "auditmanager_assessment_report",
    "auditmanager_control",
    "auditmanager_framework",
    "auditmanager_framework_share",
    "auditmanager_organization_admin_account_registration",
    "autoscaling_attachment",
    "autoscaling_group",
    "autoscaling_group_tag",
    "autoscaling_lifecycle_hook",
    "autoscaling_notification",
    "autoscaling_policy",
    "autoscaling_schedule",
    "autoscaling_traffic_source_attachment",
    "autoscalingplans_scaling_plan",
    "backup_framework",
    "backup_global_settings",
    "backup_logically_air_gapped_vault",
    "backup_plan",
    "backup_region_settings",
    "backup_report_plan",
    "backup_restore_testing_plan",
    "backup_restore_testing_selection",
    "backup_selection",
    "backup_vault",
    "backup_vault_lock_configuration",
    "backup_vault_notifications",
    "backup_vault_policy",
    "batch_compute_environment",
    "batch_job_definition",
    "batch_job_queue",
    "batch_scheduling_policy",
    "bcmdataexports_export",
    "bedrock_custom_model",
    "bedrock_enforced_guardrail_configuration",
    "bedrock_evaluation_job",
    "bedrock_foundation_model_agreement",
    "bedrock_guardrail",
    "bedrock_guardrail_resource_policy",
    "bedrock_guardrail_version",
    "bedrock_inference_profile",
    "bedrock_model_invocation_job",
    "bedrock_model_invocation_logging_configuration",
    "bedrock_provisioned_model_throughput",
    "bedrock_use_case_for_model_access",
    "bedrockagent_agent",
    "bedrockagent_agent_action_group",
    "bedrockagent_agent_alias",
    "bedrockagent_agent_collaborator",
    "bedrockagent_agent_knowledge_base_association",
    "bedrockagent_data_source",
    "bedrockagent_flow",
    "bedrockagent_knowledge_base",
    "bedrockagent_prompt",
    "bedrockagentcore_agent_runtime",
    "bedrockagentcore_agent_runtime_endpoint",
    "bedrockagentcore_api_key_credential_provider",
    "bedrockagentcore_browser",
    "bedrockagentcore_browser_profile",
    "bedrockagentcore_code_interpreter",
    "bedrockagentcore_evaluator",
    "bedrockagentcore_gateway",
    "bedrockagentcore_gateway_rule",
    "bedrockagentcore_gateway_target",
    "bedrockagentcore_harness",
    "bedrockagentcore_memory",
    "bedrockagentcore_memory_strategy",
    "bedrockagentcore_oauth2_credential_provider",
    "bedrockagentcore_online_evaluation_config",
    "bedrockagentcore_policy",
    "bedrockagentcore_policy_engine",
    "bedrockagentcore_registry",
    "bedrockagentcore_resource_policy",
    "bedrockagentcore_token_vault_cmk",
    "bedrockagentcore_workload_identity",
    "bedrockdataautomation_blueprint",
    "bedrockdataautomation_library",
    "bedrockdataautomation_project",
    "billing_view",
    "budgets_budget",
    "budgets_budget_action",
    "ce_anomaly_monitor",
    "ce_anomaly_subscription",
    "ce_cost_allocation_tag",
    "ce_cost_category",
    "chatbot_slack_channel_configuration",
    "chatbot_teams_channel_configuration",
    "chime_voice_connector",
    "chime_voice_connector_group",
    "chime_voice_connector_logging",
    "chime_voice_connector_origination",
    "chime_voice_connector_streaming",
    "chime_voice_connector_termination",
    "chime_voice_connector_termination_credentials",
    "chimesdkmediapipelines_media_insights_pipeline_configuration",
    "chimesdkvoice_global_settings",
    "chimesdkvoice_sip_media_application",
    "chimesdkvoice_sip_rule",
    "chimesdkvoice_voice_profile_domain",
    "cleanrooms_collaboration",
    "cleanrooms_configured_table",
    "cleanrooms_membership",
    "cloud9_environment_ec2",
    "cloud9_environment_membership",
    "cloudcontrolapi_resource",
    "cloudformation_stack",
    "cloudformation_stack_instances",
    "cloudformation_stack_set",
    "cloudformation_stack_set_instance",
    "cloudformation_type",
    "cloudfront_anycast_ip_list",
    "cloudfront_cache_policy",
    "cloudfront_connection_function",
    "cloudfront_connection_group",
    "cloudfront_continuous_deployment_policy",
    "cloudfront_distribution",
    "cloudfront_distribution_tenant",
    "cloudfront_field_level_encryption_config",
    "cloudfront_field_level_encryption_profile",
    "cloudfront_function",
    "cloudfront_key_group",
    "cloudfront_key_value_store",
    "cloudfront_monitoring_subscription",
    "cloudfront_multitenant_distribution",
    "cloudfront_origin_access_control",
    "cloudfront_origin_access_identity",
    "cloudfront_origin_request_policy",
    "cloudfront_public_key",
    "cloudfront_realtime_log_config",
    "cloudfront_response_headers_policy",
    "cloudfront_trust_store",
    "cloudfront_vpc_origin",
    "cloudfrontkeyvaluestore_key",
    "cloudfrontkeyvaluestore_keys_exclusive",
    "cloudhsm_v2_cluster",
    "cloudhsm_v2_hsm",
    "cloudsearch_domain",
    "cloudsearch_domain_service_access_policy",
    "cloudtrail",
    "cloudtrail_event_data_store",
    "cloudtrail_organization_delegated_admin_account",
    "cloudwatch_alarm_mute_rule",
    "cloudwatch_composite_alarm",
    "cloudwatch_contributor_insight_rule",
    "cloudwatch_contributor_managed_insight_rule",
    "cloudwatch_dashboard",
    "cloudwatch_event_api_destination",
    "cloudwatch_event_archive",
    "cloudwatch_event_bus",
    "cloudwatch_event_bus_policy",
    "cloudwatch_event_connection",
    "cloudwatch_event_endpoint",
    "cloudwatch_event_permission",
    "cloudwatch_event_rule",
    "cloudwatch_event_target",
    "cloudwatch_log_account_policy",
    "cloudwatch_log_anomaly_detector",
    "cloudwatch_log_data_protection_policy",
    "cloudwatch_log_delivery",
    "cloudwatch_log_delivery_destination",
    "cloudwatch_log_delivery_destination_policy",
    "cloudwatch_log_delivery_source",
    "cloudwatch_log_destination",
    "cloudwatch_log_destination_policy",
    "cloudwatch_log_group",
    "cloudwatch_log_index_policy",
    "cloudwatch_log_metric_filter",
    "cloudwatch_log_resource_policy",
    "cloudwatch_log_s3_table_integration_source",
    "cloudwatch_log_storage_tier_policy",
    "cloudwatch_log_stream",
    "cloudwatch_log_subscription_filter",
    "cloudwatch_log_transformer",
    "cloudwatch_metric_alarm",
    "cloudwatch_metric_stream",
    "cloudwatch_otel_enrichment",
    "cloudwatch_query_definition",
    "cloudwatch_resource_metrics_configuration",
    "cloudwatchomni_access_grant",
    "cloudwatchomni_access_profile",
    "cloudwatchomni_alert",
    "cloudwatchomni_dashboard",
    "cloudwatchomni_domain",
    "cloudwatchomni_organization_access_grant",
    "cloudwatchomni_organization_domain",
    "cloudwatchomni_space",
    "cloudwatchomni_view",
    "codeartifact_domain",
    "codeartifact_domain_permissions_policy",
    "codeartifact_repository",
    "codeartifact_repository_permissions_policy",
    "codebuild_fleet",
    "codebuild_project",
    "codebuild_report_group",
    "codebuild_resource_policy",
    "codebuild_source_credential",
    "codebuild_webhook",
    "codecatalyst_dev_environment",
    "codecatalyst_project",
    "codecatalyst_source_repository",
    "codecommit_approval_rule_template",
    "codecommit_approval_rule_template_association",
    "codecommit_repository",
    "codecommit_trigger",
    "codeconnections_connection",
    "codeconnections_host",
    "codedeploy_app",
    "codedeploy_deployment_config",
    "codedeploy_deployment_group",
    "codeguruprofiler_profiling_group",
    "codegurureviewer_repository_association",
    "codepipeline",
    "codepipeline_custom_action_type",
    "codepipeline_webhook",
    "codestarconnections_connection",
    "codestarconnections_host",
    "codestarnotifications_notification_rule",
    "cognito_identity_pool",
    "cognito_identity_pool_provider_principal_tag",
    "cognito_identity_pool_roles_attachment",
    "cognito_identity_provider",
    "cognito_log_delivery_configuration",
    "cognito_managed_login_branding",
    "cognito_managed_user_pool_client",
    "cognito_resource_server",
    "cognito_risk_configuration",
    "cognito_user",
    "cognito_user_group",
    "cognito_user_in_group",
    "cognito_user_pool",
    "cognito_user_pool_client",
    "cognito_user_pool_domain",
    "cognito_user_pool_ui_customization",
    "comprehend_document_classifier",
    "comprehend_entity_recognizer",
    "computeoptimizer_enrollment_status",
    "computeoptimizer_recommendation_preferences",
    "config_aggregate_authorization",
    "config_config_rule",
    "config_configuration_aggregator",
    "config_configuration_recorder",
    "config_configuration_recorder_status",
    "config_conformance_pack",
    "config_connector",
    "config_delivery_channel",
    "config_organization_conformance_pack",
    "config_organization_custom_policy_rule",
    "config_organization_custom_rule",
    "config_organization_managed_rule",
    "config_remediation_configuration",
    "config_retention_configuration",
    "connect_bot_association",
    "connect_contact_flow",
    "connect_contact_flow_module",
    "connect_hours_of_operation",
    "connect_instance",
    "connect_instance_storage_config",
    "connect_lambda_function_association",
    "connect_phone_number",
    "connect_phone_number_contact_flow_association",
    "connect_queue",
    "connect_quick_connect",
    "connect_routing_profile",
    "connect_security_profile",
    "connect_user",
    "connect_user_hierarchy_group",
    "connect_user_hierarchy_structure",
    "connect_vocabulary",
    "continuum_collector",
    "continuum_integration",
    "controltower_baseline",
    "controltower_control",
    "controltower_landing_zone",
    "costoptimizationhub_enrollment_status",
    "costoptimizationhub_preferences",
    "cur_report_definition",
    "customer_gateway",
    "customerprofiles_domain",
    "customerprofiles_profile",
    "data_aws_account_primary_contact",
    "data_aws_account_regions",
    "data_aws_accountaccess_application",
    "data_aws_accountaccess_entitlements",
    "data_aws_acm_certificate",
    "data_aws_acmpca_certificate",
    "data_aws_acmpca_certificate_authority",
    "data_aws_agentregistry_registry",
    "data_aws_alb",
    "data_aws_alb_listener",
    "data_aws_alb_target_group",
    "data_aws_ami",
    "data_aws_ami_ids",
    "data_aws_api_gateway_api_key",
    "data_aws_api_gateway_api_keys",
    "data_aws_api_gateway_authorizer",
    "data_aws_api_gateway_authorizers",
    "data_aws_api_gateway_domain_name",
    "data_aws_api_gateway_export",
    "data_aws_api_gateway_resource",
    "data_aws_api_gateway_rest_api",
    "data_aws_api_gateway_sdk",
    "data_aws_api_gateway_vpc_link",
    "data_aws_apigatewayv2_api",
    "data_aws_apigatewayv2_apis",
    "data_aws_apigatewayv2_export",
    "data_aws_apigatewayv2_vpc_link",
    "data_aws_appconfig_application",
    "data_aws_appconfig_configuration_profile",
    "data_aws_appconfig_configuration_profiles",
    "data_aws_appconfig_environment",
    "data_aws_appconfig_environments",
    "data_aws_appintegrations_event_integration",
    "data_aws_appmesh_gateway_route",
    "data_aws_appmesh_mesh",
    "data_aws_appmesh_route",
    "data_aws_appmesh_virtual_gateway",
    "data_aws_appmesh_virtual_node",
    "data_aws_appmesh_virtual_router",
    "data_aws_appmesh_virtual_service",
    "data_aws_apprunner_hosted_zone_id",
    "data_aws_appstream_image",
    "data_aws_arcregionswitch_plan",
    "data_aws_arcregionswitch_route53_health_checks",
    "data_aws_arn",
    "data_aws_athena_named_query",
    "data_aws_auditmanager_control",
    "data_aws_auditmanager_framework",
    "data_aws_autoscaling_group",
    "data_aws_autoscaling_groups",
    "data_aws_availability_zone",
    "data_aws_availability_zones",
    "data_aws_backup_framework",
    "data_aws_backup_plan",
    "data_aws_backup_report_plan",
    "data_aws_backup_selection",
    "data_aws_backup_vault",
    "data_aws_batch_compute_environment",
    "data_aws_batch_job_definition",
    "data_aws_batch_job_queue",
    "data_aws_batch_scheduling_policy",
    "data_aws_bedrock_custom_model",
    "data_aws_bedrock_custom_models",
    "data_aws_bedrock_foundation_model",
    "data_aws_bedrock_foundation_model_agreement_offers",
    "data_aws_bedrock_foundation_models",
    "data_aws_bedrock_inference_profile",
    "data_aws_bedrock_inference_profiles",
    "data_aws_bedrock_use_case_for_model_access",
    "data_aws_bedrockagent_agent_versions",
    "data_aws_billing_service_account",
    "data_aws_billing_views",
    "data_aws_budgets_budget",
    "data_aws_caller_identity",
    "data_aws_canonical_user_id",
    "data_aws_ce_cost_category",
    "data_aws_ce_tags",
    "data_aws_chatbot_slack_workspace",
    "data_aws_cloudcontrolapi_resource",
    "data_aws_cloudformation_export",
    "data_aws_cloudformation_stack",
    "data_aws_cloudformation_type",
    "data_aws_cloudfront_cache_policy",
    "data_aws_cloudfront_connection_group",
    "data_aws_cloudfront_distribution",
    "data_aws_cloudfront_distribution_tenant",
    "data_aws_cloudfront_function",
    "data_aws_cloudfront_log_delivery_canonical_user_id",
    "data_aws_cloudfront_origin_access_control",
    "data_aws_cloudfront_origin_access_identities",
    "data_aws_cloudfront_origin_access_identity",
    "data_aws_cloudfront_origin_request_policy",
    "data_aws_cloudfront_realtime_log_config",
    "data_aws_cloudfront_response_headers_policy",
    "data_aws_cloudhsm_v2_cluster",
    "data_aws_cloudtrail_service_account",
    "data_aws_cloudwatch_contributor_managed_insight_rules",
    "data_aws_cloudwatch_event_bus",
    "data_aws_cloudwatch_event_buses",
    "data_aws_cloudwatch_event_connection",
    "data_aws_cloudwatch_event_source",
    "data_aws_cloudwatch_log_data_protection_policy_document",
    "data_aws_cloudwatch_log_group",
    "data_aws_cloudwatch_log_groups",
    "data_aws_codeartifact_authorization_token",
    "data_aws_codeartifact_repository_endpoint",
    "data_aws_codebuild_fleet",
    "data_aws_codecatalyst_dev_environment",
    "data_aws_codecommit_approval_rule_template",
    "data_aws_codecommit_repository",
    "data_aws_codeguruprofiler_profiling_group",
    "data_aws_codestarconnections_connection",
    "data_aws_cognito_identity_pool",
    "data_aws_cognito_user_group",
    "data_aws_cognito_user_groups",
    "data_aws_cognito_user_pool",
    "data_aws_cognito_user_pool_client",
    "data_aws_cognito_user_pool_clients",
    "data_aws_cognito_user_pool_signing_certificate",
    "data_aws_cognito_user_pools",
    "data_aws_connect_bot_association",
    "data_aws_connect_contact_flow",
    "data_aws_connect_contact_flow_module",
    "data_aws_connect_hours_of_operation",
    "data_aws_connect_instance",
    "data_aws_connect_instance_storage_config",
    "data_aws_connect_lambda_function_association",
    "data_aws_connect_prompt",
    "data_aws_connect_queue",
    "data_aws_connect_quick_connect",
    "data_aws_connect_routing_profile",
    "data_aws_connect_security_profile",
    "data_aws_connect_user",
    "data_aws_connect_user_hierarchy_group",
    "data_aws_connect_user_hierarchy_structure",
    "data_aws_connect_vocabulary",
    "data_aws_controltower_controls",
    "data_aws_cur_report_definition",
    "data_aws_customer_gateway",
    "data_aws_datapipeline_pipeline",
    "data_aws_datapipeline_pipeline_definition",
    "data_aws_datazone_domain",
    "data_aws_datazone_environment_blueprint",
    "data_aws_db_cluster_snapshot",
    "data_aws_db_event_categories",
    "data_aws_db_instance",
    "data_aws_db_instances",
    "data_aws_db_parameter_group",
    "data_aws_db_proxy",
    "data_aws_db_snapshot",
    "data_aws_db_subnet_group",
    "data_aws_default_tags",
    "data_aws_devopsguru_notification_channel",
    "data_aws_devopsguru_resource_collection",
    "data_aws_directory_service_directory",
    "data_aws_dms_certificate",
    "data_aws_dms_endpoint",
    "data_aws_dms_replication_instance",
    "data_aws_dms_replication_subnet_group",
    "data_aws_dms_replication_task",
    "data_aws_docdb_engine_version",
    "data_aws_docdb_orderable_db_instance",
    "data_aws_dx_connection",
    "data_aws_dx_gateway",
    "data_aws_dx_location",
    "data_aws_dx_locations",
    "data_aws_dx_router_configuration",
    "data_aws_dynamodb_backups",
    "data_aws_dynamodb_table",
    "data_aws_dynamodb_table_item",
    "data_aws_dynamodb_tables",
    "data_aws_ebs_default_kms_key",
    "data_aws_ebs_encryption_by_default",
    "data_aws_ebs_snapshot",
    "data_aws_ebs_snapshot_ids",
    "data_aws_ebs_volume",
    "data_aws_ebs_volumes",
    "data_aws_ec2_capacity_block_offering",
    "data_aws_ec2_capacity_block_reservation",
    "data_aws_ec2_client_vpn_endpoint",
    "data_aws_ec2_coip_pool",
    "data_aws_ec2_coip_pools",
    "data_aws_ec2_host",
    "data_aws_ec2_hosts",
    "data_aws_ec2_instance_type",
    "data_aws_ec2_instance_type_offering",
    "data_aws_ec2_instance_type_offerings",
    "data_aws_ec2_instance_types",
    "data_aws_ec2_local_gateway",
    "data_aws_ec2_local_gateway_route_table",
    "data_aws_ec2_local_gateway_route_tables",
    "data_aws_ec2_local_gateway_virtual_interface",
    "data_aws_ec2_local_gateway_virtual_interface_group",
    "data_aws_ec2_local_gateway_virtual_interface_groups",
    "data_aws_ec2_local_gateways",
    "data_aws_ec2_managed_prefix_list",
    "data_aws_ec2_managed_prefix_lists",
    "data_aws_ec2_network_insights_analysis",
    "data_aws_ec2_network_insights_path",
    "data_aws_ec2_public_ipv4_pool",
    "data_aws_ec2_public_ipv4_pools",
    "data_aws_ec2_serial_console_access",
    "data_aws_ec2_service_link_virtual_interface",
    "data_aws_ec2_service_link_virtual_interfaces",
    "data_aws_ec2_spot_price",
    "data_aws_ec2_transit_gateway",
    "data_aws_ec2_transit_gateway_attachment",
    "data_aws_ec2_transit_gateway_attachments",
    "data_aws_ec2_transit_gateway_connect",
    "data_aws_ec2_transit_gateway_connect_peer",
    "data_aws_ec2_transit_gateway_dx_gateway_attachment",
    "data_aws_ec2_transit_gateway_multicast_domain",
    "data_aws_ec2_transit_gateway_peering_attachment",
    "data_aws_ec2_transit_gateway_peering_attachments",
    "data_aws_ec2_transit_gateway_route_table",
    "data_aws_ec2_transit_gateway_route_table_associations",
    "data_aws_ec2_transit_gateway_route_table_propagations",
    "data_aws_ec2_transit_gateway_route_table_routes",
    "data_aws_ec2_transit_gateway_route_tables",
    "data_aws_ec2_transit_gateway_vpc_attachment",
    "data_aws_ec2_transit_gateway_vpc_attachments",
    "data_aws_ec2_transit_gateway_vpn_attachment",
    "data_aws_ecr_authorization_token",
    "data_aws_ecr_image",
    "data_aws_ecr_images",
    "data_aws_ecr_lifecycle_policy_document",
    "data_aws_ecr_pull_through_cache_rule",
    "data_aws_ecr_repositories",
    "data_aws_ecr_repository",
    "data_aws_ecr_repository_creation_template",
    "data_aws_ecrpublic_authorization_token",
    "data_aws_ecrpublic_images",
    "data_aws_ecs_cluster",
    "data_aws_ecs_clusters",
    "data_aws_ecs_container_definition",
    "data_aws_ecs_service",
    "data_aws_ecs_task_definition",
    "data_aws_ecs_task_execution",
    "data_aws_efs_access_point",
    "data_aws_efs_access_points",
    "data_aws_efs_file_system",
    "data_aws_efs_mount_target",
    "data_aws_eip",
    "data_aws_eips",
    "data_aws_eks_access_entry",
    "data_aws_eks_access_policies",
    "data_aws_eks_addon",
    "data_aws_eks_addon_version",
    "data_aws_eks_cluster",
    "data_aws_eks_cluster_auth",
    "data_aws_eks_cluster_versions",
    "data_aws_eks_clusters",
    "data_aws_eks_node_group",
    "data_aws_eks_node_groups",
    "data_aws_elastic_beanstalk_application",
    "data_aws_elastic_beanstalk_hosted_zone",
    "data_aws_elastic_beanstalk_solution_stack",
    "data_aws_elasticache_cluster",
    "data_aws_elasticache_replication_group",
    "data_aws_elasticache_reserved_cache_node_offering",
    "data_aws_elasticache_serverless_cache",
    "data_aws_elasticache_service_update_actions",
    "data_aws_elasticache_service_updates",
    "data_aws_elasticache_subnet_group",
    "data_aws_elasticache_user",
    "data_aws_elasticsearch_domain",
    "data_aws_elb",
    "data_aws_elb_hosted_zone_id",
    "data_aws_elb_service_account",
    "data_aws_emr_release_labels",
    "data_aws_emr_supported_instance_types",
    "data_aws_emrcontainers_virtual_cluster",
    "data_aws_fis_experiment_templates",
    "data_aws_fsx_ontap_file_system",
    "data_aws_fsx_ontap_storage_virtual_machine",
    "data_aws_fsx_ontap_storage_virtual_machines",
    "data_aws_fsx_openzfs_snapshot",
    "data_aws_fsx_windows_file_system",
    "data_aws_globalaccelerator_accelerator",
    "data_aws_globalaccelerator_custom_routing_accelerator",
    "data_aws_glue_catalog",
    "data_aws_glue_catalog_table",
    "data_aws_glue_connection",
    "data_aws_glue_data_catalog_encryption_settings",
    "data_aws_glue_registry",
    "data_aws_glue_script",
    "data_aws_grafana_workspace",
    "data_aws_guardduty_detector",
    "data_aws_guardduty_finding_ids",
    "data_aws_iam_access_keys",
    "data_aws_iam_account_alias",
    "data_aws_iam_group",
    "data_aws_iam_instance_profile",
    "data_aws_iam_instance_profiles",
    "data_aws_iam_openid_connect_provider",
    "data_aws_iam_outbound_web_identity_federation",
    "data_aws_iam_policy",
    "data_aws_iam_policy_document",
    "data_aws_iam_principal_policy_simulation",
    "data_aws_iam_role",
    "data_aws_iam_role_policies",
    "data_aws_iam_role_policy_attachments",
    "data_aws_iam_roles",
    "data_aws_iam_saml_provider",
    "data_aws_iam_server_certificate",
    "data_aws_iam_session_context",
    "data_aws_iam_user",
    "data_aws_iam_user_ssh_key",
    "data_aws_iam_users",
    "data_aws_identitystore_group",
    "data_aws_identitystore_group_memberships",
    "data_aws_identitystore_groups",
    "data_aws_identitystore_user",
    "data_aws_identitystore_users",
    "data_aws_imagebuilder_component",
    "data_aws_imagebuilder_components",
    "data_aws_imagebuilder_container_recipe",
    "data_aws_imagebuilder_container_recipes",
    "data_aws_imagebuilder_distribution_configuration",
    "data_aws_imagebuilder_distribution_configurations",
    "data_aws_imagebuilder_image",
    "data_aws_imagebuilder_image_pipeline",
    "data_aws_imagebuilder_image_pipelines",
    "data_aws_imagebuilder_image_recipe",
    "data_aws_imagebuilder_image_recipes",
    "data_aws_imagebuilder_infrastructure_configuration",
    "data_aws_imagebuilder_infrastructure_configurations",
    "data_aws_inspector_rules_packages",
    "data_aws_instance",
    "data_aws_instances",
    "data_aws_internet_gateway",
    "data_aws_iot_endpoint",
    "data_aws_iot_registration_code",
    "data_aws_ip_ranges",
    "data_aws_ivs_stream_key",
    "data_aws_kendra_experience",
    "data_aws_kendra_faq",
    "data_aws_kendra_index",
    "data_aws_kendra_query_suggestions_block_list",
    "data_aws_kendra_thesaurus",
    "data_aws_key_pair",
    "data_aws_kinesis_firehose_delivery_stream",
    "data_aws_kinesis_stream",
    "data_aws_kinesis_stream_consumer",
    "data_aws_kms_alias",
    "data_aws_kms_ciphertext",
    "data_aws_kms_custom_key_store",
    "data_aws_kms_key",
    "data_aws_kms_public_key",
    "data_aws_kms_secret",
    "data_aws_kms_secrets",
    "data_aws_lakeformation_data_lake_settings",
    "data_aws_lakeformation_permissions",
    "data_aws_lakeformation_resource",
    "data_aws_lambda_alias",
    "data_aws_lambda_code_signing_config",
    "data_aws_lambda_function",
    "data_aws_lambda_function_url",
    "data_aws_lambda_functions",
    "data_aws_lambda_invocation",
    "data_aws_lambda_layer_version",
    "data_aws_lambdamicrovms_image_version",
    "data_aws_lambdaweb_function",
    "data_aws_lambdaweb_function_endpoint",
    "data_aws_launch_configuration",
    "data_aws_launch_template",
    "data_aws_lb",
    "data_aws_lb_hosted_zone_id",
    "data_aws_lb_listener",
    "data_aws_lb_listener_rule",
    "data_aws_lb_target_group",
    "data_aws_lb_trust_store",
    "data_aws_lbs",
    "data_aws_lex_bot",
    "data_aws_lex_bot_alias",
    "data_aws_lex_intent",
    "data_aws_lex_slot_type",
    "data_aws_licensemanager_grants",
    "data_aws_licensemanager_received_license",
    "data_aws_licensemanager_received_licenses",
    "data_aws_location_geofence_collection",
    "data_aws_location_map",
    "data_aws_location_place_index",
    "data_aws_location_route_calculator",
    "data_aws_location_tracker",
    "data_aws_location_tracker_association",
    "data_aws_location_tracker_associations",
    "data_aws_media_convert_queue",
    "data_aws_medialive_input",
    "data_aws_memorydb_acl",
    "data_aws_memorydb_cluster",
    "data_aws_memorydb_parameter_group",
    "data_aws_memorydb_snapshot",
    "data_aws_memorydb_subnet_group",
    "data_aws_memorydb_user",
    "data_aws_mq_broker",
    "data_aws_mq_broker_engine_types",
    "data_aws_mq_broker_instance_type_offerings",
    "data_aws_msk_bootstrap_brokers",
    "data_aws_msk_broker_nodes",
    "data_aws_msk_cluster",
    "data_aws_msk_configuration",
    "data_aws_msk_kafka_version",
    "data_aws_msk_topic",
    "data_aws_msk_vpc_connection",
    "data_aws_mskconnect_connector",
    "data_aws_mskconnect_custom_plugin",
    "data_aws_mskconnect_worker_configuration",
    "data_aws_nat_gateway",
    "data_aws_nat_gateways",
    "data_aws_neptune_engine_version",
    "data_aws_neptune_orderable_db_instance",
    "data_aws_network_acls",
    "data_aws_network_interface",
    "data_aws_network_interfaces",
    "data_aws_networkfirewall_firewall",
    "data_aws_networkfirewall_firewall_policy",
    "data_aws_networkfirewall_resource_policy",
    "data_aws_networkmanager_connection",
    "data_aws_networkmanager_connections",
    "data_aws_networkmanager_core_network",
    "data_aws_networkmanager_core_network_policy_document",
    "data_aws_networkmanager_device",
    "data_aws_networkmanager_devices",
    "data_aws_networkmanager_global_network",
    "data_aws_networkmanager_global_networks",
    "data_aws_networkmanager_link",
    "data_aws_networkmanager_links",
    "data_aws_networkmanager_site",
    "data_aws_networkmanager_sites",
    "data_aws_oam_link",
    "data_aws_oam_links",
    "data_aws_oam_sink",
    "data_aws_oam_sinks",
    "data_aws_observabilityadmin_dataset_integration",
    "data_aws_odb_autonomous_database",
    "data_aws_odb_cloud_autonomous_vm_cluster",
    "data_aws_odb_cloud_autonomous_vm_clusters",
    "data_aws_odb_cloud_exadata_infrastructure",
    "data_aws_odb_cloud_exadata_infrastructures",
    "data_aws_odb_cloud_vm_cluster",
    "data_aws_odb_cloud_vm_clusters",
    "data_aws_odb_db_node",
    "data_aws_odb_db_nodes",
    "data_aws_odb_db_server",
    "data_aws_odb_db_servers",
    "data_aws_odb_db_system_shapes",
    "data_aws_odb_gi_versions",
    "data_aws_odb_iam_role_association",
    "data_aws_odb_network",
    "data_aws_odb_network_peering_connection",
    "data_aws_odb_network_peering_connections",
    "data_aws_odb_networks",
    "data_aws_opensearch_domain",
    "data_aws_opensearchserverless_access_policy",
    "data_aws_opensearchserverless_collection",
    "data_aws_opensearchserverless_collection_group",
    "data_aws_opensearchserverless_collection_groups",
    "data_aws_opensearchserverless_lifecycle_policy",
    "data_aws_opensearchserverless_security_config",
    "data_aws_opensearchserverless_security_policy",
    "data_aws_opensearchserverless_vpc_endpoint",
    "data_aws_organizations_account",
    "data_aws_organizations_delegated_administrators",
    "data_aws_organizations_delegated_services",
    "data_aws_organizations_entity_path",
    "data_aws_organizations_organization",
    "data_aws_organizations_organizational_unit",
    "data_aws_organizations_organizational_unit_child_accounts",
    "data_aws_organizations_organizational_unit_descendant_accounts",
    "data_aws_organizations_organizational_unit_descendant_organizational_units",
    "data_aws_organizations_organizational_units",
    "data_aws_organizations_policies",
    "data_aws_organizations_policies_for_target",
    "data_aws_organizations_policy",
    "data_aws_organizations_resource_tags",
    "data_aws_outposts_asset",
    "data_aws_outposts_assets",
    "data_aws_outposts_outpost",
    "data_aws_outposts_outpost_instance_type",
    "data_aws_outposts_outpost_instance_types",
    "data_aws_outposts_outposts",
    "data_aws_outposts_site",
    "data_aws_outposts_sites",
    "data_aws_partition",
    "data_aws_polly_voices",
    "data_aws_prefix_list",
    "data_aws_pricing_product",
    "data_aws_prometheus_default_scraper_configuration",
    "data_aws_prometheus_workspace",
    "data_aws_prometheus_workspaces",
    "data_aws_qldb_ledger",
    "data_aws_quicksight_analysis",
    "data_aws_quicksight_data_set",
    "data_aws_quicksight_group",
    "data_aws_quicksight_theme",
    "data_aws_quicksight_user",
    "data_aws_ram_resource_share",
    "data_aws_rds_certificate",
    "data_aws_rds_cluster",
    "data_aws_rds_cluster_parameter_group",
    "data_aws_rds_clusters",
    "data_aws_rds_engine_version",
    "data_aws_rds_events",
    "data_aws_rds_global_cluster",
    "data_aws_rds_orderable_db_instance",
    "data_aws_rds_reserved_instance_offering",
    "data_aws_rds_snapshots",
    "data_aws_redshift_cluster",
    "data_aws_redshift_cluster_credentials",
    "data_aws_redshift_data_shares",
    "data_aws_redshift_orderable_cluster",
    "data_aws_redshift_producer_data_shares",
    "data_aws_redshift_subnet_group",
    "data_aws_redshiftserverless_credentials",
    "data_aws_redshiftserverless_namespace",
    "data_aws_redshiftserverless_workgroup",
    "data_aws_region",
    "data_aws_regions",
    "data_aws_resiliencehubv2_policy",
    "data_aws_resiliencehubv2_service",
    "data_aws_resiliencehubv2_system",
    "data_aws_resourceexplorer2_search",
    "data_aws_resourcegroupstaggingapi_required_tags",
    "data_aws_resourcegroupstaggingapi_resources",
    "data_aws_route",
    "data_aws_route_table",
    "data_aws_route_tables",
    "data_aws_route53_delegation_set",
    "data_aws_route53_profiles_profile",
    "data_aws_route53_profiles_profiles",
    "data_aws_route53_records",
    "data_aws_route53_resolver_endpoint",
    "data_aws_route53_resolver_firewall_config",
    "data_aws_route53_resolver_firewall_domain_list",
    "data_aws_route53_resolver_firewall_rule_group",
    "data_aws_route53_resolver_firewall_rule_group_association",
    "data_aws_route53_resolver_firewall_rules",
    "data_aws_route53_resolver_query_log_config",
    "data_aws_route53_resolver_rule",
    "data_aws_route53_resolver_rules",
    "data_aws_route53_traffic_policy_document",
    "data_aws_route53_zone",
    "data_aws_route53_zones",
    "data_aws_s3_access_point",
    "data_aws_s3_account_public_access_block",
    "data_aws_s3_bucket",
    "data_aws_s3_bucket_notification",
    "data_aws_s3_bucket_object",
    "data_aws_s3_bucket_object_lock_configuration",
    "data_aws_s3_bucket_objects",
    "data_aws_s3_bucket_policy",
    "data_aws_s3_bucket_replication_configuration",
    "data_aws_s3_buckets",
    "data_aws_s3_control_access_points",
    "data_aws_s3_control_multi_region_access_point",
    "data_aws_s3_control_multi_region_access_points",
    "data_aws_s3_directory_buckets",
    "data_aws_s3_files_access_point",
    "data_aws_s3_files_file_system",
    "data_aws_s3_files_file_systems",
    "data_aws_s3_files_mount_target",
    "data_aws_s3_object",
    "data_aws_s3_objects",
    "data_aws_sagemaker_hub_content",
    "data_aws_sagemaker_prebuilt_ecr_image",
    "data_aws_savingsplans_offerings",
    "data_aws_savingsplans_savings_plan",
    "data_aws_secretsmanager_random_password",
    "data_aws_secretsmanager_secret",
    "data_aws_secretsmanager_secret_rotation",
    "data_aws_secretsmanager_secret_version",
    "data_aws_secretsmanager_secret_versions",
    "data_aws_secretsmanager_secrets",
    "data_aws_security_group",
    "data_aws_security_groups",
    "data_aws_securityhub_enabled_standards",
    "data_aws_securityhub_security_controls",
    "data_aws_securityhub_standards_control_associations",
    "data_aws_serverlessapplicationrepository_application",
    "data_aws_service",
    "data_aws_service_discovery_dns_namespace",
    "data_aws_service_discovery_http_namespace",
    "data_aws_service_discovery_service",
    "data_aws_service_principal",
    "data_aws_servicecatalog_constraint",
    "data_aws_servicecatalog_launch_paths",
    "data_aws_servicecatalog_portfolio",
    "data_aws_servicecatalog_portfolio_constraints",
    "data_aws_servicecatalog_product",
    "data_aws_servicecatalog_provisioning_artifacts",
    "data_aws_servicecatalogappregistry_application",
    "data_aws_servicecatalogappregistry_attribute_group",
    "data_aws_servicecatalogappregistry_attribute_group_associations",
    "data_aws_servicequotas_service",
    "data_aws_servicequotas_service_quota",
    "data_aws_servicequotas_templates",
    "data_aws_ses_active_receipt_rule_set",
    "data_aws_ses_domain_identity",
    "data_aws_ses_email_identity",
    "data_aws_sesv2_configuration_set",
    "data_aws_sesv2_dedicated_ip_pool",
    "data_aws_sesv2_email_identity",
    "data_aws_sesv2_email_identity_mail_from_attributes",
    "data_aws_sfn_activity",
    "data_aws_sfn_alias",
    "data_aws_sfn_state_machine",
    "data_aws_sfn_state_machine_versions",
    "data_aws_shield_protection",
    "data_aws_signer_signing_job",
    "data_aws_signer_signing_profile",
    "data_aws_sns_topic",
    "data_aws_spot_datafeed_subscription",
    "data_aws_sqs_queue",
    "data_aws_sqs_queues",
    "data_aws_ssm_document",
    "data_aws_ssm_instances",
    "data_aws_ssm_maintenance_windows",
    "data_aws_ssm_parameter",
    "data_aws_ssm_parameters_by_path",
    "data_aws_ssm_patch_baseline",
    "data_aws_ssm_patch_baselines",
    "data_aws_ssmcontacts_contact",
    "data_aws_ssmcontacts_contact_channel",
    "data_aws_ssmcontacts_plan",
    "data_aws_ssmcontacts_rotation",
    "data_aws_ssmincidents_replication_set",
    "data_aws_ssmincidents_response_plan",
    "data_aws_ssoadmin_application",
    "data_aws_ssoadmin_application_assignments",
    "data_aws_ssoadmin_application_providers",
    "data_aws_ssoadmin_instances",
    "data_aws_ssoadmin_permission_set",
    "data_aws_ssoadmin_permission_sets",
    "data_aws_ssoadmin_principal_application_assignments",
    "data_aws_storagegateway_local_disk",
    "data_aws_subnet",
    "data_aws_subnets",
    "data_aws_synthetics_runtime_version",
    "data_aws_synthetics_runtime_versions",
    "data_aws_timestreaminfluxdb_db_backups",
    "data_aws_timestreamwrite_database",
    "data_aws_timestreamwrite_table",
    "data_aws_transfer_connector",
    "data_aws_transfer_server",
    "data_aws_uxc_services",
    "data_aws_verifiedpermissions_policy_store",
    "data_aws_vpc",
    "data_aws_vpc_dhcp_options",
    "data_aws_vpc_endpoint",
    "data_aws_vpc_endpoint_associations",
    "data_aws_vpc_endpoint_service",
    "data_aws_vpc_ipam",
    "data_aws_vpc_ipam_pool",
    "data_aws_vpc_ipam_pool_cidrs",
    "data_aws_vpc_ipam_pools",
    "data_aws_vpc_ipam_preview_next_cidr",
    "data_aws_vpc_ipams",
    "data_aws_vpc_peering_connection",
    "data_aws_vpc_peering_connections",
    "data_aws_vpc_security_group_rule",
    "data_aws_vpc_security_group_rules",
    "data_aws_vpclattice_auth_policy",
    "data_aws_vpclattice_listener",
    "data_aws_vpclattice_resource_policy",
    "data_aws_vpclattice_service",
    "data_aws_vpclattice_service_network",
    "data_aws_vpclattice_service_network_service_associations",
    "data_aws_vpcs",
    "data_aws_vpn_connection",
    "data_aws_vpn_gateway",
    "data_aws_waf_ipset",
    "data_aws_waf_rate_based_rule",
    "data_aws_waf_rule",
    "data_aws_waf_subscribed_rule_group",
    "data_aws_waf_web_acl",
    "data_aws_wafregional_ipset",
    "data_aws_wafregional_rate_based_rule",
    "data_aws_wafregional_rule",
    "data_aws_wafregional_subscribed_rule_group",
    "data_aws_wafregional_web_acl",
    "data_aws_wafv2_ip_set",
    "data_aws_wafv2_managed_rule_group",
    "data_aws_wafv2_regex_pattern_set",
    "data_aws_wafv2_rule_group",
    "data_aws_wafv2_web_acl",
    "data_aws_workspaces_bundle",
    "data_aws_workspaces_directory",
    "data_aws_workspaces_image",
    "data_aws_workspaces_workspace",
    "dataexchange_data_set",
    "dataexchange_event_action",
    "dataexchange_revision",
    "dataexchange_revision_assets",
    "datapipeline_pipeline",
    "datapipeline_pipeline_definition",
    "datasync_agent",
    "datasync_location_azure_blob",
    "datasync_location_efs",
    "datasync_location_fsx_lustre_file_system",
    "datasync_location_fsx_ontap_file_system",
    "datasync_location_fsx_openzfs_file_system",
    "datasync_location_fsx_windows_file_system",
    "datasync_location_hdfs",
    "datasync_location_nfs",
    "datasync_location_object_storage",
    "datasync_location_s3",
    "datasync_location_smb",
    "datasync_task",
    "datazone_asset_type",
    "datazone_domain",
    "datazone_environment",
    "datazone_environment_blueprint_configuration",
    "datazone_environment_profile",
    "datazone_form_type",
    "datazone_glossary",
    "datazone_glossary_term",
    "datazone_policy_grant",
    "datazone_project",
    "datazone_user_profile",
    "dax_cluster",
    "dax_parameter_group",
    "dax_subnet_group",
    "db_cluster_snapshot",
    "db_event_subscription",
    "db_instance",
    "db_instance_automated_backups_replication",
    "db_instance_role_association",
    "db_option_group",
    "db_parameter_group",
    "db_proxy",
    "db_proxy_default_target_group",
    "db_proxy_endpoint",
    "db_proxy_target",
    "db_snapshot",
    "db_snapshot_copy",
    "db_subnet_group",
    "default_network_acl",
    "default_route_table",
    "default_security_group",
    "default_subnet",
    "default_vpc",
    "default_vpc_dhcp_options",
    "detective_graph",
    "detective_invitation_accepter",
    "detective_member",
    "detective_organization_admin_account",
    "detective_organization_configuration",
    "devicefarm_device_pool",
    "devicefarm_instance_profile",
    "devicefarm_network_profile",
    "devicefarm_project",
    "devicefarm_test_grid_project",
    "devicefarm_upload",
    "devopsagent_agent_space",
    "devopsagent_asset",
    "devopsagent_asset_file",
    "devopsguru_event_sources_config",
    "devopsguru_notification_channel",
    "devopsguru_resource_collection",
    "devopsguru_service_integration",
    "directory_service_conditional_forwarder",
    "directory_service_directory",
    "directory_service_directory_setting",
    "directory_service_ip_route",
    "directory_service_ip_routes_exclusive",
    "directory_service_log_subscription",
    "directory_service_radius_settings",
    "directory_service_region",
    "directory_service_shared_directory",
    "directory_service_shared_directory_accepter",
    "directory_service_trust",
    "directoryservicedata_group",
    "directoryservicedata_user",
    "dlm_lifecycle_policy",
    "dms_certificate",
    "dms_data_provider",
    "dms_endpoint",
    "dms_event_subscription",
    "dms_instance_profile",
    "dms_migration_project",
    "dms_replication_config",
    "dms_replication_instance",
    "dms_replication_subnet_group",
    "dms_replication_task",
    "dms_s3_endpoint",
    "docdb_cluster",
    "docdb_cluster_instance",
    "docdb_cluster_parameter_group",
    "docdb_cluster_snapshot",
    "docdb_event_subscription",
    "docdb_global_cluster",
    "docdb_subnet_group",
    "docdbelastic_cluster",
    "drs_replication_configuration_template",
    "dsql_cluster",
    "dsql_cluster_peering",
    "dsql_cluster_policy",
    "dsql_stream",
    "dx_bgp_peer",
    "dx_connection",
    "dx_connection_association",
    "dx_connection_confirmation",
    "dx_gateway",
    "dx_gateway_association",
    "dx_gateway_association_proposal",
    "dx_hosted_connection",
    "dx_hosted_private_virtual_interface",
    "dx_hosted_private_virtual_interface_accepter",
    "dx_hosted_public_virtual_interface",
    "dx_hosted_public_virtual_interface_accepter",
    "dx_hosted_transit_virtual_interface",
    "dx_hosted_transit_virtual_interface_accepter",
    "dx_lag",
    "dx_macsec_key_association",
    "dx_private_virtual_interface",
    "dx_public_virtual_interface",
    "dx_transit_virtual_interface",
    "dynamodb_contributor_insights",
    "dynamodb_global_secondary_index",
    "dynamodb_global_table",
    "dynamodb_kinesis_streaming_destination",
    "dynamodb_resource_policy",
    "dynamodb_table",
    "dynamodb_table_export",
    "dynamodb_table_item",
    "dynamodb_table_replica",
    "dynamodb_tag",
    "ebs_default_kms_key",
    "ebs_encryption_by_default",
    "ebs_fast_snapshot_restore",
    "ebs_snapshot",
    "ebs_snapshot_block_public_access",
    "ebs_snapshot_copy",
    "ebs_snapshot_import",
    "ebs_volume",
    "ebs_volume_copy",
    "ec2_allowed_images_settings",
    "ec2_availability_zone_group",
    "ec2_capacity_block_reservation",
    "ec2_capacity_manager",
    "ec2_capacity_reservation",
    "ec2_carrier_gateway",
    "ec2_client_vpn_authorization_rule",
    "ec2_client_vpn_endpoint",
    "ec2_client_vpn_network_association",
    "ec2_client_vpn_route",
    "ec2_default_credit_specification",
    "ec2_fleet",
    "ec2_host",
    "ec2_image_block_public_access",
    "ec2_instance_connect_endpoint",
    "ec2_instance_metadata_defaults",
    "ec2_instance_state",
    "ec2_local_gateway_route",
    "ec2_local_gateway_route_table",
    "ec2_local_gateway_route_table_virtual_interface_group_association",
    "ec2_local_gateway_route_table_vpc_association",
    "ec2_managed_prefix_list",
    "ec2_managed_prefix_list_entry",
    "ec2_network_insights_access_scope",
    "ec2_network_insights_analysis",
    "ec2_network_insights_path",
    "ec2_secondary_network",
    "ec2_secondary_subnet",
    "ec2_serial_console_access",
    "ec2_subnet_cidr_reservation",
    "ec2_tag",
    "ec2_traffic_mirror_filter",
    "ec2_traffic_mirror_filter_rule",
    "ec2_traffic_mirror_session",
    "ec2_traffic_mirror_target",
    "ec2_transit_gateway",
    "ec2_transit_gateway_connect",
    "ec2_transit_gateway_connect_peer",
    "ec2_transit_gateway_default_route_table_association",
    "ec2_transit_gateway_default_route_table_propagation",
    "ec2_transit_gateway_metering_policy",
    "ec2_transit_gateway_metering_policy_entry",
    "ec2_transit_gateway_multicast_domain",
    "ec2_transit_gateway_multicast_domain_association",
    "ec2_transit_gateway_multicast_group_member",
    "ec2_transit_gateway_multicast_group_source",
    "ec2_transit_gateway_peering_attachment",
    "ec2_transit_gateway_peering_attachment_accepter",
    "ec2_transit_gateway_policy_table",
    "ec2_transit_gateway_policy_table_association",
    "ec2_transit_gateway_policy_table_entry",
    "ec2_transit_gateway_prefix_list_reference",
    "ec2_transit_gateway_route",
    "ec2_transit_gateway_route_table",
    "ec2_transit_gateway_route_table_association",
    "ec2_transit_gateway_route_table_propagation",
    "ec2_transit_gateway_vpc_attachment",
    "ec2_transit_gateway_vpc_attachment_accepter",
    "ecr_account_setting",
    "ecr_lifecycle_policy",
    "ecr_pull_through_cache_rule",
    "ecr_pull_time_update_exclusion",
    "ecr_registry_policy",
    "ecr_registry_scanning_configuration",
    "ecr_replication_configuration",
    "ecr_repository",
    "ecr_repository_creation_template",
    "ecr_repository_policy",
    "ecrpublic_repository",
    "ecrpublic_repository_policy",
    "ecs_account_setting_default",
    "ecs_capacity_provider",
    "ecs_cluster",
    "ecs_cluster_capacity_providers",
    "ecs_daemon",
    "ecs_daemon_task_definition",
    "ecs_express_gateway_service",
    "ecs_service",
    "ecs_tag",
    "ecs_task_definition",
    "ecs_task_set",
    "efs_access_point",
    "efs_backup_policy",
    "efs_file_system",
    "efs_file_system_policy",
    "efs_mount_target",
    "efs_replication_configuration",
    "egress_only_internet_gateway",
    "eip",
    "eip_association",
    "eip_domain_name",
    "eks_access_entry",
    "eks_access_policy_association",
    "eks_addon",
    "eks_capability",
    "eks_cluster",
    "eks_fargate_profile",
    "eks_identity_provider_config",
    "eks_node_group",
    "eks_pod_identity_association",
    "elastic_beanstalk_application",
    "elastic_beanstalk_application_version",
    "elastic_beanstalk_configuration_template",
    "elastic_beanstalk_environment",
    "elasticache_cluster",
    "elasticache_global_replication_group",
    "elasticache_parameter_group",
    "elasticache_replication_group",
    "elasticache_reserved_cache_node",
    "elasticache_serverless_cache",
    "elasticache_subnet_group",
    "elasticache_user",
    "elasticache_user_group",
    "elasticache_user_group_association",
    "elasticsearch_domain",
    "elasticsearch_domain_policy",
    "elasticsearch_domain_saml_options",
    "elasticsearch_vpc_endpoint",
    "elastictranscoder_pipeline",
    "elastictranscoder_preset",
    "elb",
    "elb_attachment",
    "emr_block_public_access_configuration",
    "emr_cluster",
    "emr_instance_fleet",
    "emr_instance_group",
    "emr_managed_scaling_policy",
    "emr_security_configuration",
    "emr_studio",
    "emr_studio_session_mapping",
    "emrcontainers_job_template",
    "emrcontainers_virtual_cluster",
    "emrserverless_application",
    "ephemeral_aws_bedrockruntime_apply_guardrail",
    "ephemeral_aws_cognito_identity_openid_token_for_developer_identity",
    "ephemeral_aws_ecr_authorization_token",
    "ephemeral_aws_ecrpublic_authorization_token",
    "ephemeral_aws_eks_cluster_auth",
    "ephemeral_aws_kms_secrets",
    "ephemeral_aws_lambda_invocation",
    "ephemeral_aws_secretsmanager_random_password",
    "ephemeral_aws_secretsmanager_secret_version",
    "ephemeral_aws_ssm_parameter",
    "ephemeral_aws_sts_web_identity_token",
    "eventbridgev2_event_bus",
    "evidently_feature",
    "evidently_launch",
    "evidently_project",
    "evidently_segment",
    "finspace_kx_cluster",
    "finspace_kx_database",
    "finspace_kx_dataview",
    "finspace_kx_environment",
    "finspace_kx_scaling_group",
    "finspace_kx_user",
    "finspace_kx_volume",
    "fis_experiment_template",
    "fis_safety_lever_state",
    "fis_target_account_configuration",
    "flow_log",
    "fms_admin_account",
    "fms_policy",
    "fms_resource_set",
    "fsx_backup",
    "fsx_data_repository_association",
    "fsx_file_cache",
    "fsx_lustre_file_system",
    "fsx_ontap_file_system",
    "fsx_ontap_storage_virtual_machine",
    "fsx_ontap_volume",
    "fsx_openzfs_file_system",
    "fsx_openzfs_snapshot",
    "fsx_openzfs_volume",
    "fsx_s3_access_point_attachment",
    "fsx_windows_file_system",
    "gamelift_alias",
    "gamelift_build",
    "gamelift_fleet",
    "gamelift_game_server_group",
    "gamelift_game_session_queue",
    "gamelift_script",
    "glacier_vault",
    "glacier_vault_lock",
    "globalaccelerator_accelerator",
    "globalaccelerator_cross_account_attachment",
    "globalaccelerator_custom_routing_accelerator",
    "globalaccelerator_custom_routing_endpoint_group",
    "globalaccelerator_custom_routing_listener",
    "globalaccelerator_endpoint_group",
    "globalaccelerator_listener",
    "glue_catalog",
    "glue_catalog_database",
    "glue_catalog_table",
    "glue_catalog_table_optimizer",
    "glue_classifier",
    "glue_connection",
    "glue_crawler",
    "glue_data_catalog_encryption_settings",
    "glue_data_quality_ruleset",
    "glue_dev_endpoint",
    "glue_job",
    "glue_ml_transform",
    "glue_partition",
    "glue_partition_index",
    "glue_registry",
    "glue_resource_policy",
    "glue_schema",
    "glue_security_configuration",
    "glue_trigger",
    "glue_user_defined_function",
    "glue_workflow",
    "grafana_license_association",
    "grafana_role_association",
    "grafana_workspace",
    "grafana_workspace_api_key",
    "grafana_workspace_saml_configuration",
    "grafana_workspace_service_account",
    "grafana_workspace_service_account_token",
    "guardduty_detector",
    "guardduty_detector_feature",
    "guardduty_filter",
    "guardduty_invite_accepter",
    "guardduty_ipset",
    "guardduty_malware_protection_plan",
    "guardduty_member",
    "guardduty_member_detector_feature",
    "guardduty_organization_admin_account",
    "guardduty_organization_configuration",
    "guardduty_organization_configuration_feature",
    "guardduty_publishing_destination",
    "guardduty_threatintelset",
    "iam_access_key",
    "iam_account_alias",
    "iam_account_password_policy",
    "iam_group",
    "iam_group_membership",
    "iam_group_policies_exclusive",
    "iam_group_policy",
    "iam_group_policy_attachment",
    "iam_group_policy_attachments_exclusive",
    "iam_instance_profile",
    "iam_openid_connect_provider",
    "iam_organizations_features",
    "iam_outbound_web_identity_federation",
    "iam_policy",
    "iam_policy_attachment",
    "iam_role",
    "iam_role_policies_exclusive",
    "iam_role_policy",
    "iam_role_policy_attachment",
    "iam_role_policy_attachments_exclusive",
    "iam_saml_provider",
    "iam_security_token_service_preferences",
    "iam_server_certificate",
    "iam_service_linked_role",
    "iam_service_specific_credential",
    "iam_signing_certificate",
    "iam_user",
    "iam_user_group_membership",
    "iam_user_login_profile",
    "iam_user_policies_exclusive",
    "iam_user_policy",
    "iam_user_policy_attachment",
    "iam_user_policy_attachments_exclusive",
    "iam_user_ssh_key",
    "iam_virtual_mfa_device",
    "identitystore_group",
    "identitystore_group_membership",
    "identitystore_user",
    "imagebuilder_component",
    "imagebuilder_container_recipe",
    "imagebuilder_distribution_configuration",
    "imagebuilder_image",
    "imagebuilder_image_pipeline",
    "imagebuilder_image_recipe",
    "imagebuilder_infrastructure_configuration",
    "imagebuilder_lifecycle_policy",
    "imagebuilder_workflow",
    "inspector_assessment_target",
    "inspector_assessment_template",
    "inspector_resource_group",
    "inspector2_delegated_admin_account",
    "inspector2_enabler",
    "inspector2_filter",
    "inspector2_member_association",
    "inspector2_organization_configuration",
    "instance",
    "internet_gateway",
    "internet_gateway_attachment",
    "internetmonitor_monitor",
    "invoicing_invoice_unit",
    "iot_authorizer",
    "iot_billing_group",
    "iot_ca_certificate",
    "iot_certificate",
    "iot_domain_configuration",
    "iot_event_configurations",
    "iot_indexing_configuration",
    "iot_logging_options",
    "iot_policy",
    "iot_policy_attachment",
    "iot_provisioning_template",
    "iot_role_alias",
    "iot_thing",
    "iot_thing_group",
    "iot_thing_group_membership",
    "iot_thing_principal_attachment",
    "iot_thing_type",
    "iot_topic_rule",
    "iot_topic_rule_destination",
    "ivs_channel",
    "ivs_playback_key_pair",
    "ivs_recording_configuration",
    "ivschat_logging_configuration",
    "ivschat_room",
    "kendra_data_source",
    "kendra_experience",
    "kendra_faq",
    "kendra_index",
    "kendra_query_suggestions_block_list",
    "kendra_thesaurus",
    "key_pair",
    "keyspaces_keyspace",
    "keyspaces_table",
    "kinesis_account_settings",
    "kinesis_analytics_application",
    "kinesis_firehose_delivery_stream",
    "kinesis_resource_policy",
    "kinesis_stream",
    "kinesis_stream_consumer",
    "kinesis_video_stream",
    "kinesisanalyticsv2_application",
    "kinesisanalyticsv2_application_snapshot",
    "kms_alias",
    "kms_ciphertext",
    "kms_custom_key_store",
    "kms_external_key",
    "kms_grant",
    "kms_key",
    "kms_key_policy",
    "kms_replica_external_key",
    "kms_replica_key",
    "lakeformation_data_cells_filter",
    "lakeformation_data_lake_settings",
    "lakeformation_identity_center_configuration",
    "lakeformation_lf_tag",
    "lakeformation_lf_tag_expression",
    "lakeformation_opt_in",
    "lakeformation_permissions",
    "lakeformation_resource",
    "lakeformation_resource_lf_tag",
    "lakeformation_resource_lf_tags",
    "lambda_alias",
    "lambda_capacity_provider",
    "lambda_code_signing_config",
    "lambda_event_source_mapping",
    "lambda_function",
    "lambda_function_event_invoke_config",
    "lambda_function_recursion_config",
    "lambda_function_scaling_config",
    "lambda_function_url",
    "lambda_invocation",
    "lambda_layer_version",
    "lambda_layer_version_permission",
    "lambda_permission",
    "lambda_provisioned_concurrency_config",
    "lambda_resource_policy",
    "lambda_runtime_management_config",
    "lambdacore_network_connector",
    "lambdamicrovms_image",
    "lambdamicrovms_microvm",
    "lambdaweb_function",
    "lambdaweb_function_endpoint",
    "lambdaweb_function_revision",
    "lambdaweb_resource_policy",
    "launch_configuration",
    "launch_template",
    "lb",
    "lb_cookie_stickiness_policy",
    "lb_listener",
    "lb_listener_certificate",
    "lb_listener_rule",
    "lb_ssl_negotiation_policy",
    "lb_target_group",
    "lb_target_group_attachment",
    "lb_trust_store",
    "lb_trust_store_revocation",
    "lex_bot",
    "lex_bot_alias",
    "lex_intent",
    "lex_slot_type",
    "lexv2_models_bot",
    "lexv2_models_bot_locale",
    "lexv2_models_bot_version",
    "lexv2_models_intent",
    "lexv2_models_slot",
    "lexv2_models_slot_type",
    "licensemanager_association",
    "licensemanager_grant",
    "licensemanager_grant_accepter",
    "licensemanager_license_configuration",
    "lightsail_bucket",
    "lightsail_bucket_access_key",
    "lightsail_bucket_resource_access",
    "lightsail_certificate",
    "lightsail_container_service",
    "lightsail_container_service_deployment_version",
    "lightsail_database",
    "lightsail_disk",
    "lightsail_disk_attachment",
    "lightsail_distribution",
    "lightsail_domain",
    "lightsail_domain_entry",
    "lightsail_instance",
    "lightsail_instance_public_ports",
    "lightsail_key_pair",
    "lightsail_lb",
    "lightsail_lb_attachment",
    "lightsail_lb_certificate",
    "lightsail_lb_certificate_attachment",
    "lightsail_lb_https_redirection_policy",
    "lightsail_lb_stickiness_policy",
    "lightsail_static_ip",
    "lightsail_static_ip_attachment",
    "load_balancer_backend_server_policy",
    "load_balancer_listener_policy",
    "load_balancer_policy",
    "location_geofence_collection",
    "location_map",
    "location_place_index",
    "location_route_calculator",
    "location_tracker",
    "location_tracker_association",
    "m2_application",
    "m2_deployment",
    "m2_environment",
    "macie2_account",
    "macie2_classification_export_configuration",
    "macie2_classification_job",
    "macie2_custom_data_identifier",
    "macie2_findings_filter",
    "macie2_invitation_accepter",
    "macie2_member",
    "macie2_organization_admin_account",
    "macie2_organization_configuration",
    "mailmanager_archive",
    "mailmanager_ingress_point",
    "mailmanager_relay",
    "mailmanager_rule_set",
    "mailmanager_traffic_policy",
    "main_route_table_association",
    "media_convert_queue",
    "media_package_channel",
    "media_packagev2_channel_group",
    "media_store_container",
    "media_store_container_policy",
    "medialive_channel",
    "medialive_input",
    "medialive_input_security_group",
    "medialive_multiplex",
    "medialive_multiplex_program",
    "memorydb_acl",
    "memorydb_cluster",
    "memorydb_multi_region_cluster",
    "memorydb_parameter_group",
    "memorydb_snapshot",
    "memorydb_subnet_group",
    "memorydb_user",
    "mq_broker",
    "mq_configuration",
    "msk_channel",
    "msk_cluster",
    "msk_cluster_policy",
    "msk_configuration",
    "msk_replicator",
    "msk_scram_secret_association",
    "msk_serverless_cluster",
    "msk_single_scram_secret_association",
    "msk_topic",
    "msk_vpc_connection",
    "mskconnect_connector",
    "mskconnect_custom_plugin",
    "mskconnect_worker_configuration",
    "mwaa_environment",
    "nat_gateway",
    "nat_gateway_eip_association",
    "neptune_cluster",
    "neptune_cluster_endpoint",
    "neptune_cluster_instance",
    "neptune_cluster_parameter_group",
    "neptune_cluster_snapshot",
    "neptune_event_subscription",
    "neptune_global_cluster",
    "neptune_parameter_group",
    "neptune_subnet_group",
    "neptunegraph_graph",
    "neptunegraph_private_graph_endpoint",
    "network_acl",
    "network_acl_association",
    "network_acl_rule",
    "network_interface",
    "network_interface_attachment",
    "network_interface_permission",
    "network_interface_sg_attachment",
    "networkfirewall_container_association",
    "networkfirewall_firewall",
    "networkfirewall_firewall_policy",
    "networkfirewall_firewall_transit_gateway_attachment_accepter",
    "networkfirewall_logging_configuration",
    "networkfirewall_resource_policy",
    "networkfirewall_rule_group",
    "networkfirewall_tls_inspection_configuration",
    "networkfirewall_vpc_endpoint_association",
    "networkflowmonitor_monitor",
    "networkflowmonitor_scope",
    "networkmanager_attachment_accepter",
    "networkmanager_attachment_routing_policy_label",
    "networkmanager_connect_attachment",
    "networkmanager_connect_peer",
    "networkmanager_connection",
    "networkmanager_core_network",
    "networkmanager_core_network_policy_attachment",
    "networkmanager_customer_gateway_association",
    "networkmanager_device",
    "networkmanager_dx_gateway_attachment",
    "networkmanager_global_network",
    "networkmanager_link",
    "networkmanager_link_association",
    "networkmanager_prefix_list_association",
    "networkmanager_site",
    "networkmanager_site_to_site_vpn_attachment",
    "networkmanager_transit_gateway_connect_peer_association",
    "networkmanager_transit_gateway_peering",
    "networkmanager_transit_gateway_registration",
    "networkmanager_transit_gateway_route_table_attachment",
    "networkmanager_vpc_attachment",
    "networkmonitor_monitor",
    "networkmonitor_probe",
    "networksecuritymanager_admin_account",
    "networksecuritymanager_deployment",
    "networksecuritymanager_policy",
    "networksecuritymanager_rule",
    "networksecuritymanager_scope",
    "networksecuritymanager_template",
    "notifications_channel_association",
    "notifications_event_rule",
    "notifications_managed_notification_account_contact_association",
    "notifications_managed_notification_additional_channel_association",
    "notifications_notification_configuration",
    "notifications_notification_hub",
    "notifications_organizational_unit_association",
    "notifications_organizations_access",
    "notificationscontacts_email_contact",
    "oam_link",
    "oam_sink",
    "oam_sink_policy",
    "observabilityadmin_centralization_rule_for_organization",
    "observabilityadmin_dataset_integration",
    "observabilityadmin_s3_table_integration",
    "observabilityadmin_telemetry_enrichment",
    "observabilityadmin_telemetry_evaluation",
    "observabilityadmin_telemetry_evaluation_for_organization",
    "observabilityadmin_telemetry_pipeline",
    "observabilityadmin_telemetry_rule",
    "observabilityadmin_telemetry_rule_for_organization",
    "odb_autonomous_database",
    "odb_autonomous_database_secrets_manager_integration",
    "odb_cloud_autonomous_vm_cluster",
    "odb_cloud_exadata_infrastructure",
    "odb_cloud_vm_cluster",
    "odb_iam_role_association",
    "odb_network",
    "odb_network_peering_connection",
    "opensearch_application",
    "opensearch_authorize_vpc_endpoint_access",
    "opensearch_domain",
    "opensearch_domain_policy",
    "opensearch_domain_saml_options",
    "opensearch_inbound_connection_accepter",
    "opensearch_outbound_connection",
    "opensearch_package",
    "opensearch_package_association",
    "opensearch_vpc_endpoint",
    "opensearchserverless_access_policy",
    "opensearchserverless_collection",
    "opensearchserverless_collection_group",
    "opensearchserverless_lifecycle_policy",
    "opensearchserverless_security_config",
    "opensearchserverless_security_policy",
    "opensearchserverless_vpc_endpoint",
    "organizations_account",
    "organizations_aws_service_access",
    "organizations_delegated_administrator",
    "organizations_organization",
    "organizations_organizational_unit",
    "organizations_policy",
    "organizations_policy_attachment",
    "organizations_resource_policy",
    "organizations_tag",
    "osis_pipeline",
    "osis_pipeline_endpoint",
    "osis_resource_policy",
    "outposts_capacity_task",
    "paymentcryptography_key",
    "paymentcryptography_key_alias",
    "pinpoint_adm_channel",
    "pinpoint_apns_channel",
    "pinpoint_apns_sandbox_channel",
    "pinpoint_apns_voip_channel",
    "pinpoint_apns_voip_sandbox_channel",
    "pinpoint_app",
    "pinpoint_baidu_channel",
    "pinpoint_email_channel",
    "pinpoint_email_template",
    "pinpoint_event_stream",
    "pinpoint_gcm_channel",
    "pinpoint_sms_channel",
    "pinpointsmsvoicev2_account_default_protect_configuration",
    "pinpointsmsvoicev2_configuration_set",
    "pinpointsmsvoicev2_event_destination",
    "pinpointsmsvoicev2_keyword",
    "pinpointsmsvoicev2_opt_out_list",
    "pinpointsmsvoicev2_phone_number",
    "pinpointsmsvoicev2_pool",
    "pinpointsmsvoicev2_protect_configuration",
    "pinpointsmsvoicev2_protect_configuration_association",
    "pinpointsmsvoicev2_resource_policy",
    "pinpointsmsvoicev2_sender_id",
    "pipes_pipe",
    "placement_group",
    "pricingplanmanager_subscription",
    "prometheus_alert_manager_definition",
    "prometheus_anomaly_detector",
    "prometheus_query_logging_configuration",
    "prometheus_resource_policy",
    "prometheus_rule_group_namespace",
    "prometheus_scraper",
    "prometheus_scraper_logging_configuration",
    "prometheus_workspace",
    "prometheus_workspace_configuration",
    "provider",
    "provider_functions",
    "proxy_protocol_policy",
    "qbusiness_application",
    "qldb_ledger",
    "qldb_stream",
    "quicksight_account_custom_permission",
    "quicksight_account_settings",
    "quicksight_account_subscription",
    "quicksight_analysis",
    "quicksight_custom_permissions",
    "quicksight_dashboard",
    "quicksight_data_set",
    "quicksight_data_source",
    "quicksight_folder",
    "quicksight_folder_membership",
    "quicksight_group",
    "quicksight_group_membership",
    "quicksight_iam_policy_assignment",
    "quicksight_ingestion",
    "quicksight_ip_restriction",
    "quicksight_key_registration",
    "quicksight_namespace",
    "quicksight_refresh_schedule",
    "quicksight_role_custom_permission",
    "quicksight_role_membership",
    "quicksight_template",
    "quicksight_template_alias",
    "quicksight_theme",
    "quicksight_user",
    "quicksight_user_custom_permission",
    "quicksight_vpc_connection",
    "ram_permission",
    "ram_principal_association",
    "ram_resource_association",
    "ram_resource_share",
    "ram_resource_share_accepter",
    "ram_resource_share_associations_exclusive",
    "ram_sharing_with_organization",
    "rbin_rule",
    "rds_certificate",
    "rds_cluster",
    "rds_cluster_activity_stream",
    "rds_cluster_endpoint",
    "rds_cluster_instance",
    "rds_cluster_parameter_group",
    "rds_cluster_role_association",
    "rds_cluster_snapshot_copy",
    "rds_custom_db_engine_version",
    "rds_export_task",
    "rds_global_cluster",
    "rds_instance_state",
    "rds_integration",
    "rds_reserved_instance",
    "rds_shard_group",
    "rds_tenant_database",
    "redshift_authentication_profile",
    "redshift_cluster",
    "redshift_cluster_iam_roles",
    "redshift_cluster_snapshot",
    "redshift_data_share_authorization",
    "redshift_data_share_consumer_association",
    "redshift_endpoint_access",
    "redshift_endpoint_authorization",
    "redshift_event_subscription",
    "redshift_hsm_client_certificate",
    "redshift_hsm_configuration",
    "redshift_idc_application",
    "redshift_integration",
    "redshift_logging",
    "redshift_namespace_registration",
    "redshift_parameter_group",
    "redshift_partner",
    "redshift_resource_policy",
    "redshift_scheduled_action",
    "redshift_snapshot_copy",
    "redshift_snapshot_copy_grant",
    "redshift_snapshot_schedule",
    "redshift_snapshot_schedule_association",
    "redshift_subnet_group",
    "redshift_usage_limit",
    "redshiftdata_statement",
    "redshiftserverless_custom_domain_association",
    "redshiftserverless_endpoint_access",
    "redshiftserverless_namespace",
    "redshiftserverless_resource_policy",
    "redshiftserverless_snapshot",
    "redshiftserverless_usage_limit",
    "redshiftserverless_workgroup",
    "rekognition_collection",
    "rekognition_project",
    "rekognition_stream_processor",
    "resiliencehub_resiliency_policy",
    "resiliencehubv2_assertion",
    "resiliencehubv2_input_source",
    "resiliencehubv2_policy",
    "resiliencehubv2_service",
    "resiliencehubv2_service_function",
    "resiliencehubv2_system",
    "resiliencehubv2_user_journey",
    "resourceexplorer2_index",
    "resourceexplorer2_view",
    "resourcegroups_group",
    "resourcegroups_resource",
    "rolesanywhere_profile",
    "rolesanywhere_trust_anchor",
    "route",
    "route_table",
    "route_table_association",
    "route53_cidr_collection",
    "route53_cidr_location",
    "route53_delegation_set",
    "route53_domains_delegation_signer_record",
    "route53_domains_domain",
    "route53_domains_registered_domain",
    "route53_health_check",
    "route53_hosted_zone_dnssec",
    "route53_key_signing_key",
    "route53_profiles_association",
    "route53_profiles_profile",
    "route53_profiles_resource_association",
    "route53_query_log",
    "route53_record",
    "route53_records_exclusive",
    "route53_recoverycontrolconfig_cluster",
    "route53_recoverycontrolconfig_control_panel",
    "route53_recoverycontrolconfig_routing_control",
    "route53_recoverycontrolconfig_safety_rule",
    "route53_recoveryreadiness_cell",
    "route53_recoveryreadiness_readiness_check",
    "route53_recoveryreadiness_recovery_group",
    "route53_recoveryreadiness_resource_set",
    "route53_resolver_config",
    "route53_resolver_dnssec_config",
    "route53_resolver_endpoint",
    "route53_resolver_firewall_config",
    "route53_resolver_firewall_domain_list",
    "route53_resolver_firewall_rule",
    "route53_resolver_firewall_rule_group",
    "route53_resolver_firewall_rule_group_association",
    "route53_resolver_query_log_config",
    "route53_resolver_query_log_config_association",
    "route53_resolver_rule",
    "route53_resolver_rule_association",
    "route53_traffic_policy",
    "route53_traffic_policy_instance",
    "route53_vpc_association_authorization",
    "route53_zone",
    "route53_zone_association",
    "rum_app_monitor",
    "rum_metrics_destination",
    "s3_access_point",
    "s3_account_public_access_block",
    "s3_bucket",
    "s3_bucket_abac",
    "s3_bucket_accelerate_configuration",
    "s3_bucket_acl",
    "s3_bucket_analytics_configuration",
    "s3_bucket_cors_configuration",
    "s3_bucket_intelligent_tiering_configuration",
    "s3_bucket_inventory",
    "s3_bucket_lifecycle_configuration",
    "s3_bucket_logging",
    "s3_bucket_metadata_configuration",
    "s3_bucket_metric",
    "s3_bucket_notification",
    "s3_bucket_object",
    "s3_bucket_object_lock_configuration",
    "s3_bucket_ownership_controls",
    "s3_bucket_policy",
    "s3_bucket_public_access_block",
    "s3_bucket_replication_configuration",
    "s3_bucket_request_payment_configuration",
    "s3_bucket_server_side_encryption_configuration",
    "s3_bucket_versioning",
    "s3_bucket_website_configuration",
    "s3_control_access_grant",
    "s3_control_access_grants_instance",
    "s3_control_access_grants_instance_resource_policy",
    "s3_control_access_grants_location",
    "s3_control_access_point_policy",
    "s3_control_bucket",
    "s3_control_bucket_lifecycle_configuration",
    "s3_control_bucket_policy",
    "s3_control_directory_bucket_access_point_scope",
    "s3_control_multi_region_access_point",
    "s3_control_multi_region_access_point_policy",
    "s3_control_multi_region_access_point_routes",
    "s3_control_object_lambda_access_point",
    "s3_control_object_lambda_access_point_policy",
    "s3_control_storage_lens_configuration",
    "s3_directory_bucket",
    "s3_files_access_point",
    "s3_files_file_system",
    "s3_files_file_system_policy",
    "s3_files_mount_target",
    "s3_files_synchronization_configuration",
    "s3_object",
    "s3_object_copy",
    "s3_outposts_endpoint",
    "s3_tables_namespace",
    "s3_tables_table",
    "s3_tables_table_bucket",
    "s3_tables_table_bucket_policy",
    "s3_tables_table_bucket_replication",
    "s3_tables_table_policy",
    "s3_tables_table_replication",
    "s3_vectors_index",
    "s3_vectors_vector_bucket",
    "s3_vectors_vector_bucket_policy",
    "sagemaker_algorithm",
    "sagemaker_app",
    "sagemaker_app_image_config",
    "sagemaker_code_repository",
    "sagemaker_data_quality_job_definition",
    "sagemaker_device",
    "sagemaker_device_fleet",
    "sagemaker_domain",
    "sagemaker_endpoint",
    "sagemaker_endpoint_configuration",
    "sagemaker_feature_group",
    "sagemaker_flow_definition",
    "sagemaker_hub",
    "sagemaker_hub_content_reference",
    "sagemaker_human_task_ui",
    "sagemaker_hyper_parameter_tuning_job",
    "sagemaker_image",
    "sagemaker_image_version",
    "sagemaker_inference_component",
    "sagemaker_labeling_job",
    "sagemaker_mlflow_app",
    "sagemaker_mlflow_tracking_server",
    "sagemaker_model",
    "sagemaker_model_card",
    "sagemaker_model_card_export_job",
    "sagemaker_model_package_group",
    "sagemaker_model_package_group_policy",
    "sagemaker_monitoring_schedule",
    "sagemaker_notebook_instance",
    "sagemaker_notebook_instance_lifecycle_configuration",
    "sagemaker_pipeline",
    "sagemaker_project",
    "sagemaker_servicecatalog_portfolio_status",
    "sagemaker_space",
    "sagemaker_studio_lifecycle_config",
    "sagemaker_training_job",
    "sagemaker_user_profile",
    "sagemaker_workforce",
    "sagemaker_workteam",
    "savingsplans_savings_plan",
    "scheduler_schedule",
    "scheduler_schedule_group",
    "schemas_discoverer",
    "schemas_registry",
    "schemas_registry_policy",
    "schemas_schema",
    "secretsmanager_secret",
    "secretsmanager_secret_policy",
    "secretsmanager_secret_rotation",
    "secretsmanager_secret_version",
    "secretsmanager_tag",
    "security_group",
    "security_group_rule",
    "securityhub_account",
    "securityhub_account_v2",
    "securityhub_action_target",
    "securityhub_aggregator_v2",
    "securityhub_automation_rule",
    "securityhub_automation_rule_v2",
    "securityhub_configuration_policy",
    "securityhub_configuration_policy_association",
    "securityhub_connector_v2",
    "securityhub_feature_v2",
    "securityhub_finding_aggregator",
    "securityhub_insight",
    "securityhub_invite_accepter",
    "securityhub_member",
    "securityhub_organization_admin_account",
    "securityhub_organization_configuration",
    "securityhub_product_subscription",
    "securityhub_standards_control",
    "securityhub_standards_control_association",
    "securityhub_standards_subscription",
    "securitylake_aws_log_source",
    "securitylake_custom_log_source",
    "securitylake_data_lake",
    "securitylake_subscriber",
    "securitylake_subscriber_notification",
    "serverlessapplicationrepository_cloudformation_stack",
    "service_discovery_http_namespace",
    "service_discovery_instance",
    "service_discovery_private_dns_namespace",
    "service_discovery_public_dns_namespace",
    "service_discovery_service",
    "servicecatalog_budget_resource_association",
    "servicecatalog_constraint",
    "servicecatalog_organizations_access",
    "servicecatalog_portfolio",
    "servicecatalog_portfolio_share",
    "servicecatalog_principal_portfolio_association",
    "servicecatalog_product",
    "servicecatalog_product_portfolio_association",
    "servicecatalog_provisioned_product",
    "servicecatalog_provisioning_artifact",
    "servicecatalog_service_action",
    "servicecatalog_tag_option",
    "servicecatalog_tag_option_resource_association",
    "servicecatalogappregistry_application",
    "servicecatalogappregistry_attribute_group",
    "servicecatalogappregistry_attribute_group_association",
    "servicequotas_auto_management",
    "servicequotas_service_quota",
    "servicequotas_template",
    "servicequotas_template_association",
    "ses_active_receipt_rule_set",
    "ses_configuration_set",
    "ses_domain_dkim",
    "ses_domain_identity",
    "ses_domain_identity_verification",
    "ses_domain_mail_from",
    "ses_email_identity",
    "ses_event_destination",
    "ses_identity_notification_topic",
    "ses_identity_policy",
    "ses_receipt_filter",
    "ses_receipt_rule",
    "ses_receipt_rule_set",
    "ses_template",
    "sesv2_account_suppression_attributes",
    "sesv2_account_vdm_attributes",
    "sesv2_configuration_set",
    "sesv2_configuration_set_event_destination",
    "sesv2_contact_list",
    "sesv2_dedicated_ip_assignment",
    "sesv2_dedicated_ip_pool",
    "sesv2_email_identity",
    "sesv2_email_identity_feedback_attributes",
    "sesv2_email_identity_mail_from_attributes",
    "sesv2_email_identity_policy",
    "sesv2_multi_region_endpoint",
    "sesv2_tenant",
    "sesv2_tenant_resource_association",
    "sfn_activity",
    "sfn_alias",
    "sfn_state_machine",
    "shield_application_layer_automatic_response",
    "shield_drt_access_log_bucket_association",
    "shield_drt_access_role_arn_association",
    "shield_proactive_engagement",
    "shield_protection",
    "shield_protection_group",
    "shield_protection_health_check_association",
    "shield_subscription",
    "signer_signing_job",
    "signer_signing_profile",
    "signer_signing_profile_permission",
    "snapshot_create_volume_permission",
    "sns_platform_application",
    "sns_sms_preferences",
    "sns_topic",
    "sns_topic_data_protection_policy",
    "sns_topic_policy",
    "sns_topic_subscription",
    "spot_datafeed_subscription",
    "spot_fleet_request",
    "spot_instance_request",
    "sqs_queue",
    "sqs_queue_policy",
    "sqs_queue_redrive_allow_policy",
    "sqs_queue_redrive_policy",
    "ssm_activation",
    "ssm_association",
    "ssm_default_patch_baseline",
    "ssm_document",
    "ssm_maintenance_window",
    "ssm_maintenance_window_target",
    "ssm_maintenance_window_task",
    "ssm_parameter",
    "ssm_patch_baseline",
    "ssm_patch_group",
    "ssm_resource_data_sync",
    "ssm_service_setting",
    "ssmcontacts_contact",
    "ssmcontacts_contact_channel",
    "ssmcontacts_plan",
    "ssmcontacts_rotation",
    "ssmincidents_replication_set",
    "ssmincidents_response_plan",
    "ssmquicksetup_configuration_manager",
    "ssoadmin_account_assignment",
    "ssoadmin_application",
    "ssoadmin_application_access_scope",
    "ssoadmin_application_assignment",
    "ssoadmin_application_assignment_configuration",
    "ssoadmin_customer_managed_policy_attachment",
    "ssoadmin_customer_managed_policy_attachments_exclusive",
    "ssoadmin_instance_access_control_attributes",
    "ssoadmin_managed_policy_attachment",
    "ssoadmin_managed_policy_attachments_exclusive",
    "ssoadmin_permission_set",
    "ssoadmin_permission_set_inline_policy",
    "ssoadmin_permissions_boundary_attachment",
    "ssoadmin_region",
    "ssoadmin_trusted_token_issuer",
    "storagegateway_cache",
    "storagegateway_cached_iscsi_volume",
    "storagegateway_file_system_association",
    "storagegateway_gateway",
    "storagegateway_nfs_file_share",
    "storagegateway_smb_file_share",
    "storagegateway_stored_iscsi_volume",
    "storagegateway_tape_pool",
    "storagegateway_upload_buffer",
    "storagegateway_working_storage",
    "subnet",
    "swf_domain",
    "synthetics_canary",
    "synthetics_group",
    "synthetics_group_association",
    "timestreaminfluxdb_db_backup",
    "timestreaminfluxdb_db_cluster",
    "timestreaminfluxdb_db_instance",
    "timestreamquery_scheduled_query",
    "timestreamwrite_database",
    "timestreamwrite_table",
    "transcribe_language_model",
    "transcribe_medical_vocabulary",
    "transcribe_vocabulary",
    "transcribe_vocabulary_filter",
    "transfer_access",
    "transfer_agreement",
    "transfer_certificate",
    "transfer_connector",
    "transfer_host_key",
    "transfer_profile",
    "transfer_server",
    "transfer_ssh_key",
    "transfer_tag",
    "transfer_user",
    "transfer_web_app",
    "transfer_web_app_customization",
    "transfer_workflow",
    "uxc_account_customizations",
    "verifiedaccess_endpoint",
    "verifiedaccess_group",
    "verifiedaccess_instance",
    "verifiedaccess_instance_logging_configuration",
    "verifiedaccess_instance_trust_provider_attachment",
    "verifiedaccess_trust_provider",
    "verifiedpermissions_identity_source",
    "verifiedpermissions_policy",
    "verifiedpermissions_policy_store",
    "verifiedpermissions_policy_template",
    "verifiedpermissions_schema",
    "volume_attachment",
    "vpc",
    "vpc_block_public_access_exclusion",
    "vpc_block_public_access_options",
    "vpc_dhcp_options",
    "vpc_dhcp_options_association",
    "vpc_encryption_control",
    "vpc_endpoint",
    "vpc_endpoint_connection_accepter",
    "vpc_endpoint_connection_notification",
    "vpc_endpoint_policy",
    "vpc_endpoint_private_dns",
    "vpc_endpoint_route_table_association",
    "vpc_endpoint_security_group_association",
    "vpc_endpoint_service",
    "vpc_endpoint_service_allowed_principal",
    "vpc_endpoint_service_private_dns_verification",
    "vpc_endpoint_subnet_association",
    "vpc_ipam",
    "vpc_ipam_organization_admin_account",
    "vpc_ipam_pool",
    "vpc_ipam_pool_cidr",
    "vpc_ipam_pool_cidr_allocation",
    "vpc_ipam_preview_next_cidr",
    "vpc_ipam_resource_discovery",
    "vpc_ipam_resource_discovery_association",
    "vpc_ipam_scope",
    "vpc_ipv4_cidr_block_association",
    "vpc_ipv6_cidr_block_association",
    "vpc_network_performance_metric_subscription",
    "vpc_peering_connection",
    "vpc_peering_connection_accepter",
    "vpc_peering_connection_options",
    "vpc_route_server",
    "vpc_route_server_endpoint",
    "vpc_route_server_peer",
    "vpc_route_server_propagation",
    "vpc_route_server_vpc_association",
    "vpc_security_group_egress_rule",
    "vpc_security_group_ingress_rule",
    "vpc_security_group_rules_exclusive",
    "vpc_security_group_vpc_association",
    "vpclattice_access_log_subscription",
    "vpclattice_auth_policy",
    "vpclattice_domain_verification",
    "vpclattice_listener",
    "vpclattice_listener_rule",
    "vpclattice_resource_configuration",
    "vpclattice_resource_gateway",
    "vpclattice_resource_policy",
    "vpclattice_service",
    "vpclattice_service_network",
    "vpclattice_service_network_resource_association",
    "vpclattice_service_network_service_association",
    "vpclattice_service_network_vpc_association",
    "vpclattice_target_group",
    "vpclattice_target_group_attachment",
    "vpn_concentrator",
    "vpn_connection",
    "vpn_connection_route",
    "vpn_gateway",
    "vpn_gateway_attachment",
    "vpn_gateway_route_propagation",
    "waf_byte_match_set",
    "waf_geo_match_set",
    "waf_ipset",
    "waf_rate_based_rule",
    "waf_regex_match_set",
    "waf_regex_pattern_set",
    "waf_rule",
    "waf_rule_group",
    "waf_size_constraint_set",
    "waf_sql_injection_match_set",
    "waf_web_acl",
    "waf_xss_match_set",
    "wafregional_byte_match_set",
    "wafregional_geo_match_set",
    "wafregional_ipset",
    "wafregional_rate_based_rule",
    "wafregional_regex_match_set",
    "wafregional_regex_pattern_set",
    "wafregional_rule",
    "wafregional_rule_group",
    "wafregional_size_constraint_set",
    "wafregional_sql_injection_match_set",
    "wafregional_web_acl",
    "wafregional_web_acl_association",
    "wafregional_xss_match_set",
    "wafv2_api_key",
    "wafv2_ip_set",
    "wafv2_regex_pattern_set",
    "wafv2_rule_group",
    "wafv2_web_acl",
    "wafv2_web_acl_association",
    "wafv2_web_acl_logging_configuration",
    "wafv2_web_acl_rule",
    "wafv2_web_acl_rule_group_association",
    "workmail_default_domain",
    "workmail_domain",
    "workmail_group",
    "workmail_organization",
    "workmail_user",
    "workspaces_connection_alias",
    "workspaces_directory",
    "workspaces_ip_group",
    "workspaces_pool",
    "workspaces_workspace",
    "workspacesweb_browser_settings",
    "workspacesweb_browser_settings_association",
    "workspacesweb_data_protection_settings",
    "workspacesweb_data_protection_settings_association",
    "workspacesweb_identity_provider",
    "workspacesweb_ip_access_settings",
    "workspacesweb_ip_access_settings_association",
    "workspacesweb_network_settings",
    "workspacesweb_network_settings_association",
    "workspacesweb_portal",
    "workspacesweb_session_logger",
    "workspacesweb_session_logger_association",
    "workspacesweb_trust_store",
    "workspacesweb_trust_store_association",
    "workspacesweb_user_access_logging_settings",
    "workspacesweb_user_access_logging_settings_association",
    "workspacesweb_user_settings",
    "workspacesweb_user_settings_association",
    "xray_encryption_config",
    "xray_group",
    "xray_indexing_rule",
    "xray_resource_policy",
    "xray_sampling_rule",
    "xray_trace_segment_destination",
}

def __getattr__(name: str) -> object:
    if name in _SUBMODULES:
        mod = _importlib.import_module(f".{name}", __name__)
        globals()[name] = mod
        return mod
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

def __dir__() -> "list[str]":
    return [*__all__, *_SUBMODULES]

import sys as _sys
setattr(_sys.modules[__name__], "__getattr__", __getattr__)
setattr(_sys.modules[__name__], "__dir__", __dir__)
