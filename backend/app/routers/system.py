from fastapi import APIRouter
from app.schemas.system import HealthResponse,RootResponse
from app.config import settings
from sqlalchemy import text
from app.database import engine


router = APIRouter()


@router.get("/",response_model = RootResponse)
def root() ->RootResponse:
    return{
        "message" : "Welcome to DocMind AI",
        "version" :  settings.app_version

    }

@router.get("/health",response_model = HealthResponse)
def health() -> HealthResponse:
    return{
        "status" : "healthy",
        "service" : "docmind-ai"

    }



@router.get("/db-health")
def database_health():

    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        value = result.scalar()

    return {
        "database": "connected",
        "result": value
    }
