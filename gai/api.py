# gai/api.py
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any, Literal, Optional

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from gai import workflow as wf
from gai.daily import daily
from gai.registry import IDS, CLASS, EQUITIES, ACTIVE_BASES, ACTIVE_CLASSES, registry, validate_active
from gai.engine import solve

COUNTRY = Literal["US", "CN", "GB"]
RISK = Literal["Moderate", "Conservative", "Aggressive"]
MODE = Literal["demo", "market"]

ALLOWED_HOSTS = {"localhost", "127.0.0.1", "testserver"}

EQUITY_IDS = EQUITIES
VALID_CLASSES = set(CLASS)
class PortfolioParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country: COUNTRY
    capital: float = Field(..., gt=0, le=1e10)
    method: Literal["strategic","goal"]="strategic"
    estimator: Literal["shrink","mean"]="shrink"
    horizon: Literal[1,3,5,10]=5
    target: float = Field(ge=0,le=1)
    risk: RISK
    classes: list[str]
    exclude: list[str]
    mode: MODE
    ai: bool

    @field_validator("capital")
    @classmethod
    def _finite_capital(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("capital must be finite")
        cents = round(v * 100)
        if abs(cents - v * 100) > 1e-6:
            raise ValueError("capital must be exact cents")
        if cents <= 0 or cents > int(1e10 * 100):
            raise ValueError("capital out of range")
        return v

    @field_validator("target")
    @classmethod
    def _finite_target(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("target must be finite")
        return v

    @field_validator("classes")
    @classmethod
    def _classes_unique_valid(cls, v: list[str]) -> list[str]:
        if len(set(v)) != len(v):
            raise ValueError("classes must be unique")
        for c in v:
            if c not in VALID_CLASSES:
                raise ValueError(f"unknown class: {c}")
        return v

    @field_validator("exclude")
    @classmethod
    def _exclude_unique_valid(cls, v: list[str]) -> list[str]:
        if len(set(v)) != len(v):
            raise ValueError("exclude must be unique")
        for c in v:
            if c not in EQUITY_IDS:
                raise ValueError(f"exclude id not allowed: {c}")
        return v

    @model_validator(mode="after")
    def _check(self):
        if self.mode=='market' and self.ai:
            raise ValueError('Private studies are local only')
        if not self.classes:
            raise ValueError("classes must be non-empty")
        return self


class ActivePortfolioParams(PortfolioParams):
    @model_validator(mode='after')
    def active_scope(self):
        validate_active(self.country, self.classes)
        return self


def _params_from_dict(p: dict[str, Any]) -> PortfolioParams:
    return PortfolioParams.model_validate(p)


def _z_from_params(p: PortfolioParams) -> dict[str, Any]:
    try:
        s,_ = daily.case(p.country,p.mode)
        z = solve(p.model_dump(), s, frontier=True)
    except ValueError:
        raise
    except Exception:
        raise ValueError("solve failed")
    return z


app = FastAPI(title="GAI", docs_url=None, redoc_url=None, openapi_url=None)


# ---------- Host / origin guards ----------

@app.middleware("http")
async def _guard(request: Request, call_next):
    host = request.headers.get("host", "")
    hostname = host.split(":")[0].lower()
    if hostname not in ALLOWED_HOSTS:
        return JSONResponse({"detail": "forbidden host"}, status_code=400)

    method = request.method.upper()
    if method in {"POST", "PUT", "PATCH", "DELETE"}:
        path = request.url.path
        allow_no_json = path.endswith("/resume")
        origin = request.headers.get("origin")
        if origin:
            if origin != str(request.base_url).rstrip("/"):
                return JSONResponse({"detail":"cross-origin blocked"},status_code=403)
            o = origin.lower()
            ok = False
            for h in ALLOWED_HOSTS:
                if o in (f"http://{h}", f"https://{h}") or o.startswith(f"http://{h}:") or o.startswith(f"https://{h}:"):
                    ok = True
                    break
            if not ok:
                return JSONResponse({"detail": "cross-origin not allowed"}, status_code=403)
        if not allow_no_json:
            ctype = request.headers.get("content-type", "")
            if not ctype.lower().startswith("application/json"):
                return JSONResponse({"detail": "application/json required"}, status_code=415)

    try:
        response = await call_next(request)
    except ValueError:
        return JSONResponse({"detail": "invalid request"}, status_code=422)
    except KeyError:
        return JSONResponse({"detail": "not found"}, status_code=404)
    except Exception:
        return JSONResponse({"detail": "internal error"}, status_code=500)
    return response


@app.exception_handler(ValueError)
async def _ve_handler(request: Request, exc: ValueError):
    return JSONResponse({"detail": str(exc)[:160]}, status_code=422)


@app.exception_handler(KeyError)
async def _ke_handler(request: Request, exc: KeyError):
    return JSONResponse({"detail": "not found"}, status_code=404)


# ---------- Startup recovery ----------

@app.on_event("startup")
def _startup_recover() -> None:
    wf.recover()
    from gai.home_market import home_market
    home_market.schedule()
    if feed()=='public':
        from gai.public_market import schedule
        schedule()


# ---------- Endpoints ----------

@app.post("/api/preview")
def api_preview(body: ActivePortfolioParams) -> dict[str, Any]:
    z = _z_from_params(body)
    return z


@app.post("/api/runs")
def api_create_run(body: ActivePortfolioParams, background: BackgroundTasks, request: Request) -> dict[str, Any]:
    z = _z_from_params(body)
    requested=request.headers.get('x-snapshot')
    if requested and requested!=z['meta']['hash']:
        raise ValueError('Market updated. Review a fresh preview before saving.')
    if body.mode=="market"  and os.getenv("GAI_SAVE_DERIVED")!="1":
        raise ValueError("Private preview only. Saving derived analysis requires local license approval.")
    run = wf.create(z)
    run_id = run["id"] if isinstance(run, dict) else run.id
    background.add_task(wf.execute, run_id)
    return wf.get(run_id)


@app.get("/api/runs/{run_id}")
def api_get_run(run_id: str) -> dict[str, Any]:
    return wf.get(run_id)


@app.post("/api/runs/{run_id}/resume")
def api_resume_run(run_id: str, background: BackgroundTasks) -> dict[str, Any]:
    run = wf.resume(run_id)
    background.add_task(wf.execute, run_id)
    return run


@app.get("/api/runs")
def api_list_runs() -> list[dict[str, Any]]:
    return wf.listing()


@app.get("/api/market")
def api_market(country: COUNTRY, mode: Literal['market','demo','public']) -> dict[str, Any]:
    if mode=='public':
        if feed()!='public':raise ValueError('Public provider not enabled')
        from gai.public_market import public_market
        return public_market.get()
    s,periods=daily.case(country,mode)
    meta={k:v for k,v in s.items() if k not in ('returns','domestic','rf','dates','sources')}
    if mode=='market':
        if daily.error:meta['status']=daily.error
        if daily.failed:meta['status']+=' · check '+', '.join(daily.failed)
    rows=[]
    for i,k in enumerate(IDS):
        row=periods['1M'][i]
        obs=row['end']
        demo=mode=='demo'
        price=None
        if obs and not demo:
            if k=='CASH':price=1.
            else:
                book=daily.book
                from gai.universe import CODES
                price=float(book['funds'][CODES[i]].loc[:obs].dropna().iloc[-1])
        status='Synthetic' if demo else 'Unavailable' if not obs else 'Stale' if daily.error or row['status']=='stale' else 'Latest Available'
        rows.append(dict(id=k,name=s['names'][i],assetClass=CLASS[i],currency=s['currency'] if demo or k=='CASH' else 'USD',
              price=price,basis=s['basis'],source=s['source'],observation=obs,retrieved=s['updated'],
              lastSuccessfulUpdate=s['updated'],status=status,availability='Available' if obs else 'Unavailable',
              changes={t:v[i]['value'] for t,v in periods.items()},starts={t:v[i]['start'] for t,v in periods.items()}))
    return dict(meta=meta,periods=periods,macro=s['macro'],instruments=rows,
                label='Synthetic · historical fixture · simulated returns' if demo else 'Private · local currency changes, ETF levels in USD',
                warning=daily.error if not demo else None)

def feed():
    return 'market' if daily.token else 'public' if os.getenv('GAI_PUBLIC_FEED')=='1' else 'demo'

@app.get('/api/config')
def config():
    from gai.desk.controller import service
    research = bool(service.model.routes())
    return dict(feed=feed(),homeMarket=True,research=research,researchProvider=service.model.provider if research else 'No model configured',mode='market' if daily.token else 'demo',
                registry=[dict(row, active=row['assetClass'] in ACTIVE_CLASSES) for row in registry('US','demo')],activeCountries=ACTIVE_BASES,activeAssetClasses=ACTIVE_CLASSES,savePrivate=os.getenv('GAI_SAVE_DERIVED')=='1',
                versions={k:v[0]['hash'] for k,v in daily.cases.items()})

@app.get('/api/home-market')
def api_home_market():
    from gai.home_market import home_market
    return home_market.get()


@app.post('/api/home-market/refresh')
def refresh_home_market():
    from gai.home_market import home_market
    return home_market.get(force=True)


@app.post('/api/refresh')
def refresh():
    if feed()=='public':
        from gai.public_market import public_market
        return public_market.get(force=True)
    if daily.token:daily.refresh()
    return config()

from gai.desk.routes import router as research_router
app.include_router(research_router)
from gai.desk.settings_routes import router as model_settings_router
app.include_router(model_settings_router)

# ---------- Static frontend (served AFTER routes) ----------

_dist = Path(__file__).resolve().parent.parent / "web" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="dist")
