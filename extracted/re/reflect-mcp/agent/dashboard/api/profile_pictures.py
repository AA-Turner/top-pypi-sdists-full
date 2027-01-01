# @scry.entry
# id: code.dashboard-api-profile-pictures~0d0a7e46
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:luna", "luna", "topic:profile-picture", "profile-picture", "topic:api", "api", "scope:reflect-mcp"]
# summary: >
#   GET /api/v1/profile-pictures/{id}: the 256x256 PNG of one roster picture, for a signed-in user only (401 otherwise, 404 for an id not in the manifest), cached as private so no shared cache keeps a Microsoft picture. Also: profile picture route, xp picture endpoint, get_profile_picture, picture bytes.
# rationale: >
#   The pictures may not be on a public page, so they are served through the login-gated API instead of the dashboard's static files.
# applies: changing how the Start menu header loads its picture, adding a roster picture route, checking a picture is not public
# seeded_questions:
#   - "How does the dashboard serve the Luna profile pictures?"
#   - "Are the XP pictures behind login?"
# @scry.entry.end
"""GET /api/v1/profile-pictures/{id}: one roster picture, for a signed-in user only."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from agent.dashboard import profile_pictures
from agent.dashboard.api.http import ApiError


def build_router(require_user) -> APIRouter:
    r = APIRouter()

    @r.get("/profile-pictures/{picture_id}", operation_id="get_profile_picture",
           response_class=FileResponse,
           responses={200: {"description": "The picture, a 256x256 PNG",
                            "content": {"image/png": {"schema": {"type": "string", "format": "binary"}}}},
                      404: {"description": "No such picture"}})
    def get_profile_picture(picture_id: str, _email: str = Depends(require_user)):
        path = profile_pictures.find(picture_id)
        if path is None:
            raise ApiError(404, "not_found", "No such picture.")
        # private: the pictures are for signed-in users and no shared cache keeps one.
        return FileResponse(path, media_type="image/png", content_disposition_type="inline",
                            headers={"Cache-Control": "private, max-age=86400",
                                     "X-Content-Type-Options": "nosniff"})

    return r
