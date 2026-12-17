"""
Type annotations for deadline service literal definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_deadline/literals/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_deadline.literals import AcceleratorNameType

    data: AcceleratorNameType = "a10g"
    ```
"""

import sys

if sys.version_info >= (3, 12):
    from typing import Literal
else:
    from typing_extensions import Literal


__all__ = (
    "AcceleratorNameType",
    "AcceleratorTypeType",
    "AutoScalingModeType",
    "AutoScalingStatusType",
    "BatchGetJobErrorCodeType",
    "BatchGetSessionActionErrorCodeType",
    "BatchGetSessionErrorCodeType",
    "BatchGetStepErrorCodeType",
    "BatchGetTaskErrorCodeType",
    "BatchGetWorkerErrorCodeType",
    "BatchUpdateJobErrorCodeType",
    "BatchUpdateTaskErrorCodeType",
    "BudgetActionTypeType",
    "BudgetStatusType",
    "ComparisonOperatorType",
    "CompletedStatusType",
    "CpuArchitectureTypeType",
    "CreateJobTargetTaskRunStatusType",
    "CustomerManagedFleetOperatingSystemFamilyType",
    "DeadlineCloudServiceName",
    "DefaultQueueBudgetActionType",
    "DependencyConsumerResolutionStatusType",
    "DesiredWorkerStatusType",
    "EbsVolumeTypeType",
    "Ec2MarketTypeType",
    "EnvironmentTemplateTypeType",
    "FileSystemLocationTypeType",
    "FleetActiveWaiterName",
    "FleetSoftwareAddOnNameType",
    "FleetStatusType",
    "GetSessionsStatisticsAggregationPaginatorName",
    "JobAttachmentsFileSystemType",
    "JobCompleteWaiterName",
    "JobCreateCompleteWaiterName",
    "JobEntityErrorCodeType",
    "JobLifecycleStatusType",
    "JobSucceededWaiterName",
    "JobTargetTaskRunStatusType",
    "JobTemplateTypeType",
    "LicenseEndpointDeletedWaiterName",
    "LicenseEndpointStatusType",
    "LicenseEndpointValidWaiterName",
    "ListAvailableMeteredProductsPaginatorName",
    "ListBudgetsPaginatorName",
    "ListFarmMembersPaginatorName",
    "ListFarmsPaginatorName",
    "ListFleetMembersPaginatorName",
    "ListFleetsPaginatorName",
    "ListJobMembersPaginatorName",
    "ListJobParameterDefinitionsPaginatorName",
    "ListJobsPaginatorName",
    "ListLicenseEndpointsPaginatorName",
    "ListLimitsPaginatorName",
    "ListMembershipsPaginatorName",
    "ListMeteredProductsPaginatorName",
    "ListMonitorsPaginatorName",
    "ListQueueEnvironmentsPaginatorName",
    "ListQueueFleetAssociationsPaginatorName",
    "ListQueueLimitAssociationsPaginatorName",
    "ListQueueMembersPaginatorName",
    "ListQueuesPaginatorName",
    "ListSessionActionsPaginatorName",
    "ListSessionsForWorkerPaginatorName",
    "ListSessionsPaginatorName",
    "ListStepConsumersPaginatorName",
    "ListStepDependenciesPaginatorName",
    "ListStepsPaginatorName",
    "ListStorageProfilesForQueuePaginatorName",
    "ListStorageProfilesPaginatorName",
    "ListTasksPaginatorName",
    "ListVolumesPaginatorName",
    "ListWorkersPaginatorName",
    "LogicalOperatorType",
    "MembershipLevelType",
    "MembershipResourceTypeType",
    "PaginatorName",
    "PathFormatType",
    "PeriodType",
    "PrincipalTypeType",
    "QueueBlockedReasonType",
    "QueueFleetAssociationStatusType",
    "QueueFleetAssociationStoppedWaiterName",
    "QueueLimitAssociationStatusType",
    "QueueLimitAssociationStoppedWaiterName",
    "QueueSchedulingBlockedWaiterName",
    "QueueSchedulingWaiterName",
    "QueueStatusType",
    "RangeConstraintType",
    "ResourceServiceName",
    "RunAsType",
    "SearchTermMatchingTypeType",
    "ServiceManagedFleetOperatingSystemFamilyType",
    "ServiceName",
    "SessionActionStatusType",
    "SessionLifecycleStatusType",
    "SessionLifecycleTargetStatusType",
    "SessionsStatisticsAggregationStatusType",
    "SortOrderType",
    "StepLifecycleStatusType",
    "StepParameterTypeType",
    "StepTargetTaskRunStatusType",
    "StorageProfileOperatingSystemFamilyType",
    "TagPropagationModeType",
    "TaskRunStatusType",
    "TaskTargetRunStatusType",
    "UpdateJobLifecycleStatusType",
    "UpdateQueueFleetAssociationStatusType",
    "UpdateQueueLimitAssociationStatusType",
    "UpdatedWorkerStatusType",
    "UsageGroupByFieldType",
    "UsageStatisticType",
    "UsageTypeType",
    "VolumeStateType",
    "WaiterName",
    "WorkerStatusType",
)


