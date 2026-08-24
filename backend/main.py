from fastapi import FastAPI
from datetime import datetime


app = FastAPI(
    title="Distributed Rate Limiter Backend",
    description="Backend service protected by the API Gateway",
    version="1.0.0"
)


@app.get("/")
async def root():
    return {
        "service": "backend",
        "status": "running"
    }


@app.get("/hello")
async def hello():
    return {
        "message": "Hello from backend!",
        "service": "backend",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "backend"
    }