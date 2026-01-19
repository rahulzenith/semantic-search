"""Search logic for combining vector similarity and OCR text search"""
import time
from typing import List
from .config import settings
from .database import db
from .embeddings import embedding_model
from .vector_db import vector_db
from .schemas import SearchResult, SearchResponse, ImageMetadata


class SearchEngine:
    """Search engine combining visual and text search"""
    
    def __init__(self):
        pass
    
    async def search(
        self,
        query: str,
        limit: int = 50,
        offset: int = 0,
        search_ocr: bool = True
    ) -> SearchResponse:
        """
        Search images using visual similarity and OCR text
        
        Args:
            query: Search query text
            limit: Maximum results to return
            offset: Offset for pagination
            search_ocr: Whether to include OCR text search
            
        Returns:
            SearchResponse with results
        """
        start_time = time.time()
        
        # Step 1: Visual search using CLIP
        try:
            print(f"Encoding query: '{query}'")
            query_embedding = embedding_model.encode_text(query)
            print(f"Query embedding shape: {query_embedding.shape}")
            
            print(f"Searching Qdrant for similar vectors...")
            visual_results = vector_db.search(
                query_embedding=query_embedding,
                limit=limit * 2,  # Get more results for merging
                score_threshold=settings.SIMILARITY_THRESHOLD
            )
            print(f"Visual search returned {len(visual_results)} results")
            if visual_results:
                print(f"Top result: {visual_results[0]}")
        except Exception as e:
            print(f"ERROR in visual search: {e}")
            visual_results = []
        
        # Step 2: OCR text search (if enabled)
        ocr_results = []
        if search_ocr:
            ocr_image_ids = await db.search_ocr_text(query, limit=limit)
            # Assign OCR results a fixed high score for ranking
            ocr_results = [(img_id, 0.9) for img_id in ocr_image_ids]
            print(f"OCR search returned {len(ocr_results)} results")
        
        # Step 3: Merge and rank results
        merged_results = self._merge_results(visual_results, ocr_results)
        print(f"Merged results: {len(merged_results)} total")
        if merged_results:
            print(f"Top 3 merged scores: {[(id[:8], score) for id, score, _ in merged_results[:3]]}")
        
        # Step 4: Apply pagination
        paginated_results = merged_results[offset:offset + limit]
        print(f"Paginated: {len(paginated_results)} results (offset={offset}, limit={limit})")
        
        # Step 5: Fetch metadata
        # Normalize IDs: Remove hyphens to match MySQL format
        image_ids = [img_id.replace('-', '') for img_id, _, _ in paginated_results]
        print(f"Fetching metadata for {len(image_ids)} image IDs")
        print(f"First 3 IDs to fetch (normalized): {image_ids[:3]}")  # Normalized IDs
        images_dict = {img.id: img for img in await db.get_images_by_ids(image_ids)}
        print(f"Got metadata for {len(images_dict)} images")
        if images_dict:
            print(f"First returned ID: {list(images_dict.keys())[0]}")
        
        # Step 6: Build search results
        search_results = []
        missing_metadata = []
        for img_id, score, match_type in paginated_results:
            # Normalize ID to match MySQL format (no hyphens)
            normalized_id = img_id.replace('-', '')
            if normalized_id in images_dict:
                search_results.append(SearchResult(
                    image=images_dict[normalized_id],
                    score=score,
                    match_type=match_type
                ))
            else:
                missing_metadata.append(img_id[:8])
        
        if missing_metadata:
            print(f"⚠ WARNING: Missing metadata for {len(missing_metadata)} images: {missing_metadata[:5]}")
            # Debug: Check what's actually in the database
            from .models import ImageModel
            from sqlalchemy import select, func
            async with db.get_session() as session:
                result = await session.execute(select(func.count()).select_from(ImageModel))
                total_in_db = result.scalar()
                print(f"DEBUG: Total images in MySQL: {total_in_db}")
                if total_in_db > 0:
                    result = await session.execute(select(ImageModel.id).limit(3))
                    sample_ids = [row[0] for row in result]
                    print(f"DEBUG: Sample MySQL IDs: {sample_ids}")
        
        print(f"Final response: {len(search_results)} results")
        
        # Calculate search time
        search_time_ms = (time.time() - start_time) * 1000
        
        return SearchResponse(
            query=query,
            results=search_results,
            total=len(merged_results),
            offset=offset,
            limit=limit,
            search_time_ms=search_time_ms
        )
    
    def _merge_results(
        self,
        visual_results: List[tuple[str, float]],
        ocr_results: List[tuple[str, float]]
    ) -> List[tuple[str, float, str]]:
        """
        Merge visual and OCR search results
        
        Args:
            visual_results: List of (image_id, score) from visual search
            ocr_results: List of (image_id, score) from OCR search
            
        Returns:
            List of (image_id, final_score, match_type) tuples, sorted by score
        """
        # Create dictionaries for easy lookup
        visual_dict = {img_id: score for img_id, score in visual_results}
        ocr_dict = {img_id: score for img_id, score in ocr_results}
        
        # Get all unique image IDs
        all_ids = set(visual_dict.keys()) | set(ocr_dict.keys())
        
        # Compute final scores and match types
        merged = []
        for img_id in all_ids:
            visual_score = visual_dict.get(img_id, 0)
            ocr_score = ocr_dict.get(img_id, 0)
            
            # Determine match type
            if visual_score > 0 and ocr_score > 0:
                match_type = "hybrid"
                # Boost hybrid matches
                final_score = max(visual_score, ocr_score) * 1.2
            elif ocr_score > 0:
                match_type = "ocr"
                final_score = ocr_score
            else:
                match_type = "visual"
                final_score = visual_score
            
            # Cap score at 1.0
            final_score = min(final_score, 1.0)
            
            merged.append((img_id, final_score, match_type))
        
        # Sort by score (descending)
        merged.sort(key=lambda x: x[1], reverse=True)
        
        return merged


# Global search engine instance
search_engine = SearchEngine()
