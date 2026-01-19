"""Pydantic models for API requests and responses"""
from datetime import datetime
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class IndexRequest(BaseModel):
    """Request to index a directory"""
    directory: str = Field(..., description="Path to directory containing images")
    recursive: bool = Field(default=True, description="Recursively scan subdirectories")
    force_reindex: bool = Field(default=False, description="Re-index already indexed images")


class IndexProgress(BaseModel):
    """Indexing progress update"""
    status: str = Field(..., description="Status: 'processing', 'completed', 'error'")
    current: int = Field(..., description="Current image number")
    total: int = Field(..., description="Total images to process")
    current_file: Optional[str] = Field(None, description="Current file being processed")
    message: Optional[str] = Field(None, description="Status message")
    speed: Optional[float] = Field(None, description="Images per second")


class SearchRequest(BaseModel):
    """Search query request"""
    query: str = Field(..., description="Search query text")
    limit: int = Field(default=50, ge=1, le=200, description="Maximum results to return")
    offset: int = Field(default=0, ge=0, description="Offset for pagination")
    search_ocr: bool = Field(default=True, description="Include OCR text search")


class ImageMetadata(BaseModel):
    """Image metadata"""
    id: str
    filename: str
    filepath: str
    size: int
    width: Optional[int] = None
    height: Optional[int] = None
    created_at: datetime
    indexed_at: datetime
    ocr_text: Optional[str] = None
    thumbnail_path: Optional[str] = None


class SearchResult(BaseModel):
    """Single search result"""
    image: ImageMetadata
    score: float = Field(..., description="Similarity score (0-1)")
    match_type: str = Field(..., description="Match type: 'visual', 'ocr', or 'hybrid'")


class SearchResponse(BaseModel):
    """Search results response"""
    query: str
    results: list[SearchResult]
    total: int
    offset: int
    limit: int
    search_time_ms: float


class Stats(BaseModel):
    """System statistics"""
    total_images: int
    indexed_images: int
    total_size_bytes: int
    last_indexed: Optional[datetime] = None
    index_directories: list[str]
    embedding_dimension: int
    vector_count: int


class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    detail: Optional[str] = None
