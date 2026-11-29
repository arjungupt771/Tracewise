from fastapi import APIRouter
from backend.app.api.v1.projects import router as projects_router
from backend.app.api.v1.agents import router as agents_router
from backend.app.api.v1.datasets import router as datasets_router
from backend.app.api.v1.evaluations import router as evaluations_router
from backend.app.api.v1.traces import router as traces_router
from backend.app.api.v1.regression import router as regression_router
from backend.app.api.v1.benchmarks import router as benchmarks_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(projects_router)
api_router.include_router(agents_router)
api_router.include_router(datasets_router)
api_router.include_router(evaluations_router)
api_router.include_router(traces_router)
api_router.include_router(regression_router)
api_router.include_router(benchmarks_router)
