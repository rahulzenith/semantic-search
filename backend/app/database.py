"""SQLAlchemy database operations for MySQL"""
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from sqlalchemy import select, func
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from .config import settings
from .schemas import ImageMetadata
from .models import Base, ImageModel


class Database:
    """MySQL database manager using SQLAlchemy"""
    
    def __init__(self):
        self.engine = None
        self.async_session = None
    
    async def connect(self):
        """Connect to MySQL database and create tables"""
        print(f"Connecting to MySQL at {settings.MYSQL_HOST}:{settings.MYSQL_PORT}")
        
        # First, ensure database exists
        await self._ensure_database_exists()
        
        # Create async engine for the application database
        self.engine = create_async_engine(
            settings.database_url,
            echo=False,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20
        )
        
        # Create session factory
        self.async_session = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        print("✓ MySQL database connected")
    
    async def _ensure_database_exists(self):
        """Create database if it doesn't exist"""
        # Connect without specifying database
        base_url = f"mysql+aiomysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}"
        
        temp_engine = create_async_engine(base_url, echo=False)
        
        try:
            async with temp_engine.connect() as conn:
                # Check if database exists
                result = await conn.execute(
                    sa.text(f"SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = '{settings.MYSQL_DATABASE}'")
                )
                exists = result.fetchone() is not None
                
                if not exists:
                    print(f"Creating database: {settings.MYSQL_DATABASE}")
                    # Create database
                    await conn.execute(sa.text(f"CREATE DATABASE {settings.MYSQL_DATABASE}"))
                    await conn.commit()
                    print(f"✓ Database '{settings.MYSQL_DATABASE}' created")
                else:
                    print(f"✓ Database '{settings.MYSQL_DATABASE}' exists")
        finally:
            await temp_engine.dispose()
    
    async def close(self):
        """Close database connection"""
        if self.engine:
            await self.engine.dispose()
            print("Database connection closed")
    
    def get_session(self) -> AsyncSession:
        """Get a new database session"""
        return self.async_session()
    
    @staticmethod
    def compute_file_hash(filepath: Path) -> str:
        """Compute SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    async def image_exists(self, filepath: str) -> bool:
        """Check if image is already indexed"""
        async with self.get_session() as session:
            result = await session.execute(
                select(func.count(ImageModel.id)).where(ImageModel.filepath == str(filepath))
            )
            count = result.scalar()
            return count > 0
    
    async def insert_image(
        self,
        image_id: str,
        filepath: Path,
        size: int,
        width: Optional[int] = None,
        height: Optional[int] = None,
        ocr_text: Optional[str] = None,
        thumbnail_path: Optional[str] = None,
    ) -> None:
        """Insert or update image metadata"""
        file_hash = self.compute_file_hash(filepath)
        created_at = datetime.fromtimestamp(filepath.stat().st_ctime)
        indexed_at = datetime.now()
        
        async with self.get_session() as session:
            # Check if image already exists
            result = await session.execute(
                select(ImageModel).where(ImageModel.filepath == str(filepath))
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing
                existing.filename = filepath.name
                existing.file_hash = file_hash
                existing.size = size
                existing.width = width
                existing.height = height
                existing.indexed_at = indexed_at
                existing.ocr_text = ocr_text
                existing.thumbnail_path = thumbnail_path
            else:
                # Insert new
                image = ImageModel(
                    id=image_id,
                    filename=filepath.name,
                    filepath=str(filepath),
                    file_hash=file_hash,
                    size=size,
                    width=width,
                    height=height,
                    created_at=created_at,
                    indexed_at=indexed_at,
                    ocr_text=ocr_text,
                    thumbnail_path=thumbnail_path
                )
                session.add(image)
            
            await session.commit()
    
    async def get_image(self, image_id: str) -> Optional[ImageMetadata]:
        """Get image metadata by ID"""
        async with self.get_session() as session:
            result = await session.execute(
                select(ImageModel).where(ImageModel.id == image_id)
            )
            image = result.scalar_one_or_none()
            
            if image:
                return ImageMetadata(
                    id=image.id,
                    filename=image.filename,
                    filepath=image.filepath,
                    size=image.size,
                    width=image.width,
                    height=image.height,
                    created_at=image.created_at,
                    indexed_at=image.indexed_at,
                    ocr_text=image.ocr_text,
                    thumbnail_path=image.thumbnail_path
                )
            return None
    
    async def get_images_by_ids(self, image_ids: List[str]) -> List[ImageMetadata]:
        """Get multiple images by IDs"""
        if not image_ids:
            return []
        
        async with self.get_session() as session:
            result = await session.execute(
                select(ImageModel).where(ImageModel.id.in_(image_ids))
            )
            images = result.scalars().all()
            
            return [
                ImageMetadata(
                    id=img.id,
                    filename=img.filename,
                    filepath=img.filepath,
                    size=img.size,
                    width=img.width,
                    height=img.height,
                    created_at=img.created_at,
                    indexed_at=img.indexed_at,
                    ocr_text=img.ocr_text,
                    thumbnail_path=img.thumbnail_path
                )
                for img in images
            ]
    
    async def search_ocr_text(self, query: str, limit: int = 50) -> List[str]:
        """Full-text search in OCR data, returns image IDs"""
        async with self.get_session() as session:
            # Simple LIKE search (can be improved with MySQL full-text search)
            search_pattern = f"%{query}%"
            result = await session.execute(
                select(ImageModel.id)
                .where(ImageModel.ocr_text.ilike(search_pattern))
                .limit(limit)
            )
            image_ids = result.scalars().all()
            return list(image_ids)
    
    async def get_stats(self) -> dict:
        """Get database statistics"""
        async with self.get_session() as session:
            # Get counts and totals
            result = await session.execute(
                select(
                    func.count(ImageModel.id).label('total'),
                    func.sum(ImageModel.size).label('total_size'),
                    func.max(ImageModel.indexed_at).label('last_indexed')
                )
            )
            row = result.one()
            
            # Get unique directories
            result = await session.execute(
                select(ImageModel.filepath)
            )
            filepaths = result.scalars().all()
            directories = list(set(str(Path(fp).parent) for fp in filepaths))
            
            return {
                "total_images": row.total or 0,
                "total_size_bytes": row.total_size or 0,
                "last_indexed": row.last_indexed,
                "index_directories": directories
            }
    
    async def delete_image(self, image_id: str) -> None:
        """Delete image from database"""
        async with self.get_session() as session:
            result = await session.execute(
                select(ImageModel).where(ImageModel.id == image_id)
            )
            image = result.scalar_one_or_none()
            if image:
                await session.delete(image)
                await session.commit()
    
    async def clear_all(self) -> None:
        """Clear all images from database"""
        async with self.get_session() as session:
            await session.execute(ImageModel.__table__.delete())
            await session.commit()


# Global database instance
db = Database()
