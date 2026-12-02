"""Sign in with ChatGPT for an AgntSpace-owned Codex connection.

OAuth secrets and authorization URLs containing an ID-token hint never cross
the API boundary into browser JavaScript.  Login establishes identity and the
permission grant only; a completed inference turn is still required before the
runtime account can become READY.
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.padding import PKCS1v15
from cryptography.hazmat.primitives.hashes import SHA256

from agntspace.agent_execution.accounts import (
    AccountObservation,
    RuntimeAccount,
    RuntimeAccountService,
)
from agntspace.agent_execution.models import BillingKind

AUTHORIZE_ENDPOINT = "https://auth.openai.com/api/accounts/authorize"
TOKEN_ENDPOINT = "https://auth.openai.com/api/accounts/oauth/token"
JWKS_ENDPOINT = "https://auth.openai.com/.well-known/jwks.json"
OIDC_CONFIGURATION = "https://auth.openai.com/.well-known/openid-configuration"
RESOURCE = "https://api.openai.com/v1"
SCOPES = (
    "openid",
    "profile",
    "email",
    "offline_access",
    "resource.invoke",
    "chatgpt.tokens.use.direct",
)
HOST_SERVICE = "agent-runtime:codex:host"
TOKEN_SERVICE = "agent-runtime:codex"
REGISTRATION_SERVICE = "agent-runtime:codex:registration"


class SiwcError(RuntimeError):
    """Bounded SIWC error whose message is safe as a UI reason code."""


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _decode_segment(value: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (ValueError, TypeError) as exc:
        raise SiwcError("id_token_malformed") from exc


@dataclass(frozen=True)
class PendingAuthorization:
    state: str
    nonce: str
    verifier: str
    redirect_uri: str
    client_id: str
    returning: bool
    expires_at: float


class CodexSiwcService:
    def __init__(
        self,
        accounts: RuntimeAccountService,
        credential_store,  # noqa: ANN001
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        now=time.time,
    ) -> None:
        self._accounts = accounts
        self._credentials = credential_store
        self._transport = transport
        self._now = now
        self._pending: dict[str, PendingAuthorization] = {}

    def _host_id(self) -> str:
        self._credentials.refresh_if_changed()
        record = self._credentials.get(HOST_SERVICE) or {}
        host_id = str(record.get("ext_agent_host_id") or "")
        if not host_id:
            host_id = f"urn:uuid:{uuid.uuid4()}"
            self._credentials.set(HOST_SERVICE, {"ext_agent_host_id": host_id})
        return host_id

    def begin(self, *, redirect_uri: str) -> str:
        if not redirect_uri.startswith("http://127.0.0.1:"):
            raise SiwcError("loopback_redirect_required")
        self._credentials.refresh_if_changed()
        prior = self._credentials.get(TOKEN_SERVICE) or {}
        registration = self._credentials.get(REGISTRATION_SERVICE) or {}
        prior = {**registration, **prior}
        issued_client = str(prior.get("client_id") or "")
        returning = bool(issued_client and issued_client != "dynamic_agent_client")
        client_id = issued_client if returning else "dynamic_agent_client"
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
        self._pending[state] = PendingAuthorization(
            state=state,
            nonce=nonce,
            verifier=verifier,
            redirect_uri=redirect_uri,
            client_id=client_id,
            returning=returning,
            expires_at=self._now() + 600,
        )
        params = {
            "client_id": client_id,
            "ext_agent_host_id": self._host_id(),
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "scope": " ".join(SCOPES),
            "resource": RESOURCE,
            "state": state,
            "nonce": nonce,
            "code_challenge_method": "S256",
            "code_challenge": challenge,
        }
        if returning:
            if prior.get("id_token"):
                params["id_token_hint"] = str(prior["id_token"])
            if prior.get("email"):
                params["login_hint"] = str(prior["email"])
        else:
            params["agent_name_hint"] = "AgntSpace"
        return f"{AUTHORIZE_ENDPOINT}?{urlencode(params)}"

    def _take_pending(self, state: str) -> PendingAuthorization:
        pending = self._pending.pop(state, None)
        if pending is None:
            raise SiwcError("oauth_state_invalid")
        if pending.expires_at < self._now():
            raise SiwcError("oauth_attempt_expired")
        return pending

    async def complete(
        self,
        *,
        state: str,
        code: str,
        issued_client_id: str = "",
    ) -> RuntimeAccount:
        pending = self._take_pending(state)
        client_id = pending.client_id
        if pending.returning:
            if issued_client_id and issued_client_id != client_id:
                raise SiwcError("oauth_client_mismatch")
        else:
            if not issued_client_id or issued_client_id == "dynamic_agent_client":
                raise SiwcError("oauth_registration_incomplete")
            client_id = issued_client_id
        try:
            async with httpx.AsyncClient(timeout=30, transport=self._transport) as client:
                response = await client.post(
                    TOKEN_ENDPOINT,
                    data={
                        "grant_type": "authorization_code",
                        "client_id": client_id,
                        "code": code,
                        "code_verifier": pending.verifier,
                        "redirect_uri": pending.redirect_uri,
                        "resource": RESOURCE,
                    },
                )
                response.raise_for_status()
                tokens = response.json()
                jwks_response = await client.get(JWKS_ENDPOINT)
                jwks_response.raise_for_status()
                jwks = jwks_response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SiwcError("oauth_exchange_failed") from exc
        claims = self._validate_id_token(
            str(tokens.get("id_token") or ""),
            jwks,
            client_id=client_id,
            nonce=pending.nonce,
        )
        scopes = set(str(tokens.get("scope") or "").split())
        if "chatgpt.tokens.use.direct" not in scopes:
            raise SiwcError("chatgpt_plan_permission_missing")
        if not tokens.get("access_token") or not tokens.get("refresh_token"):
            raise SiwcError("oauth_tokens_incomplete")
        expires_in = int(tokens.get("expires_in") or 3600)
        saved_at = datetime.now(UTC)
        record = {
            "auth_mode": "siwc",
            "client_id": client_id,
            "ext_agent_host_id": self._host_id(),
            "subject": str(claims["sub"]),
            "email": str(claims.get("email") or ""),
            "issuer": str(claims["iss"]),
            "id_token": str(tokens["id_token"]),
            "access_token": str(tokens["access_token"]),
            "refresh_token": str(tokens["refresh_token"]),
            "token_type": str(tokens.get("token_type") or "Bearer"),
            "scopes": sorted(scopes),
            "saved_at": saved_at.isoformat(),
            "expires_at": (saved_at + timedelta(seconds=expires_in)).isoformat(),
        }
        self._credentials.set(REGISTRATION_SERVICE, {
            "client_id": client_id,
            "ext_agent_host_id": record["ext_agent_host_id"],
            "subject": record["subject"],
            "email": record["email"],
        })
        await self._accounts.connect("codex", record)
        return await self._accounts.record_observation(AccountObservation(
            backend="codex",
            account_ref=str(claims.get("email") or claims["sub"]),
            runtime_id="",
            runtime_version="",
            runtime_profile="",
            identity_verified=True,
            inference_verified=False,
            billing=BillingKind.UNKNOWN,
            entitlement_status="permission_granted",
            quota={},
            evidence="siwc-identity-and-plan-permission-verified; inference-not-verified",
            reason_code="subscription_inference_not_verified",
        ))

    def _validate_id_token(
        self,
        token: str,
        jwks: dict[str, Any],
        *,
        client_id: str,
        nonce: str,
    ) -> dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            raise SiwcError("id_token_malformed")
        try:
            header = json.loads(_decode_segment(parts[0]))
            claims = json.loads(_decode_segment(parts[1]))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise SiwcError("id_token_malformed") from exc
        if header.get("alg") != "RS256" or not header.get("kid"):
            raise SiwcError("id_token_algorithm_invalid")
        keys = jwks.get("keys") if isinstance(jwks, dict) else None
        key = next(
            (
                item
                for item in keys or []
                if isinstance(item, dict)
                and item.get("kid") == header["kid"]
                and item.get("kty") == "RSA"
            ),
            None,
        )
        if key is None:
            raise SiwcError("id_token_key_unknown")
        try:
            public_key = rsa.RSAPublicNumbers(
                int.from_bytes(_decode_segment(str(key["e"])), "big"),
                int.from_bytes(_decode_segment(str(key["n"])), "big"),
            ).public_key()
            public_key.verify(
                _decode_segment(parts[2]),
                f"{parts[0]}.{parts[1]}".encode("ascii"),
                PKCS1v15(),
                SHA256(),
            )
        except (InvalidSignature, KeyError, ValueError, TypeError) as exc:
            raise SiwcError("id_token_signature_invalid") from exc
        audience = claims.get("aud")
        if claims.get("iss") != "https://auth.openai.com":
            raise SiwcError("id_token_issuer_invalid")
        if not (audience == client_id or isinstance(audience, list) and client_id in audience):
            raise SiwcError("id_token_audience_invalid")
        if claims.get("nonce") != nonce:
            raise SiwcError("id_token_nonce_invalid")
        if float(claims.get("exp") or 0) <= self._now():
            raise SiwcError("id_token_expired")
        if not claims.get("sub"):
            raise SiwcError("id_token_subject_missing")
        return claims

    async def refresh(self) -> dict[str, Any]:
        """Rotate the SIWC token set; the caller restarts app-server when idle."""
        self._credentials.refresh_if_changed()
        current = self._credentials.get(TOKEN_SERVICE) or {}
        client_id = str(current.get("client_id") or "")
        refresh_token = str(current.get("refresh_token") or "")
        if current.get("auth_mode") != "siwc" or not client_id or not refresh_token:
            raise SiwcError("refresh_credentials_missing")
        try:
            async with httpx.AsyncClient(timeout=30, transport=self._transport) as client:
                response = await client.post(
                    TOKEN_ENDPOINT,
                    data={
                        "grant_type": "refresh_token",
                        "client_id": client_id,
                        "refresh_token": refresh_token,
                        "resource": RESOURCE,
                    },
                )
                response.raise_for_status()
                replacement = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SiwcError("token_refresh_failed") from exc
        if not replacement.get("access_token") or not replacement.get("refresh_token"):
            raise SiwcError("token_refresh_incomplete")
        scopes = set(str(replacement.get("scope") or "").split()) or set(
            current.get("scopes") or []
        )
        if "chatgpt.tokens.use.direct" not in scopes:
            raise SiwcError("chatgpt_plan_permission_missing")
        saved_at = datetime.now(UTC)
        expires_in = int(replacement.get("expires_in") or 3600)
        updated = {
            **current,
            "access_token": str(replacement["access_token"]),
            "refresh_token": str(replacement["refresh_token"]),
            "token_type": str(replacement.get("token_type") or current.get("token_type") or "Bearer"),
            "scopes": sorted(scopes),
            "saved_at": saved_at.isoformat(),
            "expires_at": (saved_at + timedelta(seconds=expires_in)).isoformat(),
        }
        if replacement.get("id_token"):
            updated["id_token"] = str(replacement["id_token"])
        self._credentials.set(TOKEN_SERVICE, updated)
        return {"refreshed": True, "expires_at": updated["expires_at"]}

    async def disconnect(self) -> bool:
        """Attempt remote revocation, then always clear local runtime tokens."""
        self._credentials.refresh_if_changed()
        current = self._credentials.get(TOKEN_SERVICE) or {}
        refresh_token = str(current.get("refresh_token") or "")
        client_id = str(current.get("client_id") or "")
        remote_confirmed = False
        if refresh_token and client_id:
            try:
                async with httpx.AsyncClient(timeout=30, transport=self._transport) as client:
                    config_response = await client.get(OIDC_CONFIGURATION)
                    config_response.raise_for_status()
                    endpoint = str(config_response.json().get("revocation_endpoint") or "")
                    if not endpoint.startswith("https://auth.openai.com/"):
                        raise SiwcError("revocation_endpoint_invalid")
                    response = await client.post(
                        endpoint,
                        data={
                            "token": refresh_token,
                            "token_type_hint": "refresh_token",
                            "client_id": client_id,
                        },
                    )
                    response.raise_for_status()
                    remote_confirmed = True
            except (httpx.HTTPError, ValueError, SiwcError):
                remote_confirmed = False
        await self._accounts.disconnect("codex")
        self._credentials.delete(TOKEN_SERVICE)
        return remote_confirmed
