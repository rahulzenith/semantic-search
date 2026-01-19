"""CLIP embeddings generation for images and text"""
import torch
import numpy as np
from PIL import Image
from pathlib import Path
from typing import List, Union
from sentence_transformers import SentenceTransformer
from .config import settings


class EmbeddingModel:
    """CLIP model wrapper for generating embeddings"""
    
    def __init__(self):
        self.model: Optional[SentenceTransformer] = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Using device: {self.device}")
    
    def load(self):
        """Load CLIP model"""
        if self.model is None:
            print(f"Loading CLIP model: {settings.CLIP_MODEL}")
            self.model = SentenceTransformer(settings.CLIP_MODEL, device=self.device)
            print(f"Model loaded successfully")
    
    def encode_image(self, image_path: Union[str, Path]) -> np.ndarray:
        """
        Generate embedding for a single image
        
        Args:
            image_path: Path to image file
            
        Returns:
            Normalized embedding vector (512-dim)
        """
        if self.model is None:
            self.load()
        
        try:
            # Load and preprocess image
            image = Image.open(image_path).convert("RGB")
            
            # Generate embedding
            embedding = self.model.encode(image, convert_to_numpy=True, normalize_embeddings=True)
            
            return embedding
        except Exception as e:
            print(f"Error encoding image {image_path}: {e}")
            raise
    
    def encode_images_batch(self, image_paths: List[Union[str, Path]]) -> np.ndarray:
        """
        Generate embeddings for multiple images in batch
        
        Args:
            image_paths: List of image file paths
            
        Returns:
            Array of normalized embeddings (N x 512)
        """
        if self.model is None:
            self.load()
        
        try:
            # Load images
            images = []
            valid_paths = []
            for path in image_paths:
                try:
                    image = Image.open(path).convert("RGB")
                    images.append(image)
                    valid_paths.append(path)
                except Exception as e:
                    print(f"Error loading image {path}: {e}")
            
            if not images:
                return np.array([])
            
            # Generate embeddings in batch
            embeddings = self.model.encode(
                images,
                batch_size=settings.BATCH_SIZE,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=True
            )
            
            return embeddings
        except Exception as e:
            print(f"Error encoding image batch: {e}")
            raise
    
    def encode_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for text query
        
        Args:
            text: Query text
            
        Returns:
            Normalized embedding vector (512-dim)
        """
        if self.model is None:
            self.load()
        
        try:
            embedding = self.model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
            return embedding
        except Exception as e:
            print(f"Error encoding text: {e}")
            raise
    
    def encode_texts_batch(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for multiple text queries
        
        Args:
            texts: List of query texts
            
        Returns:
            Array of normalized embeddings (N x 512)
        """
        if self.model is None:
            self.load()
        
        try:
            embeddings = self.model.encode(
                texts,
                batch_size=32,
                convert_to_numpy=True,
                normalize_embeddings=True
            )
            return embeddings
        except Exception as e:
            print(f"Error encoding text batch: {e}")
            raise
    
    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Compute cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Similarity score (0-1)
        """
        # Embeddings are already normalized, so dot product = cosine similarity
        similarity = np.dot(embedding1, embedding2)
        return float(similarity)


# Global embedding model instance
embedding_model = EmbeddingModel()
