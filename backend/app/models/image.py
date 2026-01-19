"""Image model for SQLAlchemy"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text, BigInteger, Index

from .base import Base


class ImageModel(Base):
    """SQLAlchemy model for images table"""
    __tablename__ = "images"
    
    id = Column(String(32), primary_key=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(1024), unique=True, nullable=False, index=True)
    file_hash = Column(String(64), nullable=False, index=True)
    size = Column(BigInteger, nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False)
    indexed_at = Column(DateTime, nullable=False, default=datetime.now)
    ocr_text = Column(Text, nullable=True)
    thumbnail_path = Column(String(1024), nullable=True)
    
    # Add indices for faster searches
    # Note: filepath uses prefix index (255 chars) due to MySQL key length limit
    __table_args__ = (
        Index('idx_file_hash', 'file_hash'),
        Index('idx_indexed_at', 'indexed_at'),
    )
    
    def __repr__(self):
        return f"<ImageModel(id={self.id}, filename={self.filename})>"
