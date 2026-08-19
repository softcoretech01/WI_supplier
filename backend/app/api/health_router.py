from fastapi import APIRouter
from app.core.config import settings
from app.api.responses import StandardResponse, success_response

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=StandardResponse[dict])
def health_check():
    return success_response(data={
        "database": "connected",
        "server": settings.DB_SERVER,
        "database_name": settings.DB_DATABASE
    })
