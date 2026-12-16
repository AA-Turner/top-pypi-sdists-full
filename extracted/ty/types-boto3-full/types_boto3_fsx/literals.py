"""
Type annotations for fsx service literal definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_fsx/literals/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_fsx.literals import AdministrativeActionTypeType

    data: AdministrativeActionTypeType = "DOWNLOAD_DATA_FROM_BACKUP"
    ```
"""

import sys

if sys.version_info >= (3, 12):
    from typing import Literal
else:
    from typing_extensions import Literal


__all__ = (
    "AdministrativeActionTypeType",
    "AliasLifecycleType",
    "AllowedSvmModeType",
    "AutoImportPolicyTypeType",
    "AutocommitPeriodTypeType",
    "BackupLifecycleType",
    "BackupTypeType",
    "CloneSplitActionType",
    "ClusterPeerFilterNameType",
    "ClusterPeerLifecycleType",
    "DataCompressionTypeType",
    "DataRepositoryLifecycleType",
    "DataRepositoryTaskFilterNameType",
    "DataRepositoryTaskLifecycleType",
    "DataRepositoryTaskTypeType",
    "DeleteFileSystemOpenZFSOptionType",
    "DeleteOpenZFSVolumeOptionType",
    "DescribeBackupsPaginatorName",
    "DescribeClusterPeersPaginatorName",
    "DescribeFileSystemsPaginatorName",
    "DescribeS3AccessPointAttachmentsPaginatorName",
    "DescribeSnapmirrorPoliciesPaginatorName",
    "DescribeSnapmirrorRelationshipsPaginatorName",
    "DescribeSnapshotPoliciesPaginatorName",
    "DescribeSnapshotsPaginatorName",
    "DescribeStorageVirtualMachinePeersPaginatorName",
    "DescribeStorageVirtualMachinesPaginatorName",
    "DescribeVolumesPaginatorName",
    "DiskIopsConfigurationModeType",
    "DriveCacheTypeType",
    "EventTypeType",
    "FSxServiceName",
    "FileCacheLifecycleType",
    "FileCacheLustreDeploymentTypeType",
    "FileCacheTypeType",
    "FileSystemLifecycleType",
    "FileSystemMaintenanceOperationType",
    "FileSystemTypeType",
    "FilterNameType",
    "FlexCacheEndpointTypeType",
    "InputOntapVolumeTypeType",
    "ListTagsForResourcePaginatorName",
    "LustreAccessAuditLogLevelType",
    "LustreDeploymentTypeType",
    "LustreReadCacheSizingModeType",
    "MetadataConfigurationModeType",
    "NetworkTypeType",
    "NfsVersionType",
    "OntapDeploymentTypeType",
    "OntapFileSystemUserTypeType",
    "OntapVolumeTypeType",
    "OpenZFSCopyStrategyType",
    "OpenZFSDataCompressionTypeType",
    "OpenZFSDeploymentTypeType",
    "OpenZFSFileSystemUserTypeType",
    "OpenZFSQuotaTypeType",
    "OpenZFSReadCacheSizingModeType",
    "PaginatorName",
    "PrivilegedDeleteType",
    "RegionName",
    "ReportFormatType",
    "ReportScopeType",
    "ResourceServiceName",
    "ResourceTypeType",
    "RestoreOpenZFSVolumeOptionType",
    "RetentionPeriodTypeType",
    "S3AccessPointAttachmentLifecycleType",
    "S3AccessPointAttachmentTypeType",
    "S3AccessPointAttachmentsFilterNameType",
    "SecurityStyleType",
    "ServiceName",
    "SnaplockTypeType",
    "SnapmirrorPolicyFilterNameType",
    "SnapmirrorPolicyLifecycleType",
    "SnapmirrorPolicyScopeType",
    "SnapmirrorPolicySnapshotCopyModeType",
    "SnapmirrorRelationshipFilterNameType",
    "SnapmirrorRelationshipLifecycleType",
    "SnapmirrorRelationshipStateType",
    "SnapshotFilterNameType",
    "SnapshotLifecycleType",
    "SnapshotPolicyFilterNameType",
    "SnapshotPolicyLifecycleType",
    "SnapshotPolicyRetentionPeriodTypeType",
    "SnapshotPolicyScopeType",
    "SnapshotTypeType",
    "StatusType",
    "StorageTypeType",
    "StorageVirtualMachineFilterNameType",
    "StorageVirtualMachineLifecycleType",
    "StorageVirtualMachinePeerApplicationType",
    "StorageVirtualMachinePeerFilterNameType",
    "StorageVirtualMachinePeerLifecycleType",
    "StorageVirtualMachinePeerStateType",
    "StorageVirtualMachinePeerUpdateStateType",
    "StorageVirtualMachineRootVolumeSecurityStyleType",
    "StorageVirtualMachineSubtypeType",
    "TieringPolicyNameType",
    "UnitType",
    "UpdatableSnapmirrorRelationshipStateType",
    "UpdateOpenZFSVolumeOptionType",
    "VolumeFilterNameType",
    "VolumeLifecycleType",
    "VolumeStyleType",
    "VolumeTypeType",
    "WindowsAccessAuditLogLevelType",
    "WindowsDeploymentTypeType",
)


