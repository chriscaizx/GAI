"""Local settings endpoints. Credentials are never returned or persisted."""
import json
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from .byok import DisabledModel, ROLES, parse_settings
from .controller import service
from .model import ArkUnavailable

router = APIRouter(prefix="/api/model-settings")


def response(payload, status=200):
    return JSONResponse(payload, status_code=status, headers={"Cache-Control": "no-store"})


async def settings(request):
    try:
        body = await request.body()
        if len(body) > 16_000:
            raise ValueError
        payload = json.loads(body)
    except (ValueError, TypeError):
        raise ValueError("Invalid settings payload.") from None
    return payload, parse_settings(payload)


@router.get("")
def get_settings():
    return response(service.model_settings())


@router.post("")
async def apply_settings(request: Request):
    try:
        _, model = await settings(request)
        service.apply_model(model)
    except ValueError as exc:
        return response({"detail": str(exc)}, 422)
    return get_settings()


@router.post("/test")
async def test_connection(request: Request):
    try:
        payload, model = await settings(request)
        role = payload.get("testRole", "default")
        if role not in ("default", *ROLES):
            raise ValueError("Choose a valid role.")
        result = await run_in_threadpool(model.test, role)
    except ValueError as exc:
        return response({"detail": str(exc)}, 422)
    except ArkUnavailable as exc:
        return response({"detail": str(exc), "errorCode": exc.code}, 502)
    return response(result)


@router.post("/clear")
def clear_settings():
    try:
        service.apply_model(DisabledModel())
    except ValueError as exc:
        return response({"detail": str(exc)}, 409)
    return get_settings()
