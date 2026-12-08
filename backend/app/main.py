from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.config import settings
from app.routers.system import router as system_router
from app.routers.documents import router as documents_router
from app.routers import search
from app.routers import ask

app = FastAPI(
    title = settings.app_name,
    version= settings.app_version
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(system_router)
app.include_router(documents_router)
app.include_router(search.router)
app.include_router(ask.router)


# class RootResponse(BaseModel):
#     message : str
#     version :str


# class HealthResponse(BaseModel):
#     status :str
#     service : str


# @app.get("/",response_model = RootResponse)
# def root() -> RootResponse:
#     return{
#   "message": "Welcome to DocMind AI",
#   "version": settings.app_version
# }

# @app.get("/health", response_model = HealthResponse)
# def health() -> HealthResponse:
#     return {
#   "status": "healthy",
#   "service": "docmind-ai"
# }

