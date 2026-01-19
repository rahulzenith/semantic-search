"""Qdrant vector database integration"""
import numpy as np
from typing import List, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, SearchParams
from .config import settings


class VectorDatabase:
    """Qdrant vector database manager"""
    
    def __init__(self):
        self.client: Optional[QdrantClient] = None
        self.collection_created = False
        self.collection_name = settings.QDRANT_COLLECTION
    
    def connect(self):
        """Connect to Qdrant server"""
        if self.client is None:
            print(f"Connecting to Qdrant server at: {settings.qdrant_url}")
            self.client = QdrantClient(
                url=settings.qdrant_url,
                timeout=60
            )
            self._ensure_collection()
            print(f"Qdrant connected successfully. Dashboard: {settings.qdrant_url}/dashboard")
    
    def _ensure_collection(self):
        """Ensure collection exists with correct schema"""
        if self.collection_created:
            return
        
        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if self.collection_name not in collection_names:
            print(f"Creating collection: {self.collection_name}")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=settings.EMBEDDING_DIM,
                    distance=Distance.COSINE
                )
            )
            print(f"Collection created. View in dashboard: {settings.qdrant_url}/dashboard#/collections/{self.collection_name}")
        else:
            print(f"Collection {self.collection_name} already exists")
        
        self.collection_created = True
    
    def insert_embedding(self, image_id: str, embedding: np.ndarray, metadata: dict = None):
        """
        Insert single embedding
        
        Args:
            image_id: Unique image identifier
            embedding: Embedding vector (512-dim)
            metadata: Optional metadata dictionary
        """
        if self.client is None:
            self.connect()
        
        point = PointStruct(
            id=image_id,
            vector=embedding.tolist(),
            payload=metadata or {}
        )
        
        self.client.upsert(
            collection_name=self.collection_name,
            points=[point]
        )
    
    def insert_embeddings_batch(self, image_ids: List[str], embeddings: np.ndarray, metadatas: List[dict] = None):
        """
        Insert multiple embeddings in batch
        
        Args:
            image_ids: List of unique image identifiers
            embeddings: Array of embedding vectors (N x 512)
            metadatas: Optional list of metadata dictionaries
        """
        if self.client is None:
            self.connect()
        
        if metadatas is None:
            metadatas = [{}] * len(image_ids)
        
        points = [
            PointStruct(
                id=img_id,
                vector=emb.tolist(),
                payload=meta
            )
            for img_id, emb, meta in zip(image_ids, embeddings, metadatas)
        ]
        
        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )
    
    def search(
        self,
        query_embedding: np.ndarray,
        limit: int = 50,
        score_threshold: Optional[float] = None
    ) -> List[tuple[str, float]]:
        """
        Search for similar embeddings
        
        Args:
            query_embedding: Query embedding vector (512-dim)
            limit: Maximum number of results
            score_threshold: Minimum similarity score (0-1)
            
        Returns:
            List of (image_id, score) tuples
        """
        if self.client is None:
            self.connect()
        
        query_vector = query_embedding.tolist()
        threshold = score_threshold or settings.SIMILARITY_THRESHOLD
        
        # Try different API versions
        try:
            # Try newer API (v1.8+) - query_points
            if hasattr(self.client, 'query_points'):
                from qdrant_client.models import Query
                results = self.client.query_points(
                    collection_name=self.collection_name,
                    query=query_vector,
                    limit=limit,
                    score_threshold=threshold
                ).points
                return [(result.id, result.score) for result in results]
        except Exception as e:
            print(f"query_points failed: {e}")
        
        try:
            # Try standard API (v1.7) - search
            if hasattr(self.client, 'search'):
                results = self.client.search(
                    collection_name=self.collection_name,
                    query_vector=query_vector,
                    limit=limit,
                    score_threshold=threshold
                )
                return [(result.id, result.score) for result in results]
        except Exception as e:
            print(f"search failed: {e}")
        
        # If all fail, show available methods
        available_methods = [m for m in dir(self.client) if not m.startswith('_')]
        raise Exception(
            f"No compatible search method found in Qdrant client.\n"
            f"Available methods: {available_methods}\n"
            f"Please check qdrant-client version: pip show qdrant-client"
        )
    
    def get_embedding(self, image_id: str) -> Optional[np.ndarray]:
        """Get embedding by image ID"""
        if self.client is None:
            self.connect()
        
        try:
            result = self.client.retrieve(
                collection_name=self.collection_name,
                ids=[image_id],
                with_vectors=True
            )
            if result:
                return np.array(result[0].vector)
        except:
            pass
        return None
    
    def delete_embedding(self, image_id: str):
        """Delete embedding by image ID"""
        if self.client is None:
            self.connect()
        
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=[image_id]
        )
    
    def count(self) -> int:
        """Get total number of vectors"""
        if self.client is None:
            self.connect()
        
        info = self.client.get_collection(self.collection_name)
        return info.points_count
    
    def clear_all(self):
        """Delete all embeddings"""
        if self.client is None:
            self.connect()
        
        try:
            self.client.delete_collection(self.collection_name)
            self.collection_created = False
            self._ensure_collection()
        except:
            pass


# Global vector database instance
vector_db = VectorDatabase()
