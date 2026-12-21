"""Installation credentials for an owner-operated GitHub App. Tokens stay in memory."""
from __future__ import annotations

import asyncio
import base64
import json
import time
from datetime import datetime
from typing import Any

import httpx
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

SERVICE = "github_app"
FEATURES = ("investigate", "lessons", "actions")


class AppError(RuntimeError):
    """Safe for display. Never forward provider bodies or private key errors."""


def _encode(data: bytes) -> bytes:
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def _jwt(record: dict) -> str:
    try:
        key = serialization.load_pem_private_key(record["private_key"].encode(), password=None)
        if not isinstance(key, rsa.RSAPrivateKey):
            raise ValueError
    except (ValueError, TypeError, KeyError, UnsupportedAlgorithm) as exc:
        raise AppError("Choose the unencrypted RSA private key downloaded from GitHub.") from exc
    now = int(time.time())
    claims = {"iat": now - 60, "exp": now + 540, "iss": record["app_id"]}
    message = _encode(b'{"alg":"RS256","typ":"JWT"}') + b"." + _encode(json.dumps(claims).encode())
    signature = key.sign(message, padding.PKCS1v15(), hashes.SHA256())
    return (message + b"." + _encode(signature)).decode()


class GitHubApp:
    def __init__(self, credentials: Any, transport: Any = None) -> None:
        self.credentials = credentials
        self.transport = transport
        self.lock = asyncio.Lock()
        self.tokens: dict[tuple[str, bool], tuple[str, float]] = {}
        self.record = (credentials.get(SERVICE) if credentials else None) or {}
        if not isinstance(self.record, dict) or not self.record.get("installations"):
            self.record = {}

    def status(self) -> dict:
        return {key: self.record.get(key) for key in ("app_id", "installations", "repositories")}

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url="https://api.github.com", timeout=20, transport=self.transport)

    async def _issue(self, client: httpx.AsyncClient, jwt: str, installation: str, write: bool) -> tuple[str, float]:
        permissions = {"actions": "write"} if write else {"actions": "read", "checks": "read", "contents": "read"}
        try:
            response = await client.post(
                f"/app/installations/{installation}/access_tokens",
                headers={"Authorization": f"Bearer {jwt}"}, json={"permissions": permissions},
            )
            response.raise_for_status()
            body = response.json()
            return body["token"], datetime.fromisoformat(body["expires_at"]).timestamp()
        except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
            hint = "Actions write" if write else "Actions, Checks and Contents read"
            raise AppError(f"Check the App ID, private key, installation {installation} and {hint} permissions.") from exc

    async def connect(self, app_id: str, installations: list[str], key: str) -> dict:
        async with self.lock:
            if self.credentials is None:
                raise AppError("The encrypted credential store is unavailable.")
            if len(key) > 16384:
                raise AppError("Choose a GitHub App PEM key under 16 KB.")
            if not key and app_id == self.record.get("app_id"):
                key = self.record["private_key"]
            ids = list(dict.fromkeys(installations))
            if not 1 <= len(ids) <= 25 or not all(
                value.isascii() and value.isdecimal() and len(value) <= 20 for value in [app_id, *ids]
            ):
                raise AppError("Enter a numeric App ID and one to 25 numeric installation IDs.")
            repos: dict[str, str] = {}
            record = {"app_id": app_id, "private_key": key, "installations": ids, "repositories": repos}
            jwt = await asyncio.to_thread(_jwt, record)
            tokens = {}
            async with self._client() as client:
                for installation in ids:
                    token, expiry = await self._issue(client, jwt, installation, False)
                    tokens[installation, False] = token, expiry
                    for page in range(1, 101):
                        try:
                            result = await client.get(
                                f"/installation/repositories?per_page=100&page={page}",
                                headers={"Authorization": f"Bearer {token}"},
                            )
                            result.raise_for_status()
                            rows = result.json()["repositories"]
                            for row in rows:
                                repos[row["full_name"]] = installation
                        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
                            raise AppError("Could not list installation repositories. Check GitHub access and retry.") from exc
                        if "next" not in result.links:
                            break
                    else:
                        raise AppError("Select fewer repositories in the GitHub App installation.")
            self.credentials.set(SERVICE, record)
            self.record = record
            self.tokens = tokens
            return self.status()

    async def disconnect(self) -> None:
        async with self.lock:
            if self.credentials is not None:
                self.credentials.delete(SERVICE)
            self.record = {}
            self.tokens.clear()

    async def token(self, repo: str, *, write: bool = False) -> str:
        if not repo or not self.record:
            return ""
        async with self.lock:
            installation = next((v for k, v in self.record.get("repositories", {}).items() if k.lower() == repo.lower()), None)
            if not installation:
                return ""
            cache_key = (installation, write)
            token, expiry = self.tokens.get(cache_key, ("", 0))
            if expiry <= time.time() + 120:
                jwt = await asyncio.to_thread(_jwt, self.record)
                async with self._client() as client:
                    token, expiry = await self._issue(client, jwt, installation, write)
                self.tokens[cache_key] = token, expiry
            return token
