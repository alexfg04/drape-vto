from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # API Configuration
    API_TOKEN: str

    # Google Cloud / Vertex AI Configuration
    GOOGLE_CLOUD_PROJECT: str
    GOOGLE_CLOUD_LOCATION: str = "us-central1"
    GOOGLE_GENAI_USE_VERTEXAI: bool = True

    # Application
    APP_NAME: str = "Virtual Try-On API"
    DEBUG: bool = False

    # Image Validation
    MAX_IMAGE_SIZE_MB: int = 5
    ALLOWED_IMAGE_FORMATS: list[str] = ["PNG", "JPEG", "JPG", "WEBP"]

    # AI Configuration
    AI_MODEL: str = "virtual-try-on-001"
    AI_TIMEOUT_SECONDS: int = 30

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
