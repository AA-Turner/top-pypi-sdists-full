"""
Type annotations for mediaconnect service literal definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_mediaconnect/literals/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_mediaconnect.literals import AlgorithmType

    data: AlgorithmType = "aes128"
    ```
"""

import sys

if sys.version_info >= (3, 12):
    from typing import Literal
else:
    from typing_extensions import Literal


__all__ = (
    "AlgorithmType",
    "BridgePlacementType",
    "BridgeStateType",
    "ColorimetryType",
    "ConnectionStatusType",
    "ContentQualityAnalysisStateType",
    "DayType",
    "DesiredStateType",
    "DestinationEndpointConnectedWaiterName",
    "DestinationEndpointConnectionStateType",
    "DestinationEndpointDeregisteredWaiterName",
    "DestinationEndpointDisconnectedWaiterName",
    "DestinationEndpointNetworkingTypeType",
    "DestinationEndpointProtocolType",
    "DestinationEndpointRegisteredWaiterName",
    "DestinationEndpointRegistrationStateType",
    "DestinationEndpointTypeType",
    "DurationUnitsType",
    "EncoderProfileType",
    "EncodingNameType",
    "EncodingProfileType",
    "EndpointEncryptionSecretTypeType",
    "EndpointEncryptionTypeType",
    "EndpointLifecycleType",
    "EntitlementStatusType",
    "FabricLatencyModeType",
    "FabricSwitchingModeType",
    "FailoverInputSourcePriorityModeType",
    "FailoverModeType",
    "FlowActiveWaiterName",
    "FlowDeletedWaiterName",
    "FlowSizeType",
    "FlowStandbyWaiterName",
    "FlowTransitEncryptionKeyTypeType",
    "ForwardErrorCorrectionStateType",
    "GatewayStateType",
    "InputActiveWaiterName",
    "InputDeletedWaiterName",
    "InputStandbyWaiterName",
    "InstanceStateType",
    "KeyTypeType",
    "ListBridgesPaginatorName",
    "ListDestinationEndpointsPaginatorName",
    "ListEntitlementsPaginatorName",
    "ListFlowsPaginatorName",
    "ListGatewayInstancesPaginatorName",
    "ListGatewaysPaginatorName",
    "ListOfferingsPaginatorName",
    "ListReservationsPaginatorName",
    "ListRouterInputsPaginatorName",
    "ListRouterNetworkInterfacesPaginatorName",
    "ListRouterOutputsPaginatorName",
    "ListSourceEndpointsPaginatorName",
    "MaintenanceDayType",
    "MaintenanceScheduleTypeType",
    "MaintenanceTypeType",
    "MediaConnectServiceName",
    "MediaLiveChannelPipelineIdType",
    "MediaLiveInputPipelineIdType",
    "MediaLiveTransitEncryptionKeyTypeType",
    "MediaStreamTypeType",
    "NdiOutputTimecodeSourceType",
    "NdiStateType",
    "NetworkInterfaceTypeType",
    "OutputActiveWaiterName",
    "OutputDeletedWaiterName",
    "OutputRoutedWaiterName",
    "OutputStandbyWaiterName",
    "OutputStatusType",
    "OutputUnroutedWaiterName",
    "PaginatorName",
    "PriceUnitsType",
    "ProtocolType",
    "RangeType",
    "RegionName",
    "ReservationStateType",
    "ResourceServiceName",
    "ResourceShareOwnershipType",
    "ResourceShareStateType",
    "ResourceTypeType",
    "RouterContentQualityAnalysisTypeType",
    "RouterInputProtocolType",
    "RouterInputStateType",
    "RouterInputTierType",
    "RouterInputTransitEncryptionKeyTypeType",
    "RouterInputTypeType",
    "RouterNetworkInterfaceStateType",
    "RouterNetworkInterfaceTypeType",
    "RouterOutputProtocolType",
    "RouterOutputRoutedStateType",
    "RouterOutputStateType",
    "RouterOutputTierType",
    "RouterOutputTypeType",
    "RoutingScopeType",
    "RtmpPushNamingTypeType",
    "ScanModeType",
    "ServiceName",
    "SourceEndpointConnectedWaiterName",
    "SourceEndpointConnectingWaiterName",
    "SourceEndpointConnectionStateType",
    "SourceEndpointDeregisteredWaiterName",
    "SourceEndpointDisconnectedWaiterName",
    "SourceEndpointDisconnectingWaiterName",
    "SourceEndpointNetworkingTypeType",
    "SourceEndpointProtocolType",
    "SourceEndpointRegisteredWaiterName",
    "SourceEndpointRegistrationStateType",
    "SourceEndpointTypeType",
    "SourceMediaStreamTypeType",
    "SourceTypeType",
    "StateType",
    "StatusType",
    "TcsType",
    "ThumbnailStateType",
    "TlsEncryptionTypeType",
    "VideoColorimetryType",
    "VideoMatrixCoefficientsType",
    "VideoTransferCharacteristicsType",
    "WaiterName",
)


