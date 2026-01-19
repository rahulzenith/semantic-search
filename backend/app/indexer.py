"""Image indexing service with progress tracking"""
import asyncio
import time
import uuid
import numpy as np
from pathlib import Path
from typing import List, Optional, Callable
from PIL import Image
from .config import settings
from .database import db
from .embeddings import embedding_model
from .ocr import ocr_engine
from .vector_db import vector_db
from .schemas import IndexProgress


class Indexer:
    """Image indexing service"""
    
    def __init__(self):
        self.is_indexing = False
        self.current_progress: Optional[IndexProgress] = None
        self.cancel_requested = False
    
    def find_images(self, directory: Path, recursive: bool = True) -> List[Path]:
        """
        Find all supported images in directory
        
        Args:
            directory: Directory to scan
            recursive: Whether to scan subdirectories
            
        Returns:
            List of image file paths
        """
        images = []
        
        if recursive:
            pattern = "**/*"
        else:
            pattern = "*"
        
        for ext in settings.SUPPORTED_FORMATS:
            images.extend(directory.glob(f"{pattern}{ext}"))
            images.extend(directory.glob(f"{pattern}{ext.upper()}"))
        
        # Remove duplicates and sort
        images = sorted(set(images))
        
        return images
    
    def create_thumbnail(self, image_path: Path) -> Optional[Path]:
        """
        Create thumbnail for image
        
        Args:
            image_path: Original image path
            
        Returns:
            Path to thumbnail or None
        """
        try:
            # Generate thumbnail filename
            thumb_filename = f"{uuid.uuid4().hex}.jpg"
            thumb_path = settings.THUMBNAILS_PATH / thumb_filename
            
            # Open and resize image
            image = Image.open(image_path)
            image.thumbnail((settings.THUMBNAIL_SIZE, settings.THUMBNAIL_SIZE), Image.Resampling.LANCZOS)
            
            # Convert to RGB if necessary (for PNG with transparency, etc.)
            if image.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
                image = background
            elif image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Save thumbnail
            image.save(thumb_path, 'JPEG', quality=85, optimize=True)
            
            return thumb_path
        except Exception as e:
            print(f"Error creating thumbnail for {image_path}: {e}")
            return None
    
    async def index_single_image(
        self,
        image_path: Path,
        force_reindex: bool = False
    ) -> bool:
        """
        Index a single image
        
        Args:
            image_path: Path to image file
            force_reindex: Re-index even if already indexed
            
        Returns:
            True if indexed successfully
        """
        try:
            # Check if already indexed
            if not force_reindex and await db.image_exists(str(image_path)):
                return False
            
            # Generate unique ID
            image_id = uuid.uuid4().hex
            
            # Get image size and dimensions
            size = image_path.stat().st_size
            with Image.open(image_path) as img:
                width, height = img.size
            
            # Generate embedding
            embedding = embedding_model.encode_image(image_path)
            print(f"Generated embedding for {image_path.name}: shape={embedding.shape}, norm={np.linalg.norm(embedding):.4f}")
            
            # Extract OCR text (run in thread pool to avoid blocking)
            loop = asyncio.get_event_loop()
            ocr_text = await loop.run_in_executor(None, ocr_engine.extract_text, image_path)
            
            # Create thumbnail
            thumbnail_path = await loop.run_in_executor(None, self.create_thumbnail, image_path)
            
            # Store in vector database
            try:
                vector_db.insert_embedding(image_id, embedding)
                print(f"✓ Stored embedding in Qdrant: {image_id}")
            except Exception as e:
                print(f"✗ Failed to store embedding: {e}")
            
            # Store in SQLite
            await db.insert_image(
                image_id=image_id,
                filepath=image_path,
                size=size,
                width=width,
                height=height,
                ocr_text=ocr_text,
                thumbnail_path=str(thumbnail_path) if thumbnail_path else None
            )
            
            return True
        except Exception as e:
            print(f"Error indexing {image_path}: {e}")
            return False
    
    async def index_directory(
        self,
        directory: str,
        recursive: bool = True,
        force_reindex: bool = False,
        progress_callback: Optional[Callable[[IndexProgress], None]] = None
    ) -> IndexProgress:
        """
        Index all images in directory
        
        Args:
            directory: Directory path
            recursive: Scan subdirectories
            force_reindex: Re-index existing images
            progress_callback: Optional callback for progress updates
            
        Returns:
            Final progress status
        """
        if self.is_indexing:
            raise RuntimeError("Indexing already in progress")
        
        self.is_indexing = True
        self.cancel_requested = False
        start_time = time.time()
        
        try:
            # Find all images
            dir_path = Path(directory)
            if not dir_path.exists():
                raise ValueError(f"Directory not found: {directory}")
            
            image_paths = self.find_images(dir_path, recursive)
            total = len(image_paths)
            
            if total == 0:
                self.current_progress = IndexProgress(
                    status="completed",
                    current=0,
                    total=0,
                    message="No images found in directory"
                )
                return self.current_progress
            
            # Index images
            indexed_count = 0
            skipped_count = 0
            
            for i, image_path in enumerate(image_paths):
                if self.cancel_requested:
                    self.current_progress = IndexProgress(
                        status="cancelled",
                        current=i,
                        total=total,
                        message="Indexing cancelled by user"
                    )
                    if progress_callback:
                        progress_callback(self.current_progress)
                    break
                
                # Update progress
                elapsed = time.time() - start_time
                speed = (i + 1) / elapsed if elapsed > 0 else 0
                
                self.current_progress = IndexProgress(
                    status="processing",
                    current=i + 1,
                    total=total,
                    current_file=image_path.name,
                    message=f"Processing {i+1}/{total}",
                    speed=speed
                )
                
                if progress_callback:
                    progress_callback(self.current_progress)
                
                # Index image
                success = await self.index_single_image(image_path, force_reindex)
                if success:
                    indexed_count += 1
                else:
                    skipped_count += 1
            
            # Final progress
            if not self.cancel_requested:
                elapsed = time.time() - start_time
                self.current_progress = IndexProgress(
                    status="completed",
                    current=total,
                    total=total,
                    message=f"Completed! Indexed {indexed_count}, skipped {skipped_count} in {elapsed:.1f}s",
                    speed=total / elapsed if elapsed > 0 else 0
                )
                if progress_callback:
                    progress_callback(self.current_progress)
            
            return self.current_progress
        
        except Exception as e:
            self.current_progress = IndexProgress(
                status="error",
                current=0,
                total=0,
                message=f"Error: {str(e)}"
            )
            if progress_callback:
                progress_callback(self.current_progress)
            raise
        finally:
            self.is_indexing = False
    
    def cancel_indexing(self):
        """Cancel ongoing indexing operation"""
        self.cancel_requested = True
    
    def get_progress(self) -> Optional[IndexProgress]:
        """Get current indexing progress"""
        return self.current_progress


# Global indexer instance
indexer = Indexer()
