from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import os

from rate_limiter.limiter import RateLimiter
from gateway.ml_detector import MLDetector


# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="Intelligent Distributed Rate Limiter",
    description=(
        "API Gateway with Redis distributed rate limiting "
        "and intelligent traffic detection"
    ),
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# CONFIGURATION
# ============================================================

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8001"
)

REDIS_HOST = os.getenv(
    "REDIS_HOST",
    "127.0.0.1"
)

REDIS_PORT = int(
    os.getenv(
        "REDIS_PORT",
        "6379"
    )
)

RATE_LIMIT = 5
RATE_WINDOW = 60


# ============================================================
# RATE LIMITER
# ============================================================

rate_limiter = RateLimiter(
    limit=RATE_LIMIT,
    window=RATE_WINDOW,
    redis_host=REDIS_HOST,
    redis_port=REDIS_PORT
)


# ============================================================
# ML DETECTOR
# ============================================================

ml_detector = MLDetector(
    history_size=50,
    burst_threshold=10,
    suspicious_score=0.70
)


# ============================================================
# CLIENT IDENTIFICATION
# ============================================================

def get_client_id(request: Request):

    client_id = request.headers.get(
        "X-Client-ID"
    )

    if client_id:
        return client_id

    if request.client:
        return request.client.host

    return "unknown"


# ============================================================
# ROOT
# ============================================================

@app.get("/")
async def root():

    return {
        "service": "gateway",
        "status": "running",
        "rate_limit": RATE_LIMIT,
        "window_seconds": RATE_WINDOW,
        "backend": BACKEND_URL,
        "ml_detector": "enabled"
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
async def health():

    redis_connected = (
        rate_limiter.is_redis_connected()
    )

    return {
        "service": "gateway",
        "status": "healthy",
        "redis": (
            "connected"
            if redis_connected
            else "disconnected"
        ),
        "backend": BACKEND_URL,
        "ml_detector": "enabled"
    }


# ============================================================
# HELLO / MAIN PROXY
# ============================================================

@app.get("/hello")
async def hello(request: Request):

    client_id = get_client_id(
        request
    )

    # --------------------------------------------------------
    # ML TRAFFIC ANALYSIS
    # --------------------------------------------------------

    traffic_analysis = (
        ml_detector.record_request(
            client_id
        )
    )

    # --------------------------------------------------------
    # RATE LIMIT CHECK
    # --------------------------------------------------------

    allowed, remaining = (
        rate_limiter.check(
            client_id
        )
    )

    # --------------------------------------------------------
    # RATE LIMIT EXCEEDED
    # --------------------------------------------------------

    if not allowed:

        return JSONResponse(
            status_code=429,

            content={
                "error": "Rate limit exceeded",

                "client_id": client_id,

                "rate_limit": {
                    "limit": RATE_LIMIT,
                    "window_seconds": RATE_WINDOW,
                    "remaining": 0
                },

                "traffic_analysis":
                    traffic_analysis
            },

            headers={
                "X-RateLimit-Limit":
                    str(RATE_LIMIT),

                "X-RateLimit-Remaining":
                    "0",

                "Retry-After":
                    str(RATE_WINDOW)
            }
        )

    # --------------------------------------------------------
    # FORWARD REQUEST TO BACKEND
    # --------------------------------------------------------

    try:

        async with httpx.AsyncClient() as client:

            response = await client.get(
                f"{BACKEND_URL}/hello",
                timeout=10.0
            )

    except httpx.RequestError as error:

        return JSONResponse(
            status_code=502,

            content={
                "error":
                    "Backend service unavailable",

                "details":
                    str(error),

                "client_id":
                    client_id
            }
        )

    # --------------------------------------------------------
    # BACKEND RESPONSE
    # --------------------------------------------------------

    try:

        backend_data = response.json()

    except Exception:

        backend_data = {
            "response": response.text
        }

    # --------------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------------

    return JSONResponse(

        status_code=response.status_code,

        content={

            "gateway": {

                "service":
                    "gateway",

                "client_id":
                    client_id,

                "allowed":
                    True,

                "remaining":
                    remaining
            },

            "traffic_analysis":
                traffic_analysis,

            "backend":
                backend_data
        },

        headers={

            "X-RateLimit-Limit":
                str(RATE_LIMIT),

            "X-RateLimit-Remaining":
                str(remaining)
        }
    )


# ============================================================
# RATE LIMIT INFORMATION
# ============================================================

@app.get("/rate-limit")
async def rate_limit_info(
    request: Request
):

    client_id = get_client_id(
        request
    )

    current = (
        rate_limiter.get_current_count(
            client_id
        )
    )

    remaining = (
        rate_limiter.get_remaining(
            client_id
        )
    )

    traffic = (
        ml_detector.get_client_status(
            client_id
        )
    )

    return {

        "client_id":
            client_id,

        "rate_limit": {

            "limit":
                RATE_LIMIT,

            "window_seconds":
                RATE_WINDOW,

            "current_requests":
                current,

            "remaining_requests":
                remaining
        },

        "traffic_analysis":
            traffic
    }


# ============================================================
# TRAFFIC ANALYSIS
# ============================================================

@app.get("/traffic")
async def traffic_info(
    request: Request
):

    client_id = get_client_id(
        request
    )

    return ml_detector.get_client_status(
        client_id
    )


# ============================================================
# RESET RATE LIMIT
# ============================================================

@app.delete("/rate-limit")
async def reset_rate_limit(
    request: Request
):

    client_id = get_client_id(
        request
    )

    rate_limiter.reset(
        client_id
    )

    ml_detector.reset_client(
        client_id
    )

    return {

        "message":
            "Rate limit and traffic history reset",

        "client_id":
            client_id
    }


# ============================================================
# SYSTEM STATUS
# ============================================================

@app.get("/status")
async def status():

    redis_connected = (
        rate_limiter.is_redis_connected()
    )

    return {

        "gateway":
            "online",

        "redis":
            (
                "connected"
                if redis_connected
                else "disconnected"
            ),

        "backend":
            BACKEND_URL,

        "rate_limiter":
            "enabled",

        "ml_detector":
            "enabled"
    }