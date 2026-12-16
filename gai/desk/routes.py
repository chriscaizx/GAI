from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from gai.desk.controller import service

router = APIRouter(prefix="/api/research/runs")


from gai.api import ActivePortfolioParams
class RunParams(ActivePortfolioParams):
    liquidity: float = Field(0.0, ge=0, le=1)
    reserve: float = Field(0.0, ge=0, le=1)
    loss: Optional[float] = Field(None, ge=0, le=1)
    ai: bool = False



@router.post("")
def start(p: RunParams):


    payload = p.model_dump()
    payload["ai"] = False  # force original

    return service.start(payload)


@router.get("")
def list_runs():
    return service.list()


@router.get("/{id}")
def get_run(id: str):
    return service.get(id)


@router.get("/{id}/events")
def get_events(id: str):
    run = service.get(id)
    return run.get("events", [])


@router.get("/{id}/result")
def get_result(id: str):
    run = service.get(id)
    if run.get("status") != "VERIFIED":
        raise HTTPException(status_code=409, detail="Run not verified")
    return run.get("result")


@router.post("/{id}/resume")
def resume(id: str):
    return service.resume(id)


@router.post("/{id}/cancel")
def cancel(id: str):
    return service.cancel(id)
