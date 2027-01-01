# @scry.entry
# id: code.dashboard-api-secrets~6d00a656
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:secret-drop", "secret-drop", "topic:secrets", "secrets",
#        "topic:react-migration", "react-migration", "scope:reflect-mcp",
#        "reflect-mcp"]
# summary: >
#   GET /api/v1/secrets and POST /api/v1/secrets (React migration unit P8,
#   design 5.6 row 44; spec.reflect-dashboard-files~b8005420 FR7, FR8).
#   GET returns {items: [{name}]}: the names of the secrets already
#   stored, never a value, for the form's suggestions and its "already
#   exists" line (the design's row 43 says the page needs no data; FR7
#   needs the names). POST takes {name, value, overwrite} and answers
#   {name, bytes, sha256_8, replaced}. A refused save is 422 with code
#   invalid_name or invalid_value, or 409 with code exists; the messages
#   are the legacy form's. No response, error or log line carries the
#   value. The write is core/secrets.py, shared with the legacy POST
#   /drop. Also: secrets api, save secret json, secret names list,
#   drop secret React, 409 exists, Replace, sha256_8.
# rationale: >
#   The React Drop secret page saves through this endpoint; keeping the
#   write in core means the form post and the API cannot differ on the
#   name rule, the limit or the log.
# applies: >
#   changing the secret save API, debugging a 409 or 422 from
#   /api/v1/secrets, checking that a secret value is never returned
# seeded_questions:
#   - "How does the React dashboard save a secret?"
#   - "What does POST /api/v1/secrets return?"
#   - "Does any dashboard API return a secret value?"
# @scry.entry.end
# @scry.bind p8 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, row 44
"""/api/v1/secrets: stored secret names, and saving one secret."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint
from agent.dashboard.core import secrets as core
from agent.dashboard.core.paths import PATHS


class SecretName(BaseModel):
    name: str


class SecretNames(BaseModel):
    items: list[SecretName]
    next_cursor: str | None = None


class SecretIn(BaseModel):
    name: str
    value: str
    overwrite: bool = False


class SecretSaved(BaseModel):
    name: str
    bytes: int
    sha256_8: str
    replaced: bool


_STATUS = {"invalid_name": 422, "invalid_value": 422, "exists": 409}


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/secrets", response_model=SecretNames, operation_id="list_secret_names",
                responses={304: {"description": "Not modified"}})
    def list_secret_names(request: Request, _email: str = Depends(require_user)):
        secrets = PATHS.secrets

        def read() -> SecretNames:
            return SecretNames(items=[SecretName(name=n) for n in core.known_names(secrets)])

        return conditional_json(request, ["secrets", file_fingerprint([secrets])], read)

    @router.post("/secrets", response_model=SecretSaved, operation_id="save_secret",
                 responses={409: {"description": "A secret of that name exists"}})
    def save_secret(body: SecretIn, _email: str = Depends(require_user)):
        try:
            saved = core.save(PATHS.secrets, body.name, body.value, body.overwrite)
        except core.SecretError as exc:
            raise ApiError(_STATUS[exc.code], exc.code, exc.message)
        return SecretSaved(**saved)

    return router