AdministrativeActionTypeType = Literal[
    "DOWNLOAD_DATA_FROM_BACKUP",
    "FILE_SYSTEM_ALIAS_ASSOCIATION",
    "FILE_SYSTEM_ALIAS_DISASSOCIATION",
    "FILE_SYSTEM_UPDATE",
    "IOPS_OPTIMIZATION",
    "MISCONFIGURED_STATE_RECOVERY",
    "RELEASE_NFS_V3_LOCKS",
    "SNAPSHOT_UPDATE",
    "STORAGE_OPTIMIZATION",
    "STORAGE_TYPE_OPTIMIZATION",
    "THROUGHPUT_OPTIMIZATION",
    "VOLUME_CLONE_SPLIT",
    "VOLUME_INITIALIZE_WITH_SNAPSHOT",
    "VOLUME_RESTORE",
    "VOLUME_UPDATE",
    "VOLUME_UPDATE_WITH_SNAPSHOT",
]
AliasLifecycleType = Literal["AVAILABLE", "CREATE_FAILED", "CREATING", "DELETE_FAILED", "DELETING"]
AllowedSvmModeType = Literal["ALL", "NONE", "SPECIFIED"]
AutoImportPolicyTypeType = Literal["NEW", "NEW_CHANGED", "NEW_CHANGED_DELETED", "NONE"]
AutocommitPeriodTypeType = Literal["DAYS", "HOURS", "MINUTES", "MONTHS", "NONE", "YEARS"]
BackupLifecycleType = Literal[
    "AVAILABLE", "COPYING", "CREATING", "DELETED", "FAILED", "PENDING", "TRANSFERRING"
]
BackupTypeType = Literal["AUTOMATIC", "AWS_BACKUP", "USER_INITIATED"]
CloneSplitActionType = Literal["START"]
ClusterPeerFilterNameType = Literal["file-system-id"]
ClusterPeerLifecycleType = Literal["CREATED", "CREATING", "DELETING", "FAILED"]
DataCompressionTypeType = Literal["LZ4", "NONE"]
DataRepositoryLifecycleType = Literal[
    "AVAILABLE", "CREATING", "DELETING", "FAILED", "MISCONFIGURED", "UPDATING"
]
DataRepositoryTaskFilterNameType = Literal[
    "data-repository-association-id", "file-cache-id", "file-system-id", "task-lifecycle"
]
DataRepositoryTaskLifecycleType = Literal[
    "CANCELED", "CANCELING", "EXECUTING", "FAILED", "PENDING", "SUCCEEDED"
]
DataRepositoryTaskTypeType = Literal[
    "AUTO_RELEASE_DATA",
    "EXPORT_TO_REPOSITORY",
    "IMPORT_METADATA_FROM_REPOSITORY",
    "RELEASE_DATA_FROM_FILESYSTEM",
]
DeleteFileSystemOpenZFSOptionType = Literal["DELETE_CHILD_VOLUMES_AND_SNAPSHOTS"]
DeleteOpenZFSVolumeOptionType = Literal["DELETE_CHILD_VOLUMES_AND_SNAPSHOTS"]
DescribeBackupsPaginatorName = Literal["describe_backups"]
DescribeClusterPeersPaginatorName = Literal["describe_cluster_peers"]
DescribeFileSystemsPaginatorName = Literal["describe_file_systems"]
DescribeS3AccessPointAttachmentsPaginatorName = Literal["describe_s3_access_point_attachments"]
DescribeSnapmirrorPoliciesPaginatorName = Literal["describe_snapmirror_policies"]
DescribeSnapmirrorRelationshipsPaginatorName = Literal["describe_snapmirror_relationships"]
DescribeSnapshotPoliciesPaginatorName = Literal["describe_snapshot_policies"]
DescribeSnapshotsPaginatorName = Literal["describe_snapshots"]
DescribeStorageVirtualMachinePeersPaginatorName = Literal["describe_storage_virtual_machine_peers"]
DescribeStorageVirtualMachinesPaginatorName = Literal["describe_storage_virtual_machines"]
DescribeVolumesPaginatorName = Literal["describe_volumes"]
DiskIopsConfigurationModeType = Literal["AUTOMATIC", "USER_PROVISIONED"]
DriveCacheTypeType = Literal["NONE", "READ"]
EventTypeType = Literal["CHANGED", "DELETED", "NEW"]
FileCacheLifecycleType = Literal["AVAILABLE", "CREATING", "DELETING", "FAILED", "UPDATING"]
FileCacheLustreDeploymentTypeType = Literal["CACHE_1"]
FileCacheTypeType = Literal["LUSTRE"]
FileSystemLifecycleType = Literal[
    "AVAILABLE",
    "CREATING",
    "DELETING",
    "FAILED",
    "MISCONFIGURED",
    "MISCONFIGURED_UNAVAILABLE",
    "UPDATING",
]
FileSystemMaintenanceOperationType = Literal["BACKING_UP", "PATCHING"]
FileSystemTypeType = Literal["LUSTRE", "ONTAP", "OPENZFS", "WINDOWS"]
FilterNameType = Literal[
    "backup-type",
    "data-repository-type",
    "file-cache-id",
    "file-cache-type",
    "file-system-id",
    "file-system-type",
    "volume-id",
]
FlexCacheEndpointTypeType = Literal["CACHE", "NONE", "ORIGIN"]
InputOntapVolumeTypeType = Literal["DP", "RW"]
ListTagsForResourcePaginatorName = Literal["list_tags_for_resource"]
LustreAccessAuditLogLevelType = Literal["DISABLED", "ERROR_ONLY", "WARN_ERROR", "WARN_ONLY"]
LustreDeploymentTypeType = Literal["PERSISTENT_1", "PERSISTENT_2", "SCRATCH_1", "SCRATCH_2"]
LustreReadCacheSizingModeType = Literal[
    "NO_CACHE", "PROPORTIONAL_TO_THROUGHPUT_CAPACITY", "USER_PROVISIONED"
]
MetadataConfigurationModeType = Literal["AUTOMATIC", "USER_PROVISIONED"]
NetworkTypeType = Literal["DUAL", "IPV4"]
NfsVersionType = Literal["NFS3"]
OntapDeploymentTypeType = Literal[
    "MULTI_AZ_1", "MULTI_AZ_2", "MULTI_AZ_3", "SINGLE_AZ_1", "SINGLE_AZ_2", "SINGLE_AZ_3"
]
OntapFileSystemUserTypeType = Literal["UNIX", "WINDOWS"]
OntapVolumeTypeType = Literal["DP", "LS", "RW"]
OpenZFSCopyStrategyType = Literal["CLONE", "FULL_COPY", "INCREMENTAL_COPY"]
OpenZFSDataCompressionTypeType = Literal["LZ4", "NONE", "ZSTD"]
OpenZFSDeploymentTypeType = Literal[
    "MULTI_AZ_1", "SINGLE_AZ_1", "SINGLE_AZ_2", "SINGLE_AZ_HA_1", "SINGLE_AZ_HA_2"
]
OpenZFSFileSystemUserTypeType = Literal["POSIX"]
OpenZFSQuotaTypeType = Literal["GROUP", "USER"]
OpenZFSReadCacheSizingModeType = Literal[
    "NO_CACHE", "PROPORTIONAL_TO_THROUGHPUT_CAPACITY", "USER_PROVISIONED"
]
PrivilegedDeleteType = Literal["DISABLED", "ENABLED", "PERMANENTLY_DISABLED"]
ReportFormatType = Literal["REPORT_CSV_20191124"]
ReportScopeType = Literal["FAILED_FILES_ONLY"]
ResourceTypeType = Literal["FILE_SYSTEM", "VOLUME"]
RestoreOpenZFSVolumeOptionType = Literal["DELETE_CLONED_VOLUMES", "DELETE_INTERMEDIATE_SNAPSHOTS"]
RetentionPeriodTypeType = Literal[
    "DAYS", "HOURS", "INFINITE", "MINUTES", "MONTHS", "SECONDS", "UNSPECIFIED", "YEARS"
]
S3AccessPointAttachmentLifecycleType = Literal[
    "AVAILABLE", "CREATING", "DELETING", "FAILED", "MISCONFIGURED", "UPDATING"
]
S3AccessPointAttachmentTypeType = Literal["ONTAP", "OPENZFS"]
S3AccessPointAttachmentsFilterNameType = Literal["file-system-id", "type", "volume-id"]
SecurityStyleType = Literal["MIXED", "NTFS", "UNIX"]
SnaplockTypeType = Literal["COMPLIANCE", "ENTERPRISE"]
SnapmirrorPolicyFilterNameType = Literal["file-system-id", "storage-virtual-machine-id"]
SnapmirrorPolicyLifecycleType = Literal["CREATED", "CREATING", "DELETING", "FAILED"]
SnapmirrorPolicyScopeType = Literal["FILESYSTEM", "SVM"]
SnapmirrorPolicySnapshotCopyModeType = Literal[
    "COPY_ALL_SOURCE_SNAPSHOTS", "COPY_LATEST_SOURCE_SNAPSHOT", "NO_CREATE_SNAPSHOT_ON_SOURCE"
]
SnapmirrorRelationshipFilterNameType = Literal["destination-volume-id", "file-system-id"]
SnapmirrorRelationshipLifecycleType = Literal["CREATED", "CREATING", "DELETING", "FAILED"]
SnapmirrorRelationshipStateType = Literal[
    "BROKEN_OFF", "PAUSED", "SNAPMIRRORED", "TRANSFERRING", "UNINITIALIZED"
]
SnapshotFilterNameType = Literal["file-system-id", "volume-id"]
SnapshotLifecycleType = Literal["AVAILABLE", "CREATING", "DELETING", "FAILED", "PENDING"]
SnapshotPolicyFilterNameType = Literal["file-system-id", "storage-virtual-machine-id"]
SnapshotPolicyLifecycleType = Literal["CREATED", "CREATING", "DELETING", "FAILED"]
SnapshotPolicyRetentionPeriodTypeType = Literal[
    "DAYS", "HOURS", "INFINITE", "MINUTES", "MONTHS", "SECONDS", "YEARS"
]
SnapshotPolicyScopeType = Literal["FILESYSTEM", "SVM"]
SnapshotTypeType = Literal["ONTAP", "OPENZFS"]
StatusType = Literal[
    "CANCELLED",
    "COMPLETED",
    "FAILED",
    "IN_PROGRESS",
    "OPTIMIZING",
    "PAUSED",
    "PENDING",
    "UPDATED_OPTIMIZING",
]
StorageTypeType = Literal["HDD", "INTELLIGENT_TIERING", "SSD"]
StorageVirtualMachineFilterNameType = Literal["file-system-id"]
StorageVirtualMachineLifecycleType = Literal[
    "CREATED", "CREATING", "DELETING", "FAILED", "MISCONFIGURED", "PENDING"
]
StorageVirtualMachinePeerApplicationType = Literal[
    "FILE_COPY", "FLEXCACHE", "LUN_COPY", "SNAPMIRROR"
]
StorageVirtualMachinePeerFilterNameType = Literal["file-system-id", "storage-virtual-machine-id"]
StorageVirtualMachinePeerLifecycleType = Literal["CREATED", "CREATING", "DELETING", "FAILED"]
StorageVirtualMachinePeerStateType = Literal[
    "INITIALIZING", "INITIATED", "PEERED", "PENDING", "REJECTED", "SUSPENDED"
]
StorageVirtualMachinePeerUpdateStateType = Literal["PEERED", "REJECTED", "SUSPENDED"]
StorageVirtualMachineRootVolumeSecurityStyleType = Literal["MIXED", "NTFS", "UNIX"]
StorageVirtualMachineSubtypeType = Literal[
    "DEFAULT", "DP_DESTINATION", "SYNC_DESTINATION", "SYNC_SOURCE"
]
TieringPolicyNameType = Literal["ALL", "AUTO", "NONE", "SNAPSHOT_ONLY"]
UnitType = Literal["DAYS"]
UpdatableSnapmirrorRelationshipStateType = Literal["BROKEN_OFF", "PAUSED", "SNAPMIRRORED"]
UpdateOpenZFSVolumeOptionType = Literal[
    "DELETE_CLONED_VOLUMES", "DELETE_INTERMEDIATE_DATA", "DELETE_INTERMEDIATE_SNAPSHOTS"
]
VolumeFilterNameType = Literal["file-system-id", "storage-virtual-machine-id"]
VolumeLifecycleType = Literal[
    "AVAILABLE", "CREATED", "CREATING", "DELETING", "FAILED", "MISCONFIGURED", "PENDING"
]
VolumeStyleType = Literal["FLEXGROUP", "FLEXVOL"]
VolumeTypeType = Literal["ONTAP", "OPENZFS"]
WindowsAccessAuditLogLevelType = Literal[
    "DISABLED", "FAILURE_ONLY", "SUCCESS_AND_FAILURE", "SUCCESS_ONLY"
]
WindowsDeploymentTypeType = Literal["MULTI_AZ_1", "SINGLE_AZ_1", "SINGLE_AZ_2"]
FSxServiceName = Literal["fsx"]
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
    "describe_backups",
    "describe_cluster_peers",
    "describe_file_systems",
    "describe_s3_access_point_attachments",
    "describe_snapmirror_policies",
    "describe_snapmirror_relationships",
    "describe_snapshot_policies",
    "describe_snapshots",
    "describe_storage_virtual_machine_peers",
    "describe_storage_virtual_machines",
    "describe_volumes",
    "list_tags_for_resource",
]
RegionName = Literal[
    "af-south-1",
    "ap-east-1",
    "ap-east-2",
    "ap-northeast-1",
    "ap-northeast-2",
    "ap-northeast-3",
    "ap-south-1",
    "ap-south-2",
    "ap-southeast-1",
    "ap-southeast-2",
    "ap-southeast-3",
    "ap-southeast-4",
    "ap-southeast-5",
    "ap-southeast-6",
    "ap-southeast-7",
    "ca-central-1",
    "ca-west-1",
    "eu-central-1",
    "eu-central-2",
    "eu-north-1",
    "eu-south-1",
    "eu-south-2",
    "eu-west-1",
    "eu-west-2",
    "eu-west-3",
    "il-central-1",
    "me-central-1",
    "me-south-1",
    "mx-central-1",
    "sa-east-1",
    "us-east-1",
    "us-east-2",
    "us-west-1",
    "us-west-2",
]
