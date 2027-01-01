import json
import pathlib
from collections.abc import Mapping
from importlib.metadata import version

from segmentstream_connections import (
    ApiKeyConnection,
    BigQueryConnection,
    ClientCredentialsConnection,
    EvaluationConnection,
    OAuth2Connection,
    TelegramBotConnection,
    WhatsAppLinkedDeviceConnection,
)
from segmentstream_connections._loader import ConnectionDeclaration, load_connections
from segmentstream_connections._managed import _PersonalTelegramBotConnection
from segmentstream_connections._mcp import mcp_manifest
from segmentstream_connections._verification import verification_manifest


def connections_manifest(connections: tuple[ConnectionDeclaration, ...]) -> Mapping[str, object]:
    # Shared bots keep their API-key declaration and BotFather setup. Personal bot tokens
    # use the same per-user grant and operation checks as other owned connections.
    declarations = (
        _PersonalTelegramBotConnection(key=item.key, name=item.name, read_only=item.read_only)
        if isinstance(item, TelegramBotConnection) and item.owner == "user"
        else item
        for item in connections
    )
    return {
        "schemaVersion": 31
        if any(getattr(item, "include_billing", False) for item in connections)
        else 30
        if any(
            getattr(item, "billing_only", False) or getattr(item, "mcp_tools", None)
            for item in connections
        )
        else 29
        if any(getattr(item, "repository", None) for item in connections)
        else 28
        if any(isinstance(item, WhatsAppLinkedDeviceConnection) for item in connections)
        else 27,
        "sdkVersion": version("segmentstream-connections"),
        "connectionsFile": "connections.py",
        "connections": [
            {
                "type": connection.type,
                "key": connection.key,
                "name": connection.name,
                "provider": connection.provider,
                **({"readOnly": True} if connection.read_only else {}),
                "authorizationUrl": connection.authorization_url,
                "tokenUrl": connection.token_url,
                "clientIdSecret": connection.client_id.model_dump(mode="json", exclude_none=True),
                "clientSecretSecret": connection.client_secret.model_dump(
                    mode="json", exclude_none=True
                ),
                "scopes": list(connection.scopes),
                **(
                    {"scopeSeparator": connection.scope_separator}
                    if connection.scope_separator != " "
                    else {}
                ),
                **(
                    {"resourceAuthorizationScheme": connection.resource_authorization_scheme}
                    if connection.resource_authorization_scheme != "Bearer"
                    else {}
                ),
                **(
                    {"accessTokenType": connection.access_token_type}
                    if connection.access_token_type.lower() != "bearer"
                    else {}
                ),
                "authorizationParameters": {
                    parameter.name: parameter.value
                    for parameter in connection.authorization_parameters
                },
                "tokenParameters": {
                    parameter.name: parameter.value for parameter in connection.token_parameters
                },
                "clientAuthentication": connection.client_authentication,
                "pkce": connection.pkce,
                "requireRefreshToken": connection.require_refresh_token,
                # Schema 26; each only when declared, so other declarations are unchanged.
                **({"tokenAuthorization": True} if connection.token_authorization else {}),
                **({"clientCredentials": True} if connection.client_credentials else {}),
                **({"tokenHeader": connection.token_header} if connection.token_header else {}),
                # Schema 27; only when declared, so other declarations are unchanged.
                **({"owner": connection.owner} if connection.owner else {}),
                "apis": connection.apis,
                "defaultApi": connection.default_api,
                # Schema 25: values for checking what the provider sends, only when declared.
                **(
                    {"verification": verification_manifest(connection.key, connection.verification)}
                    if connection.verification
                    else {}
                ),
                **({"mcp": mcp_manifest(connection.mcp)} if connection.mcp else {}),
            }
            if isinstance(connection, OAuth2Connection)
            else {
                "type": "api_key",
                **({"public": True} if connection.public else {}),
                **({"readOnly": True} if connection.read_only else {}),
                "key": connection.key,
                "name": connection.name,
                "provider": connection.provider,
                "credentials": [
                    {
                        "field": credential.field,
                        "location": credential.location,
                        "name": credential.name,
                        **({"scheme": credential.scheme} if credential.scheme else {}),
                        **({} if credential.sensitive else {"sensitive": False}),
                        "secret": credential.secret.model_dump(mode="json", exclude_none=True),
                    }
                    for credential in connection.credentials
                ],
                "apis": connection.apis,
                "defaultApi": connection.default_api,
                # Schema 25: values for checking what the provider sends, only when declared.
                **(
                    {"verification": verification_manifest(connection.key, connection.verification)}
                    if connection.verification
                    else {}
                ),
                **({"signing": connection.signing.manifest()} if connection.signing else {}),
                **({"mcp": mcp_manifest(connection.mcp)} if connection.mcp else {}),
            }
            if isinstance(connection, ApiKeyConnection)
            else {
                "type": "client_credentials",
                **({"readOnly": True} if connection.read_only else {}),
                "key": connection.key,
                "name": connection.name,
                "provider": connection.provider,
                "tokenUrl": connection.token_url,
                "clientIdSecret": connection.client_id.model_dump(mode="json", exclude_none=True),
                "clientSecretSecret": connection.client_secret.model_dump(
                    mode="json", exclude_none=True
                ),
                "scopes": list(connection.scopes),
                "clientAuthentication": connection.client_authentication,
                # Schema 22; only the header style names them, so other declarations are unchanged.
                **(
                    {
                        "clientIdHeader": connection.client_id_header,
                        "clientSecretHeader": connection.client_secret_header,
                    }
                    if connection.client_authentication == "client_secret_headers"
                    else {}
                ),
                # Schema 26; only when declared, so other declarations are unchanged.
                **({"tokenHeader": connection.token_header} if connection.token_header else {}),
                "apis": connection.apis,
                "defaultApi": connection.default_api,
                # Schema 25: values for checking what the provider sends, only when declared.
                **(
                    {"verification": verification_manifest(connection.key, connection.verification)}
                    if connection.verification
                    else {}
                ),
                **({"mcp": mcp_manifest(connection.mcp)} if connection.mcp else {}),
            }
            if isinstance(connection, ClientCredentialsConnection)
            else {
                "type": "bigquery",
                "key": connection.key,
                "name": connection.name,
                "provider": connection.provider,
                "authentication": connection.authentication,
            }
            if isinstance(connection, BigQueryConnection)
            else {
                "type": connection.type,
                "key": connection.key,
                "name": connection.name,
                "provider": connection.provider,
            }
            if isinstance(connection, WhatsAppLinkedDeviceConnection)
            else {"type": "evaluation", "key": connection.key, "name": connection.name}
            if isinstance(connection, EvaluationConnection)
            else {
                "type": "managed",
                **({"readOnly": True} if connection.read_only else {}),
                "key": connection.key,
                "name": connection.name,
                "provider": connection.provider,
                "application": connection.application,
                "scopes": list(connection.requested_scopes()),
                **(
                    {"repository": repo}
                    if (repo := getattr(connection, "repository", None))
                    else {}
                ),
                **(
                    {"includeBilling": True}
                    if getattr(connection, "include_billing", False)
                    else {}
                ),
                **({"billingOnly": True} if getattr(connection, "billing_only", False) else {}),
                **(
                    {
                        "mcp": {
                            "mcp": {
                                "tools": {
                                    name: {"access": tool.access, "fixed": dict(tool.fixed)}
                                    for name, tool in tools.items()
                                }
                            }
                        }
                    }
                    if (tools := getattr(connection, "mcp_tools", None))
                    else {}
                ),
                **({"history": True} if getattr(connection, "history", False) else {}),
                **({"coexistence": False} if not getattr(connection, "coexistence", True) else {}),
                # Schema 27; only when declared, so other declarations are unchanged.
                **({"owner": connection.owner} if connection.owner else {}),
                # Schema 25: values for checking what the provider sends, only when declared.
                **(
                    {"verification": verification_manifest(connection.key, verification)}
                    if (verification := getattr(connection, "verification", None))
                    else {}
                ),
            }
            for connection in declarations
        ],
    }


def inspect_connections(output_path: pathlib.Path) -> None:
    output_path.write_text(
        json.dumps(connections_manifest(load_connections()), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
