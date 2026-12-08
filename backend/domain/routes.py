from fastapi import APIRouter

from domain import bench_routes, witness_routes

router = APIRouter()
router.include_router(bench_routes.router)
router.include_router(witness_routes.router)
