import base64
import logging
import time
from io import BytesIO

from fastapi import FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from PIL import Image
from app.ai import virtual_try_on, AIError, ImageProcessingError
from app.config import get_settings

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="API for virtual try-on using AI",
    version="1.0.0",
    debug=settings.DEBUG,
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

MAX_BYTES = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"image/webp", "image/jpeg", "image/png"}


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests with timing"""
    start_time = time.time()

    logger.info(f"{request.method} {request.url.path}")

    response = await call_next(request)

    process_time = time.time() - start_time
    logger.info(
        f"{request.method} {request.url.path} - {response.status_code} ({process_time:.2f}s)"
    )

    return response


@app.exception_handler(AIError)
async def ai_error_handler(request: Request, exc: AIError):
    """Handle AI service errors"""
    logger.error(f"AI Error: {exc}")
    return JSONResponse(
        status_code=503, content={"detail": str(exc), "error_type": "ai_service_error"}
    )


@app.exception_handler(ImageProcessingError)
async def image_error_handler(request: Request, exc: ImageProcessingError):
    """Handle image processing errors"""
    logger.error(f"Image Error: {exc}")
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc), "error_type": "image_processing_error"},
    )


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {"status": "healthy", "app": settings.APP_NAME, "debug": settings.DEBUG}


def extract_token(auth_header: str) -> str:
    """Extract token from header, supporting both 'token' and 'Bearer token' formats"""
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:]  # Remove 'Bearer ' prefix
    return auth_header


async def read_and_validate_image(file: UploadFile, field_name: str) -> bytes:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"{field_name}: Unsupported media type",
        )

    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail=f"{field_name}: File too large")

    try:
        img = Image.open(BytesIO(data))
        img.load()
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"{field_name}: Invalid image data"
        ) from exc

    return data


def bytes_to_base64(data: bytes) -> str:
    return base64.b64encode(data).decode("utf-8")


@app.post("/api/try-on")
async def try_on(
    x_token: str = Header(..., alias="X-Token"),
    person_image: UploadFile = File(...),
    product_image: UploadFile = File(...),
):
    """
    Perform virtual try-on

    Multipart form data:
    - **person_image**: Person image (webp/jpeg/png)
    - **product_image**: Product image (webp/jpeg/png)
    """
    # Extract and verify token (supports "token" or "Bearer token")
    token = extract_token(x_token)
    if token != settings.API_TOKEN:
        logger.warning(f"Unauthorized request with token: {token[:10]}...")
        raise HTTPException(status_code=401, detail="Unauthorized")

    logger.info("Processing try-on request")

    try:
        start_time = time.time()
        person_bytes = await read_and_validate_image(person_image, "person_image")
        product_bytes = await read_and_validate_image(product_image, "product_image")

        result = await virtual_try_on(
            bytes_to_base64(person_bytes), bytes_to_base64(product_bytes)
        )
        process_time = time.time() - start_time

        logger.info(f"Try-on completed in {process_time:.2f}s")

        return {
            "image_base64": result,
            "processing_time_seconds": round(process_time, 2),
            "model": settings.AI_MODEL,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error during try-on")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    finally:
        await person_image.close()
        await product_image.close()