AlgorithmType = Literal["aes128", "aes192", "aes256"]
BridgePlacementType = Literal["AVAILABLE", "LOCKED"]
BridgeStateType = Literal[
    "ACTIVE",
    "CREATING",
    "DELETED",
    "DELETING",
    "DEPLOYING",
    "STANDBY",
    "STARTING",
    "START_FAILED",
    "START_PENDING",
    "STOPPING",
    "STOP_FAILED",
    "UPDATING",
]
ColorimetryType = Literal["BT2020", "BT2100", "BT601", "BT709", "ST2065-1", "ST2065-3", "XYZ"]
ConnectionStatusType = Literal["CONNECTED", "DISCONNECTED"]
ContentQualityAnalysisStateType = Literal["DISABLED", "ENABLED"]
DayType = Literal["FRIDAY", "MONDAY", "SATURDAY", "SUNDAY", "THURSDAY", "TUESDAY", "WEDNESDAY"]
DesiredStateType = Literal["ACTIVE", "DELETED", "STANDBY"]
DestinationEndpointConnectedWaiterName = Literal["destination_endpoint_connected"]
DestinationEndpointConnectionStateType = Literal[
    "CONNECTED", "CONNECTING", "DISCONNECTED", "DISCONNECTING"
]
DestinationEndpointDeregisteredWaiterName = Literal["destination_endpoint_deregistered"]
DestinationEndpointDisconnectedWaiterName = Literal["destination_endpoint_disconnected"]
DestinationEndpointNetworkingTypeType = Literal["PUBLIC", "VPC"]
DestinationEndpointProtocolType = Literal["RIST", "RTP", "SRT_CALLER", "SRT_LISTENER"]
DestinationEndpointRegisteredWaiterName = Literal["destination_endpoint_registered"]
DestinationEndpointRegistrationStateType = Literal[
    "DEREGISTERING", "REGISTERED", "REGISTERING", "REGISTRATION_FAILED"
]
DestinationEndpointTypeType = Literal["ROUTER_INPUT", "STANDARD"]
DurationUnitsType = Literal["MONTHS"]
EncoderProfileType = Literal["high", "main"]
EncodingNameType = Literal["jxsv", "pcm", "raw", "smpte291"]
EncodingProfileType = Literal["CONTRIBUTION_H264_DEFAULT", "DISTRIBUTION_H264_DEFAULT"]
EndpointEncryptionSecretTypeType = Literal[
    "AES_128_KEY", "AES_192_KEY", "AES_256_KEY", "SRT_PASSPHRASE"
]
EndpointEncryptionTypeType = Literal["AUTOMATIC", "SECRETS_MANAGER"]
EndpointLifecycleType = Literal["MANAGED", "UNMANAGED"]
EntitlementStatusType = Literal["DISABLED", "ENABLED"]
FabricLatencyModeType = Literal["BALANCED", "LOW_LATENCY"]
FabricSwitchingModeType = Literal["IMMEDIATE", "KEY_FRAME"]
FailoverInputSourcePriorityModeType = Literal["NO_PRIORITY", "PRIMARY_SECONDARY"]
FailoverModeType = Literal["FAILOVER", "MERGE"]
FlowActiveWaiterName = Literal["flow_active"]
FlowDeletedWaiterName = Literal["flow_deleted"]
FlowSizeType = Literal["LARGE", "LARGE_4X", "MEDIUM"]
FlowStandbyWaiterName = Literal["flow_standby"]
FlowTransitEncryptionKeyTypeType = Literal["AUTOMATIC", "SECRETS_MANAGER"]
ForwardErrorCorrectionStateType = Literal["DISABLED", "ENABLED"]
GatewayStateType = Literal["ACTIVE", "CREATING", "DELETED", "DELETING", "ERROR", "UPDATING"]
InputActiveWaiterName = Literal["input_active"]
InputDeletedWaiterName = Literal["input_deleted"]
InputStandbyWaiterName = Literal["input_standby"]
InstanceStateType = Literal[
    "ACTIVE",
    "DEREGISTERED",
    "DEREGISTERING",
    "DEREGISTRATION_ERROR",
    "REGISTERING",
    "REGISTRATION_ERROR",
]
KeyTypeType = Literal["speke", "srt-password", "static-key"]
ListBridgesPaginatorName = Literal["list_bridges"]
ListDestinationEndpointsPaginatorName = Literal["list_destination_endpoints"]
ListEntitlementsPaginatorName = Literal["list_entitlements"]
ListFlowsPaginatorName = Literal["list_flows"]
ListGatewayInstancesPaginatorName = Literal["list_gateway_instances"]
ListGatewaysPaginatorName = Literal["list_gateways"]
ListOfferingsPaginatorName = Literal["list_offerings"]
ListReservationsPaginatorName = Literal["list_reservations"]
ListRouterInputsPaginatorName = Literal["list_router_inputs"]
ListRouterNetworkInterfacesPaginatorName = Literal["list_router_network_interfaces"]
ListRouterOutputsPaginatorName = Literal["list_router_outputs"]
ListSourceEndpointsPaginatorName = Literal["list_source_endpoints"]
MaintenanceDayType = Literal[
    "Friday", "Monday", "Saturday", "Sunday", "Thursday", "Tuesday", "Wednesday"
]
MaintenanceScheduleTypeType = Literal["WINDOW"]
MaintenanceTypeType = Literal["DEFAULT", "PREFERRED_DAY_TIME"]
MediaLiveChannelPipelineIdType = Literal["PIPELINE_0", "PIPELINE_1"]
MediaLiveInputPipelineIdType = Literal["PIPELINE_0", "PIPELINE_1"]
MediaLiveTransitEncryptionKeyTypeType = Literal["AUTOMATIC", "SECRETS_MANAGER"]
MediaStreamTypeType = Literal["ancillary-data", "audio", "video"]
NdiOutputTimecodeSourceType = Literal["EMBEDDED_TIMECODE", "UTC_SYSTEM_TIME"]
NdiStateType = Literal["DISABLED", "ENABLED"]
NetworkInterfaceTypeType = Literal["efa", "ena"]
OutputActiveWaiterName = Literal["output_active"]
OutputDeletedWaiterName = Literal["output_deleted"]
OutputRoutedWaiterName = Literal["output_routed"]
OutputStandbyWaiterName = Literal["output_standby"]
OutputStatusType = Literal["DISABLED", "ENABLED"]
OutputUnroutedWaiterName = Literal["output_unrouted"]
PriceUnitsType = Literal["HOURLY"]
ProtocolType = Literal[
    "cdi",
    "fujitsu-qos",
    "ndi-speed-hq",
    "rist",
    "rtmp-push",
    "rtp",
    "rtp-fec",
    "srt-caller",
    "srt-listener",
    "st2110-jpegxs",
    "udp",
    "zixi-pull",
    "zixi-push",
]
RangeType = Literal["FULL", "FULLPROTECT", "NARROW"]
ReservationStateType = Literal["ACTIVE", "CANCELED", "EXPIRED", "PROCESSING"]
ResourceShareOwnershipType = Literal["CONSUMED", "OWNED"]
ResourceShareStateType = Literal["SHARED", "UNSHARED"]
ResourceTypeType = Literal["Mbps_Outbound_Bandwidth"]
RouterContentQualityAnalysisTypeType = Literal["CONTENT_LEVEL"]
RouterInputProtocolType = Literal["RIST", "RTMP_PUSH", "RTP", "SRT_CALLER", "SRT_LISTENER"]
RouterInputStateType = Literal[
    "ACTIVE",
    "CREATING",
    "DELETING",
    "ERROR",
    "MIGRATING",
    "RECOVERING",
    "STANDBY",
    "STARTING",
    "STOPPING",
    "UPDATING",
]
RouterInputTierType = Literal["INPUT_100", "INPUT_20", "INPUT_250", "INPUT_50", "INPUT_500"]
RouterInputTransitEncryptionKeyTypeType = Literal["AUTOMATIC", "SECRETS_MANAGER"]
RouterInputTypeType = Literal[
    "DESTINATION_ENDPOINT",
    "FAILOVER",
    "MEDIACONNECT_FLOW",
    "MEDIALIVE_CHANNEL",
    "MERGE",
    "STANDARD",
]
RouterNetworkInterfaceStateType = Literal[
    "ACTIVE", "CREATING", "DELETING", "ERROR", "RECOVERING", "UPDATING"
]
RouterNetworkInterfaceTypeType = Literal["PUBLIC", "VPC"]
RouterOutputProtocolType = Literal["RIST", "RTMP_PUSH", "RTP", "SRT_CALLER", "SRT_LISTENER"]
RouterOutputRoutedStateType = Literal["ROUTED", "ROUTING", "UNROUTED"]
RouterOutputStateType = Literal[
    "ACTIVE",
    "CREATING",
    "DELETING",
    "ERROR",
    "MIGRATING",
    "RECOVERING",
    "STANDBY",
    "STARTING",
    "STOPPING",
    "UPDATING",
]
RouterOutputTierType = Literal["OUTPUT_100", "OUTPUT_20", "OUTPUT_250", "OUTPUT_50", "OUTPUT_500"]
RouterOutputTypeType = Literal[
    "MEDIACONNECT_FLOW", "MEDIALIVE_INPUT", "SOURCE_ENDPOINT", "STANDARD"
]
RoutingScopeType = Literal["GLOBAL", "REGIONAL"]
RtmpPushNamingTypeType = Literal["AUTOMATIC", "MANUAL"]
ScanModeType = Literal["interlace", "progressive", "progressive-segmented-frame"]
SourceEndpointConnectedWaiterName = Literal["source_endpoint_connected"]
SourceEndpointConnectingWaiterName = Literal["source_endpoint_connecting"]
SourceEndpointConnectionStateType = Literal[
    "CONNECTED", "CONNECTING", "DISCONNECTED", "DISCONNECTING"
]
SourceEndpointDeregisteredWaiterName = Literal["source_endpoint_deregistered"]
SourceEndpointDisconnectedWaiterName = Literal["source_endpoint_disconnected"]
SourceEndpointDisconnectingWaiterName = Literal["source_endpoint_disconnecting"]
SourceEndpointNetworkingTypeType = Literal["PUBLIC", "VPC"]
SourceEndpointProtocolType = Literal["RIST", "RTP", "SRT_CALLER", "SRT_LISTENER"]
SourceEndpointRegisteredWaiterName = Literal["source_endpoint_registered"]
SourceEndpointRegistrationStateType = Literal[
    "DEREGISTERING", "REGISTERED", "REGISTERING", "REGISTRATION_FAILED"
]
SourceEndpointTypeType = Literal["ROUTER_OUTPUT", "STANDARD"]
SourceMediaStreamTypeType = Literal["AUDIO", "DATA", "UNKNOWN", "VIDEO"]
SourceTypeType = Literal["ENTITLED", "OWNED"]
StateType = Literal["DISABLED", "ENABLED"]
StatusType = Literal["ACTIVE", "DELETING", "ERROR", "STANDBY", "STARTING", "STOPPING", "UPDATING"]
TcsType = Literal[
    "BT2100LINHLG", "BT2100LINPQ", "DENSITY", "HLG", "LINEAR", "PQ", "SDR", "ST2065-1", "ST428-1"
]
ThumbnailStateType = Literal["DISABLED", "ENABLED"]
TlsEncryptionTypeType = Literal["PUBLIC"]
VideoColorimetryType = Literal[
    "BT2020",
    "BT470BG",
    "BT470M",
    "BT601",
    "BT709",
    "GENERIC_FILM",
    "SMPTE240M",
    "SMPTE428",
    "SMPTE431",
    "SMPTE432",
]
VideoMatrixCoefficientsType = Literal[
    "BT2020_CL",
    "BT2020_NCL",
    "BT2100_ICTCP",
    "BT470BG",
    "BT601",
    "BT709",
    "CHROMATICITY_DERIVED_CL",
    "CHROMATICITY_DERIVED_NCL",
    "FCC",
    "IDENTITY",
    "IPT_C2",
    "SMPTE2085",
    "SMPTE240M",
    "YCGCO",
]
VideoTransferCharacteristicsType = Literal[
    "BT1361_ECG",
    "BT2020_10",
    "BT2020_12",
    "BT2100_HLG",
    "BT2100_PQ",
    "BT470BG",
    "BT470M",
    "BT601",
    "BT709",
    "IEC61966_2_1",
    "IEC61966_2_4",
    "LINEAR",
    "LOG100",
    "LOG316",
    "SMPTE240M",
    "SMPTE428",
]
MediaConnectServiceName = Literal["mediaconnect"]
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
    "list_bridges",
    "list_destination_endpoints",
    "list_entitlements",
    "list_flows",
    "list_gateway_instances",
    "list_gateways",
    "list_offerings",
    "list_reservations",
    "list_router_inputs",
    "list_router_network_interfaces",
    "list_router_outputs",
    "list_source_endpoints",
]
WaiterName = Literal[
    "destination_endpoint_connected",
    "destination_endpoint_deregistered",
    "destination_endpoint_disconnected",
    "destination_endpoint_registered",
    "flow_active",
    "flow_deleted",
    "flow_standby",
    "input_active",
    "input_deleted",
    "input_standby",
    "output_active",
    "output_deleted",
    "output_routed",
    "output_standby",
    "output_unrouted",
    "source_endpoint_connected",
    "source_endpoint_connecting",
    "source_endpoint_deregistered",
    "source_endpoint_disconnected",
    "source_endpoint_disconnecting",
    "source_endpoint_registered",
]
RegionName = Literal[
    "af-south-1",
    "ap-east-1",
    "ap-northeast-1",
    "ap-northeast-2",
    "ap-northeast-3",
    "ap-south-1",
    "ap-south-2",
    "ap-southeast-1",
    "ap-southeast-2",
    "ap-southeast-4",
    "ap-southeast-5",
    "ca-central-1",
    "eu-central-1",
    "eu-north-1",
    "eu-west-1",
    "eu-west-2",
    "eu-west-3",
    "me-central-1",
    "sa-east-1",
    "us-east-1",
    "us-east-2",
    "us-west-1",
    "us-west-2",
]
