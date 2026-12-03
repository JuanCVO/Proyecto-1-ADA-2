from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .optimizer import optimize
from .scenario import Scenario


app = FastAPI(title="Optimización de ayudas humanitarias")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


@app.post("/scenarios/optimize")
def optimize_scenario(scenario: Scenario):
    return optimize(scenario)
