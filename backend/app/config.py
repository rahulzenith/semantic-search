"""Application configuration"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Paths
    DATA_DIR: Path = Path("../data")
    THUMBNAILS_PATH: Path = Path("../data/thumbnails")
    
    # MySQL Database
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = ""
    MYSQL_DATABASE: str = "semantic_search"
    
    # Qdrant Vector Database
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION: str = "images"
    
    # CLIP Model
    CLIP_MODEL: str = "clip-ViT-B-32"
    EMBEDDING_DIM: int = 512
    
    # OCR
    OCR_LANGUAGES: list[str] = ["en"]
    OCR_GPU: bool = False
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    
    # Indexing
    BATCH_SIZE: int = 32
    THUMBNAIL_SIZE: int = 400
    MAX_IMAGE_SIZE: int = 10 * 1024 * 1024  # 10MB
    
    # Search
    TOP_K: int = 50
    SIMILARITY_THRESHOLD: float = 0.2
    
    # Supported image formats
    SUPPORTED_FORMATS: tuple = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic", ".heif")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    @property
    def database_url(self) -> str:
        """MySQL connection URL"""
        return f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
    
    @property
    def qdrant_url(self) -> str:
        """Qdrant server URL"""
        return f"http://{self.QDRANT_HOST}:{self.QDRANT_PORT}"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure paths are absolute
        if not self.DATA_DIR.is_absolute():
            self.DATA_DIR = (Path(__file__).parent.parent / self.DATA_DIR).resolve()
        if not self.THUMBNAILS_PATH.is_absolute():
            self.THUMBNAILS_PATH = (Path(__file__).parent.parent / self.THUMBNAILS_PATH).resolve()
        
        # Create directories
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.THUMBNAILS_PATH.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()
