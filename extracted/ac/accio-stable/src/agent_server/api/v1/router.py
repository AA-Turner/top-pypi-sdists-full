from fastapi import APIRouter

from agent_server.api.v1.session.router import router as session_router
from agent_server.api.v1.status import router as status_router
from agent_server.api.v1.turn.router import router as turn_router


router = APIRouter()
router.include_router(status_router)
router.include_router(session_router, prefix="/v1")
router.include_router(turn_router, prefix="/v1")
