from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .optimizer import optimize
from .scenario import Scenario


app = FastAPI(title="Optimización de ayudas humanitarias")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(ValueError)
async def invalid_data(_: Request, exc: ValueError):
    return JSONResponse(status_code=422, content={"detail": f"Datos inválidos: {exc}"})


@app.exception_handler(RuntimeError)
async def unverified_solution(_: Request, exc: RuntimeError):
    # La verificación posterior al solver detectó una solución inconsistente.
    return JSONResponse(
        status_code=500,
        content={"detail": f"La solución del solver no superó la verificación: {exc}"},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/scenarios/optimize")
def optimize_scenario(scenario: Scenario):
    return optimize(scenario)
