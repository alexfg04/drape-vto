import base64
import io
from PIL import Image
from pydantic import BaseModel, field_validator
from app.config import get_settings


settings = get_settings()


class TryOnRequest(BaseModel):
    person_image_base64: str
    product_image_base64: str

    @field_validator("person_image_base64")
    @classmethod
    def validate_person_image(cls, v: str) -> str:
        return cls._validate_image(v, "person_image")

    @field_validator("product_image_base64")
    @classmethod
    def validate_product_image(cls, v: str) -> str:
        if not v:
            raise ValueError("Product image is required")
        return cls._validate_image(v, "product_image")

    @staticmethod
    def _validate_image(b64_string: str, field_name: str) -> str:
        try:
            # Check if valid base64
            image_data = base64.b64decode(b64_string)

            # Check file size
            size_mb = len(image_data) / (1024 * 1024)
            if size_mb > settings.MAX_IMAGE_SIZE_MB:
                raise ValueError(
                    f"{field_name}: Image size ({size_mb:.2f}MB) exceeds "
                    f"maximum allowed ({settings.MAX_IMAGE_SIZE_MB}MB)"
                )

            # Check image format
            img = Image.open(io.BytesIO(image_data))
            if img.format not in settings.ALLOWED_IMAGE_FORMATS:
                raise ValueError(
                    f"{field_name}: Invalid format '{img.format}'. "
                    f"Allowed: {', '.join(settings.ALLOWED_IMAGE_FORMATS)}"
                )

            return b64_string

        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f"{field_name}: Invalid image data - {str(e)}")
