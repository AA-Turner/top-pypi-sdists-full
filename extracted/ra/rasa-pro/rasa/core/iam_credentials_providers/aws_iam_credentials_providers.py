"""AWS IAM credential providers. TODO: remove this re-export in Rasa 4.0."""

from rasa.shared.infrastructure.iam.aws_iam_credentials_providers import (
    AWSElasticacheRedisIAMCredentialsProvider,
    AWSMSKafkaIAMCredentialsProvider,
    AWSRDSIAMCredentialsProvider,
    MSKAuthTokenProvider,
    create_aws_iam_credentials_provider,
    is_iam_enabled,
)

__all__ = [
    "AWSRDSIAMCredentialsProvider",
    "AWSElasticacheRedisIAMCredentialsProvider",
    "AWSMSKafkaIAMCredentialsProvider",
    "MSKAuthTokenProvider",
    "create_aws_iam_credentials_provider",
    "is_iam_enabled",
]
