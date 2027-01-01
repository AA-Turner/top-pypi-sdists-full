"""IAM credentials protocol. TODO: remove this re-export in Rasa 4.0."""

from rasa.shared.infrastructure.iam.credentials_provider_protocol import (
    IAMCredentialsProvider,
    IAMCredentialsProviderInput,
    IAMCredentialsProviderType,
    SupportedServiceType,
    TemporaryCredentials,
    create_iam_credentials_provider,
)

__all__ = [
    "IAMCredentialsProvider",
    "IAMCredentialsProviderInput",
    "IAMCredentialsProviderType",
    "SupportedServiceType",
    "TemporaryCredentials",
    "create_iam_credentials_provider",
]
