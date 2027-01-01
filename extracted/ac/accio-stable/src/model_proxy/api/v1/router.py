"""Model Proxy endpoints with versioned and root-relative client paths."""

from fastapi import APIRouter, Request

from model_proxy.types.endpoint import ModelEndpoint

router = APIRouter()
ACCIO_WORK_CHAT_PATH = "/dashscope/chat/completions"


@router.post("/v1/chat/completions")
@router.post("/chat/completions")
@router.post(ACCIO_WORK_CHAT_PATH)
async def chat_completions(request: Request):
    return await request.app.state.proxy.handle(request)


@router.post("/v1/messages")
@router.post("/messages")
async def messages(request: Request):
    return await request.app.state.proxy.handle(request, endpoint=ModelEndpoint.MESSAGES)


@router.post("/v1/responses")
@router.post("/responses")
async def responses(request: Request):
    return await request.app.state.proxy.handle(request, endpoint=ModelEndpoint.RESPONSES)


@router.get("/v1/models")
@router.get("/models")
async def models(request: Request):
    return await request.app.state.proxy.handle(request, endpoint=ModelEndpoint.MODELS)
