import asyncio
import base64
import logging
import os
from io import BytesIO

from google import genai
from google.genai.types import Image as GenaiImage
from google.genai.types import ProductImage, RecontextImageSource
from PIL import Image

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Configure Vertex AI
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = str(
    settings.GOOGLE_GENAI_USE_VERTEXAI
).lower()

client = genai.Client(
    vertexai=True,
    project=settings.GOOGLE_CLOUD_PROJECT,
    location=settings.GOOGLE_CLOUD_LOCATION,
)


class AIError(Exception):
    """Custom exception for AI service errors"""

    pass


class ImageProcessingError(Exception):
    """Custom exception for image processing errors"""

    pass


def base64_to_pil_image(b64: str) -> Image.Image:
    try:
        return Image.open(BytesIO(base64.b64decode(b64))).convert("RGBA")
    except Exception as e:
        logger.error(f"Failed to decode base64 image: {e}")
        raise ImageProcessingError(f"Invalid image data: {str(e)}")


def pil_to_genai_image(img: Image.Image) -> GenaiImage:
    """Convert a PIL Image to a google.genai.types.Image."""
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return GenaiImage(image_bytes=buffer.getvalue())


def genai_image_to_base64(img: GenaiImage) -> str:
    """Convert a google.genai.types.Image to a base64-encoded PNG string."""
    try:
        if img.image_bytes is None:
            raise ImageProcessingError("Result image has no image bytes")
        return base64.b64encode(img.image_bytes).decode()
    except ImageProcessingError:
        raise
    except Exception as e:
        logger.error(f"Failed to encode image to base64: {e}")
        raise ImageProcessingError(f"Failed to process result image: {str(e)}")


def base64_to_genai_image(b64: str) -> GenaiImage:
    """Decode a base64 string and return a google.genai.types.Image."""
    pil_img = base64_to_pil_image(b64)
    return pil_to_genai_image(pil_img)


async def virtual_try_on(person_b64: str, product_b64: str) -> str:
    """
    Async wrapper for virtual try-on AI service using Vertex AI
    """
    try:
        # Run CPU-bound operations in thread pool
        loop = asyncio.get_event_loop()

        person_img: GenaiImage = await loop.run_in_executor(
            None, base64_to_genai_image, person_b64
        )

        product_img = await loop.run_in_executor(
            None,
            lambda: ProductImage(product_image=base64_to_genai_image(product_b64)),
        )

        # Call AI service with timeout
        result = await asyncio.wait_for(
            loop.run_in_executor(
                None,
                lambda: client.models.recontext_image(
                    model=settings.AI_MODEL,
                    source=RecontextImageSource(
                        person_image=person_img,
                        product_images=[product_img],
                    ),
                ),
            ),
            timeout=settings.AI_TIMEOUT_SECONDS,
        )

        if not result.generated_images:
            raise AIError("AI service returned no generated images")

        output_img = result.generated_images[0].image
        if output_img is None:
            raise AIError("AI service returned a generated image with no data")

        return await loop.run_in_executor(None, genai_image_to_base64, output_img)

    except asyncio.TimeoutError:
        logger.error(f"AI service timeout after {settings.AI_TIMEOUT_SECONDS}s")
        raise AIError(
            f"AI service timeout. Max allowed: {settings.AI_TIMEOUT_SECONDS}s"
        )
    except Exception as e:
        logger.error(f"AI service error: {e}")
        if isinstance(e, (AIError, ImageProcessingError)):
            raise
        raise AIError(f"AI service failed: {str(e)}")
