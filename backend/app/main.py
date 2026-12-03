from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import evaluations, health, images, measurements, studies
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="MLOpérculo API",
    description=(
        "API de apoyo al análisis de ultrasonido dúplex Doppler para vTOS. "
        "Prototipo de investigación: no es un dispositivo médico."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(studies.router)
app.include_router(images.router)
app.include_router(measurements.router)
app.include_router(evaluations.router)
