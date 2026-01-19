"""FastAPI main application"""
import asyncio
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .config import settings
from .schemas import (
    IndexRequest, IndexProgress, SearchRequest, SearchResponse,
    Stats, ErrorResponse
)
from .database import db
from .embeddings import embedding_model
from .vector_db import vector_db
from .indexer import indexer
from .search import search_engine
from .migrations import run_migrations_async


# WebSocket connections for progress updates
active_connections: list[WebSocket] = []


async def init_database():
    """Initialize database with migrations"""
    try:
        # Run migrations automatically
        success = await run_migrations_async(db.engine)
        
        if not success:
            print("⚠ Warning: Migration failed, but continuing...")
            print("You may need to run migrations manually:")
            print("  python -m app.cli migrate")
        
    except Exception as e:
        print(f"⚠ Warning: Could not apply migrations: {e}")
        print("Please ensure:")
        print(f"  1. MySQL database '{settings.MYSQL_DATABASE}' exists")
        print(f"  2. User '{settings.MYSQL_USER}' has proper permissions")
        print("  3. Run: python -m app.cli migrate")
        raise


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    print("=" * 60)
    print("Starting Semantic Image Search...")
    print("=" * 60)
    
    # Connect to database
    await db.connect()
    print("✓ MySQL database connected")
    
    # Run database migrations automatically
    await init_database()
    
    # Connect to vector database
    vector_db.connect()
    print(f"✓ Qdrant connected: {settings.qdrant_url}")
    print(f"  Dashboard: {settings.qdrant_url}/dashboard")
    
    # Load CLIP model
    embedding_model.load()
    print("✓ CLIP model loaded")
    
    print("=" * 60)
    print(f"Application ready at http://{settings.HOST}:{settings.PORT}")
    print("=" * 60)
    
    yield
    
    # Shutdown
    print("Shutting down...")
    await db.close()
    print("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Semantic Image Search",
    description="Search your photos using natural language",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Helper function to broadcast progress updates
async def broadcast_progress(progress: IndexProgress):
    """Broadcast progress to all connected WebSocket clients"""
    for connection in active_connections[:]:
        try:
            await connection.send_json(progress.dict())
        except:
            active_connections.remove(connection)


# API Endpoints

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "1.0.0"}


@app.post("/api/index", response_model=IndexProgress)
async def start_indexing(request: IndexRequest, background_tasks: BackgroundTasks):
    """
    Start indexing a directory
    
    This endpoint starts the indexing process in the background.
    Use WebSocket /ws/progress to monitor progress.
    """
    if indexer.is_indexing:
        raise HTTPException(status_code=409, detail="Indexing already in progress")
    
    # Validate directory
    dir_path = Path(request.directory)
    if not dir_path.exists():
        raise HTTPException(status_code=404, detail="Directory not found")
    
    if not dir_path.is_dir():
        raise HTTPException(status_code=400, detail="Path is not a directory")
    
    # Start indexing in background
    async def index_task():
        await indexer.index_directory(
            directory=request.directory,
            recursive=request.recursive,
            force_reindex=request.force_reindex,
            progress_callback=lambda p: asyncio.create_task(broadcast_progress(p))
        )
    
    background_tasks.add_task(index_task)
    
    return IndexProgress(
        status="started",
        current=0,
        total=0,
        message="Indexing started"
    )


@app.get("/api/index/progress", response_model=Optional[IndexProgress])
async def get_indexing_progress():
    """Get current indexing progress"""
    return indexer.get_progress()


@app.post("/api/index/cancel")
async def cancel_indexing():
    """Cancel ongoing indexing"""
    if not indexer.is_indexing:
        raise HTTPException(status_code=400, detail="No indexing in progress")
    
    indexer.cancel_indexing()
    return {"status": "cancelled"}


@app.get("/api/search", response_model=SearchResponse)
async def search_images(
    q: str,
    limit: int = 50,
    offset: int = 0,
    search_ocr: bool = True
):
    """
    Search images by text query
    
    Args:
        q: Search query (natural language)
        limit: Maximum results to return (1-200)
        offset: Offset for pagination
        search_ocr: Include OCR text search
    """
    if not q or not q.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=400, detail="Limit must be between 1 and 200")
    
    try:
        results = await search_engine.search(
            query=q.strip(),
            limit=limit,
            offset=offset,
            search_ocr=search_ocr
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


@app.get("/api/stats", response_model=Stats)
async def get_stats():
    """Get system statistics"""
    try:
        db_stats = await db.get_stats()
        vector_count = vector_db.count()
        
        print(f"Stats - MySQL: {db_stats['total_images']} images, Qdrant: {vector_count} vectors")
        
        return Stats(
            total_images=db_stats["total_images"],
            indexed_images=db_stats["total_images"],
            total_size_bytes=db_stats["total_size_bytes"],
            last_indexed=db_stats["last_indexed"],
            index_directories=db_stats["index_directories"],
            embedding_dimension=settings.EMBEDDING_DIM,
            vector_count=vector_count
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting stats: {str(e)}")


@app.get("/api/image/{image_id}")
async def get_image(image_id: str):
    """Get full image by ID"""
    try:
        image_metadata = await db.get_image(image_id)
        if not image_metadata:
            raise HTTPException(status_code=404, detail="Image not found")
        
        image_path = Path(image_metadata.filepath)
        if not image_path.exists():
            raise HTTPException(status_code=404, detail="Image file not found on disk")
        
        return FileResponse(image_path)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@app.get("/api/thumbnail/{image_id}")
async def get_thumbnail(image_id: str):
    """Get thumbnail by image ID"""
    try:
        image_metadata = await db.get_image(image_id)
        if not image_metadata or not image_metadata.thumbnail_path:
            raise HTTPException(status_code=404, detail="Thumbnail not found")
        
        thumb_path = Path(image_metadata.thumbnail_path)
        if not thumb_path.exists():
            raise HTTPException(status_code=404, detail="Thumbnail file not found")
        
        return FileResponse(thumb_path)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@app.get("/api/metadata/{image_id}")
async def get_metadata(image_id: str):
    """Get image metadata by ID"""
    try:
        image_metadata = await db.get_image(image_id)
        if not image_metadata:
            raise HTTPException(status_code=404, detail="Image not found")
        
        return image_metadata
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@app.websocket("/ws/progress")
async def websocket_progress(websocket: WebSocket):
    """WebSocket endpoint for real-time indexing progress"""
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        # Send current progress immediately
        current_progress = indexer.get_progress()
        if current_progress:
            await websocket.send_json(current_progress.dict())
        
        # Keep connection alive
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        if websocket in active_connections:
            active_connections.remove(websocket)


# Serve frontend static files
frontend_path = Path(__file__).parent.parent.parent / "frontend"

if frontend_path.exists():
    @app.get("/", response_class=HTMLResponse)
    async def serve_frontend():
        """Serve frontend HTML"""
        index_path = frontend_path / "index.html"
        if index_path.exists():
            return HTMLResponse(content=index_path.read_text(), status_code=200)
        return HTMLResponse(content="<h1>Frontend not found</h1>", status_code=404)
    
    @app.get("/{file_path:path}")
    async def serve_static(file_path: str):
        """Serve static files (CSS, JS)"""
        file = frontend_path / file_path
        if file.exists() and file.is_file():
            return FileResponse(file)
        
        # If file not found, serve index.html (for SPA routing)
        index_path = frontend_path / "index.html"
        if index_path.exists():
            return HTMLResponse(content=index_path.read_text(), status_code=200)
        
        raise HTTPException(status_code=404, detail="File not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
