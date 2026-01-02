from fastapi import APIRouter

health_router = APIRouter(prefix="/v1/orate-rag", tags=['health'])


@health_router.get("/ping")
async def ping():
    return "pong"


@health_router.get("/readiness")
async def readiness():
    return "UP"
