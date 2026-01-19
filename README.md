# Semantic Image Search

A local semantic image search system that lets you search through your photos using natural language queries. Built with CLIP embeddings, OCR support, and a simple web interface.

## ✨ Features

- 🔍 **Semantic Search**: Search images using natural language ("sunset on beach", "cat sleeping")
- 📝 **OCR Support**: Search text visible in screenshots and images
- ⚡ **Fast**: Vector similarity search with Qdrant
- 🎨 **Simple UI**: Clean web interface, no build tools required
- 🔒 **Private**: Everything runs locally, no cloud services
- 🗄️ **Persistent Storage**: MySQL + Qdrant for reliable data storage
- 🔄 **Database Migrations**: Alembic for schema management

## 🏗️ Architecture

```
┌─────────────────┐
│   Web Browser   │ ← http://localhost:8000
└────────┬────────┘
         │
    ┌────▼─────┐
    │ FastAPI  │ :8000
    │ Backend  │
    └────┬─────┘
         │
    ┌────┼─────────────┐
    │    │             │
┌───▼──┐ ┌───▼───┐ ┌──▼──────┐
│MySQL │ │Qdrant │ │  CLIP   │
│:3306 │ │:6333  │ │  Model  │
└──────┘ └───────┘ └─────────┘
```

## 🛠️ Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy
- **AI/ML**: CLIP (OpenAI), EasyOCR
- **Databases**: 
  - MySQL (metadata storage)
  - Qdrant (vector database with web dashboard)
- **Frontend**: HTML, CSS, JavaScript (Vanilla)
- **Migrations**: Alembic
- **Single Server**: Everything accessible from `localhost:8000`

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- MySQL (locally installed)
- Qdrant (locally installed)

### 1. Install Services

```bash
# macOS
brew install mysql qdrant
brew services start mysql
brew services start qdrant

# Linux
sudo apt install mysql-server
# Download Qdrant binary from GitHub releases
```

### 2. Create Database

```bash
mysql -u root -p
CREATE DATABASE semantic_search;
CREATE USER 'semantic_user'@'localhost' IDENTIFIED BY 'semantic_password';
GRANT ALL PRIVILEGES ON semantic_search.* TO 'semantic_user'@'localhost';
EXIT;
```

### 3. Install Python Dependencies

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure Environment

Create `backend/.env`:

```env
MYSQL_HOST=localhost
MYSQL_USER=semantic_user
MYSQL_PASSWORD=semantic_password
MYSQL_DATABASE=semantic_search

QDRANT_HOST=localhost
QDRANT_PORT=6333
```

### 5. Initialize Database

```bash
cd backend
python -m app.cli init
```

This automatically:
- Creates migration files
- Creates database tables
- Sets up schema

### 6. Run Application

```bash
python -m uvicorn app.main:app --reload
```

Migrations apply automatically on startup!

### 7. Access

Open your browser to: **http://localhost:8000**

- **Application**: http://localhost:8000
- **Qdrant Dashboard**: http://localhost:6333/dashboard

## 📖 Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Get running in 5 minutes
- **[SETUP.md](SETUP.md)** - Complete installation guide with troubleshooting

## 📚 How It Works

1. **Index Photos**: Click "Index Photos" and select your directory
2. **AI Processing**: 
   - CLIP generates 512-dimensional visual embeddings
   - EasyOCR extracts text from screenshots
   - Thumbnails generated for fast loading
3. **Search**: Type natural language queries
4. **Results**: View matching images instantly with similarity scores

## 🔧 Database Migrations

```bash
# Create migration after model changes
python -m app.cli makemigrations "description"

# Apply migrations
python -m app.cli migrate

# View migration history
python -m app.cli history

# Show current version
python -m app.cli current
```

See [SETUP.md](SETUP.md#database-migrations) for detailed migration guide.

## 📊 Performance

- **Indexing**: 
  - CPU: ~2-3 images/second
  - GPU: ~10-15 images/second
- **Search**: <100ms response time
- **Storage**: ~2KB per image (embeddings + metadata)
- **Scalability**: Tested with 50,000+ images

## 🗂️ Project Structure

```
semantic-image-search/
├── backend/
│   ├── app/
│   │   ├── models/          # SQLAlchemy models
│   │   │   ├── base.py
│   │   │   ├── image.py
│   │   │   └── __init__.py
│   │   ├── main.py          # FastAPI app
│   │   ├── schemas.py       # Pydantic schemas
│   │   ├── database.py      # Database operations
│   │   ├── embeddings.py    # CLIP embeddings
│   │   ├── ocr.py           # OCR processing
│   │   ├── vector_db.py     # Qdrant integration
│   │   ├── indexer.py       # Indexing service
│   │   ├── search.py        # Search logic
│   │   ├── config.py        # Configuration
│   │   └── cli.py           # Migration CLI
│   ├── alembic/             # Database migrations
│   ├── requirements.txt
│   └── alembic.ini
├── frontend/
│   ├── index.html
│   ├── app.js
│   └── styles.css
├── data/                    # Auto-created
│   └── thumbnails/
├── README.md
└── SETUP.md                 # Detailed setup guide
```

## 🎯 Use Cases

- **Personal Photo Library**: Search your photos by content
- **Screenshot Management**: Find screenshots by visible text
- **Design Assets**: Search design files by visual similarity
- **Document Archive**: Find documents by OCR text
- **Meme Collection**: Search memes by content and text

## 🔍 Example Queries

- "sunset on beach"
- "cat sleeping on couch"
- "birthday party with cake"
- "error message" (searches OCR text)
- "code screenshot"
- "mountain landscape"

## 🌐 API Endpoints

- `POST /api/index` - Start indexing
- `GET /api/search?q=query` - Search images
- `GET /api/stats` - System statistics
- `GET /api/image/{id}` - Get full image
- `GET /api/thumbnail/{id}` - Get thumbnail
- `WS /ws/progress` - Real-time indexing progress

## 🤝 Contributing

Contributions welcome! Feel free to open issues or submit pull requests.

## 📄 License

MIT License - Free and open source

## 🙏 Credits

Built with:
- [CLIP](https://github.com/openai/CLIP) by OpenAI
- [Qdrant](https://qdrant.tech/) vector database
- [EasyOCR](https://github.com/JaidedAI/EasyOCR)
- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
