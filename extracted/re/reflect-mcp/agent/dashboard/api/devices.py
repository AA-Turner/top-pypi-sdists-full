# @scry.entry
# id: code.device-tokens-api~bf78147f
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:push-notifications", "push-notifications", "topic:device-tokens", "device-tokens", "topic:dashboard-api", "dashboard-api", "scope:dashboard", "dashboard"]
# summary: >
#   POST /api/v1/device-tokens registers the signed-in user's iPhone push
#   token (body {token}); DELETE /api/v1/device-tokens removes it (the app
#   signing out). Login required (401 otherwise, the Origin check applies
#   as for every unsafe method). A body that is not a 64 to 200
#   character hex device token answers 422. Tokens are kept per user in
#   agent/lib/push_devices. The response never repeats the token. Also:
#   device token api, register iPhone for push, APNs token route,
#   DeviceTokenBody, push registration endpoint.
# rationale: >
#   The iOS app gets its device token from Apple after the user allows
#   notifications; this is the box's side of that registration.
# applies: >
#   changing how the app registers for push, adding a device field,
#   debugging a phone that gets no pushes
# seeded_questions:
#   - "What endpoint registers an iPhone for push notifications?"
#   - "POST device-tokens route"
# @scry.entry.end
"""POST and DELETE /api/v1/device-tokens: the signed-in user's push tokens."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from agent.dashboard.api.http import ApiError
from agent.dashboard.core.paths import PATHS
from agent.lib import push_devices


class DeviceTokenBody(BaseModel):
    token: str = Field(max_length=300)


class DeviceTokenResult(BaseModel):
    ok: bool
    devices: int


def build_router(require_user) -> APIRouter:
    r = APIRouter()

    @r.post("/device-tokens", response_model=DeviceTokenResult,
            operation_id="register_device_token")
    def register(body: DeviceTokenBody, email: str = Depends(require_user)):
        token = body.token.strip()
        if not push_devices.add(PATHS.root, email, token):
            raise ApiError(422, "invalid_token", "token: not a device token")
        return DeviceTokenResult(ok=True, devices=len(push_devices.tokens(PATHS.root, email)))

    @r.delete("/device-tokens", response_model=DeviceTokenResult,
              operation_id="remove_device_token")
    def remove(body: DeviceTokenBody, email: str = Depends(require_user)):
        push_devices.remove(PATHS.root, email, body.token.strip())
        return DeviceTokenResult(ok=True, devices=len(push_devices.tokens(PATHS.root, email)))

    return r
