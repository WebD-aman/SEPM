"""FastAPI application entry point."""
from contextlib import asynccontextmanager
import logging

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from routes import chat, triage, diet, food, drug, consultation

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("medai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting MedAI API")
    # Lazy loading keeps deployments healthy when an optional RAG dependency is unavailable.
    yield
    logger.info("Stopping MedAI API")


app = FastAPI(
    title="MedAI API",
    description="Medical information assistant and document RAG API",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled request error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "An internal server error occurred. Please try again."})


app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(triage.router, prefix="/api/triage", tags=["triage"])
app.include_router(diet.router, prefix="/api/diet", tags=["diet"])
app.include_router(food.router, prefix="/api/food", tags=["food"])
app.include_router(drug.router, prefix="/api/drug", tags=["drug"])
app.include_router(consultation.router, prefix="/api/consultation", tags=["consultation"])


@app.get("/", tags=["health"])
async def root():
    return {"message": "MedAI API is running", "status": "ok"}


@app.get("/health", tags=["health"])
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000)