AcceleratorNameType = Literal["a10g", "l4", "l40s", "rtx-pro-4500", "rtx-pro-server-6000", "t4"]
AcceleratorTypeType = Literal["gpu"]
AutoScalingModeType = Literal["EVENT_BASED_AUTO_SCALING", "NO_SCALING"]
AutoScalingStatusType = Literal["GROWING", "SHRINKING", "STEADY"]
BatchGetJobErrorCodeType = Literal[
    "AccessDeniedException",
    "InternalServerErrorException",
    "ResourceNotFoundException",
    "ThrottlingException",
    "ValidationException",
]
BatchGetSessionActionErrorCodeType = Literal[
    "InternalServerErrorException", "ResourceNotFoundException", "ValidationException"
]
BatchGetSessionErrorCodeType = Literal[
    "InternalServerErrorException", "ResourceNotFoundException", "ValidationException"
]
BatchGetStepErrorCodeType = Literal[
    "AccessDeniedException",
    "InternalServerErrorException",
    "ResourceNotFoundException",
    "ThrottlingException",
    "ValidationException",
]
BatchGetTaskErrorCodeType = Literal[
    "AccessDeniedException",
    "InternalServerErrorException",
    "ResourceNotFoundException",
    "ThrottlingException",
    "ValidationException",
]
BatchGetWorkerErrorCodeType = Literal[
    "InternalServerErrorException", "ResourceNotFoundException", "ValidationException"
]
BatchUpdateJobErrorCodeType = Literal[
    "AccessDeniedException",
    "ConflictException",
    "InternalServerErrorException",
    "ResourceNotFoundException",
    "ThrottlingException",
    "ValidationException",
]
BatchUpdateTaskErrorCodeType = Literal[
    "AccessDeniedException",
    "ConflictException",
    "InternalServerErrorException",
    "ResourceNotFoundException",
    "ThrottlingException",
    "ValidationException",
]
BudgetActionTypeType = Literal[
    "STOP_SCHEDULING_AND_CANCEL_TASKS", "STOP_SCHEDULING_AND_COMPLETE_TASKS"
]
BudgetStatusType = Literal["ACTIVE", "INACTIVE"]
ComparisonOperatorType = Literal[
    "ALL_NOT_EQUALS",
    "ANY_EQUALS",
    "EQUAL",
    "GREATER_THAN",
    "GREATER_THAN_EQUAL_TO",
    "LESS_THAN",
    "LESS_THAN_EQUAL_TO",
    "NOT_EQUAL",
]
CompletedStatusType = Literal["CANCELED", "FAILED", "INTERRUPTED", "NEVER_ATTEMPTED", "SUCCEEDED"]
CpuArchitectureTypeType = Literal["arm64", "x86_64"]
CreateJobTargetTaskRunStatusType = Literal["READY", "SUSPENDED"]
CustomerManagedFleetOperatingSystemFamilyType = Literal["LINUX", "MACOS", "WINDOWS"]
DefaultQueueBudgetActionType = Literal[
    "NONE", "STOP_SCHEDULING_AND_CANCEL_TASKS", "STOP_SCHEDULING_AND_COMPLETE_TASKS"
]
DependencyConsumerResolutionStatusType = Literal["RESOLVED", "UNRESOLVED"]
DesiredWorkerStatusType = Literal["STOPPED"]
EbsVolumeTypeType = Literal["gp3"]
Ec2MarketTypeType = Literal["on-demand", "spot", "wait-and-save"]
EnvironmentTemplateTypeType = Literal["JSON", "YAML"]
FileSystemLocationTypeType = Literal["LOCAL", "SHARED"]
FleetActiveWaiterName = Literal["fleet_active"]
FleetSoftwareAddOnNameType = Literal["docker"]
FleetStatusType = Literal[
    "ACTIVE",
    "CREATE_FAILED",
    "CREATE_IN_PROGRESS",
    "SUSPENDED",
    "UPDATE_FAILED",
    "UPDATE_IN_PROGRESS",
]
GetSessionsStatisticsAggregationPaginatorName = Literal["get_sessions_statistics_aggregation"]
JobAttachmentsFileSystemType = Literal["COPIED", "VIRTUAL"]
JobCompleteWaiterName = Literal["job_complete"]
JobCreateCompleteWaiterName = Literal["job_create_complete"]
JobEntityErrorCodeType = Literal[
    "AccessDeniedException",
    "ConflictException",
    "InternalServerException",
    "MaxPayloadSizeExceeded",
    "ResourceNotFoundException",
    "ValidationException",
]
JobLifecycleStatusType = Literal[
    "ARCHIVED",
    "CREATE_COMPLETE",
    "CREATE_FAILED",
    "CREATE_IN_PROGRESS",
    "UPDATE_FAILED",
    "UPDATE_IN_PROGRESS",
    "UPDATE_SUCCEEDED",
    "UPLOAD_FAILED",
    "UPLOAD_IN_PROGRESS",
]
JobSucceededWaiterName = Literal["job_succeeded"]
JobTargetTaskRunStatusType = Literal[
    "CANCELED", "FAILED", "PENDING", "READY", "SUCCEEDED", "SUSPENDED"
]
JobTemplateTypeType = Literal["JSON", "YAML"]
LicenseEndpointDeletedWaiterName = Literal["license_endpoint_deleted"]
LicenseEndpointStatusType = Literal[
    "CREATE_IN_PROGRESS", "DELETE_IN_PROGRESS", "NOT_READY", "READY"
]
LicenseEndpointValidWaiterName = Literal["license_endpoint_valid"]
ListAvailableMeteredProductsPaginatorName = Literal["list_available_metered_products"]
ListBudgetsPaginatorName = Literal["list_budgets"]
ListFarmMembersPaginatorName = Literal["list_farm_members"]
ListFarmsPaginatorName = Literal["list_farms"]
ListFleetMembersPaginatorName = Literal["list_fleet_members"]
ListFleetsPaginatorName = Literal["list_fleets"]
ListJobMembersPaginatorName = Literal["list_job_members"]
ListJobParameterDefinitionsPaginatorName = Literal["list_job_parameter_definitions"]
ListJobsPaginatorName = Literal["list_jobs"]
ListLicenseEndpointsPaginatorName = Literal["list_license_endpoints"]
ListLimitsPaginatorName = Literal["list_limits"]
ListMembershipsPaginatorName = Literal["list_memberships"]
ListMeteredProductsPaginatorName = Literal["list_metered_products"]
ListMonitorsPaginatorName = Literal["list_monitors"]
ListQueueEnvironmentsPaginatorName = Literal["list_queue_environments"]
ListQueueFleetAssociationsPaginatorName = Literal["list_queue_fleet_associations"]
ListQueueLimitAssociationsPaginatorName = Literal["list_queue_limit_associations"]
ListQueueMembersPaginatorName = Literal["list_queue_members"]
ListQueuesPaginatorName = Literal["list_queues"]
ListSessionActionsPaginatorName = Literal["list_session_actions"]
ListSessionsForWorkerPaginatorName = Literal["list_sessions_for_worker"]
ListSessionsPaginatorName = Literal["list_sessions"]
ListStepConsumersPaginatorName = Literal["list_step_consumers"]
ListStepDependenciesPaginatorName = Literal["list_step_dependencies"]
ListStepsPaginatorName = Literal["list_steps"]
ListStorageProfilesForQueuePaginatorName = Literal["list_storage_profiles_for_queue"]
ListStorageProfilesPaginatorName = Literal["list_storage_profiles"]
ListTasksPaginatorName = Literal["list_tasks"]
ListVolumesPaginatorName = Literal["list_volumes"]
ListWorkersPaginatorName = Literal["list_workers"]
LogicalOperatorType = Literal["AND", "OR"]
MembershipLevelType = Literal["CONTRIBUTOR", "MANAGER", "OWNER", "VIEWER"]
MembershipResourceTypeType = Literal["FARM", "FLEET", "JOB", "QUEUE"]
PathFormatType = Literal["posix", "windows"]
PeriodType = Literal["DAILY", "HOURLY", "MONTHLY", "WEEKLY"]
PrincipalTypeType = Literal["GROUP", "USER"]
QueueBlockedReasonType = Literal["BUDGET_THRESHOLD_REACHED", "NO_BUDGET_CONFIGURED"]
QueueFleetAssociationStatusType = Literal[
    "ACTIVE", "STOPPED", "STOP_SCHEDULING_AND_CANCEL_TASKS", "STOP_SCHEDULING_AND_COMPLETE_TASKS"
]
QueueFleetAssociationStoppedWaiterName = Literal["queue_fleet_association_stopped"]
QueueLimitAssociationStatusType = Literal[
    "ACTIVE", "STOPPED", "STOP_LIMIT_USAGE_AND_CANCEL_TASKS", "STOP_LIMIT_USAGE_AND_COMPLETE_TASKS"
]
QueueLimitAssociationStoppedWaiterName = Literal["queue_limit_association_stopped"]
QueueSchedulingBlockedWaiterName = Literal["queue_scheduling_blocked"]
QueueSchedulingWaiterName = Literal["queue_scheduling"]
QueueStatusType = Literal["IDLE", "SCHEDULING", "SCHEDULING_BLOCKED"]
RangeConstraintType = Literal["CONTIGUOUS", "NONCONTIGUOUS"]
RunAsType = Literal["QUEUE_CONFIGURED_USER", "WORKER_AGENT_USER"]
SearchTermMatchingTypeType = Literal["CONTAINS", "FUZZY_MATCH"]
ServiceManagedFleetOperatingSystemFamilyType = Literal["LINUX", "WINDOWS"]
SessionActionStatusType = Literal[
    "ASSIGNED",
    "CANCELED",
    "CANCELING",
    "FAILED",
    "INTERRUPTED",
    "NEVER_ATTEMPTED",
    "RECLAIMED",
    "RECLAIMING",
    "RUNNING",
    "SCHEDULED",
    "SUCCEEDED",
]
SessionLifecycleStatusType = Literal[
    "ENDED", "STARTED", "UPDATE_FAILED", "UPDATE_IN_PROGRESS", "UPDATE_SUCCEEDED"
]
SessionLifecycleTargetStatusType = Literal["ENDED"]
SessionsStatisticsAggregationStatusType = Literal["COMPLETED", "FAILED", "IN_PROGRESS", "TIMEOUT"]
SortOrderType = Literal["ASCENDING", "DESCENDING"]
StepLifecycleStatusType = Literal[
    "CREATE_COMPLETE", "UPDATE_FAILED", "UPDATE_IN_PROGRESS", "UPDATE_SUCCEEDED"
]
StepParameterTypeType = Literal["CHUNK_INT", "FLOAT", "INT", "PATH", "STRING"]
StepTargetTaskRunStatusType = Literal[
    "CANCELED", "FAILED", "PENDING", "READY", "SUCCEEDED", "SUSPENDED"
]
StorageProfileOperatingSystemFamilyType = Literal["LINUX", "MACOS", "WINDOWS"]
TagPropagationModeType = Literal["NO_PROPAGATION", "PROPAGATE_TAGS_TO_WORKERS_AT_LAUNCH"]
TaskRunStatusType = Literal[
    "ASSIGNED",
    "CANCELED",
    "FAILED",
    "INTERRUPTING",
    "NOT_COMPATIBLE",
    "PENDING",
    "READY",
    "RUNNING",
    "SCHEDULED",
    "STARTING",
    "SUCCEEDED",
    "SUSPENDED",
]
TaskTargetRunStatusType = Literal[
    "CANCELED", "FAILED", "PENDING", "READY", "SUCCEEDED", "SUSPENDED"
]
UpdateJobLifecycleStatusType = Literal["ARCHIVED"]
UpdateQueueFleetAssociationStatusType = Literal[
    "ACTIVE", "STOP_SCHEDULING_AND_CANCEL_TASKS", "STOP_SCHEDULING_AND_COMPLETE_TASKS"
]
UpdateQueueLimitAssociationStatusType = Literal[
    "ACTIVE", "STOP_LIMIT_USAGE_AND_CANCEL_TASKS", "STOP_LIMIT_USAGE_AND_COMPLETE_TASKS"
]
UpdatedWorkerStatusType = Literal["STARTED", "STOPPED", "STOPPING"]
UsageGroupByFieldType = Literal[
    "FLEET_ID",
    "INSTANCE_TYPE",
    "JOB_ID",
    "LICENSE_PRODUCT",
    "QUEUE_ID",
    "REGION",
    "USAGE_TYPE",
    "USER_ID",
]
UsageStatisticType = Literal["AVG", "MAX", "MIN", "SUM"]
UsageTypeType = Literal["COMPUTE", "COMPUTE_IDLE", "LICENSE", "PERSISTENT_VOLUME"]
VolumeStateType = Literal[
    "AVAILABLE", "IN_USE", "PENDING_ATTACHMENT", "PENDING_CREATION", "PENDING_DELETION"
]
WorkerStatusType = Literal[
    "CREATED",
    "IDLE",
    "NOT_COMPATIBLE",
    "NOT_RESPONDING",
    "RUNNING",
    "STARTED",
    "STOPPED",
    "STOPPING",
]
DeadlineCloudServiceName = Literal["deadline"]
ServiceName = Literal[
    "abuse-signal",
    "accessanalyzer",
    "account",
    "account-access",
    "account-access-runtime",
    "acm",
    "acm-pca",
    "agent-discovery",
    "agent-registry",
    "agent-registry-control",
    "aiops",
    "amp",
    "amplify",
    "amplifybackend",
    "amplifygen3",
    "amplifyuibuilder",
    "apigateway",
    "apigatewaymanagementapi",
    "apigatewayv2",
    "apiportal",
    "appconfig",
    "appconfigcloudextension",
    "appconfigdata",
    "appfabric",
    "appflow",
    "appintegrations",
    "application-autoscaling",
    "application-insights",
    "application-signals",
    "applicationcostprofiler",
    "appmesh",
    "appmonetization",
    "apprunner",
    "appstream",
    "appsync",
    "arc-region-switch",
    "arc-zonal-shift",
    "artifact",
    "assurance",
    "athena",
    "auditmanager",
    "autoscaling",
    "autoscaling-plans",
    "b2bi",
    "backup",
    "backup-external",
    "backup-gateway",
    "backupsearch",
    "batch",
    "bcm-dashboards",
    "bcm-data-exports",
    "bcm-pricing-calculator",
    "bcm-recommended-actions",
    "bedrock",
    "bedrock-agent",
    "bedrock-agent-runtime",
    "bedrock-agentcore",
    "bedrock-agentcore-control",
    "bedrock-data-automation",
    "bedrock-data-automation-runtime",
    "bedrock-runtime",
    "billing",
    "billingconductor",
    "braket",
    "budgets",
    "ce",
    "chatbot",
    "chime",
    "chime-sdk-identity",
    "chime-sdk-media-pipelines",
    "chime-sdk-meetings",
    "chime-sdk-messaging",
    "chime-sdk-voice",
    "cleanrooms",
    "cleanroomsml",
    "cloud9",
    "cloudcontrol",
    "clouddirectory",
    "cloudextensions",
    "cloudformation",
    "cloudfront",
    "cloudfront-keyvaluestore",
    "cloudhsm",
    "cloudhsmv2",
    "cloudsearch",
    "cloudsearchdomain",
    "cloudtrail",
    "cloudtrail-data",
    "cloudwatch",
    "cloudwatchomni",
    "coda",
    "coda-access",
    "codeartifact",
    "codebuild",
    "codecatalyst",
    "codecommit",
    "codeconnections",
    "codedeploy",
    "codeguru-reviewer",
    "codeguru-security",
    "codeguruprofiler",
    "codepipeline",
    "codestar-connections",
    "codestar-notifications",
    "cognito-identity",
    "cognito-idp",
    "cognito-sync",
    "comprehend",
    "comprehendmedical",
    "compute-optimizer",
    "compute-optimizer-automation",
    "config",
    "connect",
    "connect-contact-lens",
    "connectcampaigns",
    "connectcampaignsv2",
    "connectcases",
    "connecthealth",
    "connectparticipant",
    "connectscheduling",
    "context",
    "continuum",
    "controlcatalog",
    "controltower",
    "cost-optimization-hub",
    "credentialbroker",
    "credentialbroker-control",
    "cur",
    "customer-profiles",
    "databrew",
    "dataexchange",
    "datapipeline",
    "datasync",
    "datazone",
    "dax",
    "deadline",
    "detective",
    "devicefarm",
    "devops-agent",
    "devops-guru",
    "directconnect",
    "discovery",
    "dlm",
    "dms",
    "docdb",
    "docdb-elastic",
    "drs",
    "ds",
    "ds-data",
    "dsql",
    "dynamodb",
    "dynamodbstreams",
    "ebs",
    "ec2",
    "ec2-instance-connect",
    "ecr",
    "ecr-public",
    "ecs",
    "efs",
    "eks",
    "eks-auth",
    "elasticache",
    "elasticbeanstalk",
    "elb",
    "elb-proxy",
    "elbv2",
    "elementalinference",
    "emr",
    "emr-containers",
    "emr-serverless",
    "endusermessaging",
    "entityresolution",
    "es",
    "eventbridgev2",
    "events",
    "evs",
    "firehose",
    "fis",
    "fms",
    "forecast",
    "forecastquery",
    "frauddetector",
    "freetier",
    "fsx",
    "gamelift",
    "gameliftstreams",
    "geo-maps",
    "geo-places",
    "geo-routes",
    "glacier",
    "globalaccelerator",
    "glue",
    "grafana",
    "greengrass",
    "greengrassv2",
    "groundstation",
    "guardduty",
    "health",
    "healthlake",
    "iam",
    "iam-toolbox",
    "identitystore",
    "imagebuilder",
    "importexport",
    "inspector",
    "inspector-scan",
    "inspector2",
    "interconnect",
    "internetmonitor",
    "invoicing",
    "iot",
    "iot-data",
    "iot-jobs-data",
    "iot-managed-integrations",
    "iotdeviceadvisor",
    "iotfleetwise",
    "iotsecuretunneling",
    "iotsitewise",
    "iotthingsgraph",
    "iottwinmaker",
    "iotwireless",
    "ivs",
    "ivs-realtime",
    "ivschat",
    "kafka",
    "kafkaconnect",
    "kendra",
    "kendra-ranking",
    "keyspaces",
    "keyspacesstreams",
    "kinesis",
    "kinesis-video-archived-media",
    "kinesis-video-media",
    "kinesis-video-signaling",
    "kinesis-video-webrtc-storage",
    "kinesisanalytics",
    "kinesisanalyticsv2",
    "kinesisvideo",
    "kms",
    "lakeformation",
    "lambda",
    "lambda-core",
    "lambda-microvms",
    "lambda-web",
    "launch-wizard",
    "lex-models",
    "lex-runtime",
    "lexv2-models",
    "lexv2-runtime",
    "license-manager",
    "license-manager-linux-subscriptions",
    "license-manager-user-subscriptions",
    "lightsail",
    "location",
    "logs",
    "lookoutequipment",
    "m2",
    "machinelearning",
    "macie2",
    "mailmanager",
    "managedblockchain",
    "managedblockchain-query",
    "marketplace-agreement",
    "marketplace-catalog",
    "marketplace-deployment",
    "marketplace-discovery",
    "marketplace-entitlement",
    "marketplace-reporting",
    "marketplacecommerceanalytics",
    "mediaconnect",
    "mediaconvert",
    "medialive",
    "mediapackage",
    "mediapackage-vod",
    "mediapackagev2",
    "mediastore",
    "mediastore-data",
    "mediatailor",
    "medical-imaging",
    "memorydb",
    "meteringmarketplace",
    "mgh",
    "mgn",
    "migration-hub-refactor-spaces",
    "migrationhub-config",
    "migrationhuborchestrator",
    "migrationhubstrategy",
    "mpa",
    "mq",
    "mturk",
    "mwaa",
    "mwaa-serverless",
    "neptune",
    "neptune-graph",
    "neptunedata",
    "network-firewall",
    "network-security-manager",
    "networkflowmonitor",
    "networkmanager",
    "networkmonitor",
    "notifications",
    "notificationscontacts",
    "nova-act",
    "oam",
    "observabilityadmin",
    "odb",
    "omics",
    "opensearch",
    "opensearchmemory",
    "opensearchserverless",
    "organizations",
    "osis",
    "outposts",
    "partnercentral-account",
    "partnercentral-analytics",
    "partnercentral-benefits",
    "partnercentral-channel",
    "partnercentral-marketing",
    "partnercentral-revenue-measurement",
    "partnercentral-selling",
    "payment-cryptography",
    "payment-cryptography-data",
    "payments",
    "pca-connector-ad",
    "pca-connector-scep",
    "pcs",
    "personalize",
    "personalize-events",
    "personalize-runtime",
    "pi",
    "pinpoint",
    "pinpoint-email",
    "pinpoint-sms-voice",
    "pinpoint-sms-voice-v2",
    "pipes",
    "polly",
    "pricing",
    "pricing-plan-manager",
    "proton",
    "qapps",
    "qbusiness",
    "qconnect",
    "quicksight",
    "ram",
    "rbin",
    "rds",
    "rds-data",
    "redshift",
    "redshift-data",
    "redshift-serverless",
    "rekognition",
    "repostspace",
    "resiliencehub",
    "resiliencehubv2",
    "resource-explorer-2",
    "resource-groups",
    "resourcegroupstaggingapi",
    "rolesanywhere",
    "route53",
    "route53-recovery-cluster",
    "route53-recovery-control-config",
    "route53-recovery-readiness",
    "route53domains",
    "route53globalresolver",
    "route53profiles",
    "route53resolver",
    "rtbfabric",
    "rum",
    "s3",
    "s3control",
    "s3files",
    "s3outposts",
    "s3tables",
    "s3vectors",
    "sagemaker",
    "sagemaker-a2i-runtime",
    "sagemaker-edge",
    "sagemaker-featurestore-runtime",
    "sagemaker-gateway-runtime",
    "sagemaker-geospatial",
    "sagemaker-inference-router-runtime",
    "sagemaker-metrics",
    "sagemaker-runtime",
    "sagemakerjobruntime",
    "sagemakertrainingsessionruntime",
    "savingsplans",
    "scheduler",
    "schemas",
    "sdb",
    "secretsmanager",
    "security-ir",
    "securityagent",
    "securityhub",
    "securitylake",
    "serverlessrepo",
    "service-quotas",
    "servicecatalog",
    "servicecatalog-appregistry",
    "servicediscovery",
    "ses",
    "sesv2",
    "shield",
    "signer",
    "signer-data",
    "signin",
    "simpledbv2",
    "snow-device-management",
    "snowball",
    "sns",
    "socialmessaging",
    "sqs",
    "ssm",
    "ssm-contacts",
    "ssm-guiconnect",
    "ssm-incidents",
    "ssm-quicksetup",
    "ssm-sap",
    "sso",
    "sso-admin",
    "sso-oidc",
    "startups",
    "stepfunctions",
    "storagegateway",
    "sts",
    "supplychain",
    "support",
    "support-app",
    "supportauthz",
    "sustainability",
    "swf",
    "synthetics",
    "taxsettings",
    "textract",
    "timestream-influxdb",
    "timestream-query",
    "timestream-write",
    "transcribe",
    "transfer",
    "translate",
    "trustedadvisor",
    "uxc",
    "verifiedpermissions",
    "voice-id",
    "vpc-lattice",
    "waf",
    "waf-regional",
    "wafv2",
    "wellarchitected",
    "wickr",
    "wisdom",
    "workdocs",
    "workmail",
    "workmailmessageflow",
    "workspaces",
    "workspaces-instances",
    "workspaces-thin-client",
    "workspaces-web",
    "xray",
]
ResourceServiceName = Literal[
    "cloudformation", "cloudwatch", "dynamodb", "ec2", "glacier", "iam", "s3", "sns", "sqs"
]
PaginatorName = Literal[
    "get_sessions_statistics_aggregation",
    "list_available_metered_products",
    "list_budgets",
    "list_farm_members",
    "list_farms",
    "list_fleet_members",
    "list_fleets",
    "list_job_members",
    "list_job_parameter_definitions",
    "list_jobs",
    "list_license_endpoints",
    "list_limits",
    "list_memberships",
    "list_metered_products",
    "list_monitors",
    "list_queue_environments",
    "list_queue_fleet_associations",
    "list_queue_limit_associations",
    "list_queue_members",
    "list_queues",
    "list_session_actions",
    "list_sessions",
    "list_sessions_for_worker",
    "list_step_consumers",
    "list_step_dependencies",
    "list_steps",
    "list_storage_profiles",
    "list_storage_profiles_for_queue",
    "list_tasks",
    "list_volumes",
    "list_workers",
]
WaiterName = Literal[
    "fleet_active",
    "job_complete",
    "job_create_complete",
    "job_succeeded",
    "license_endpoint_deleted",
    "license_endpoint_valid",
    "queue_fleet_association_stopped",
    "queue_limit_association_stopped",
    "queue_scheduling",
    "queue_scheduling_blocked",
]
