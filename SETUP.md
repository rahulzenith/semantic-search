# Semantic Image Search - Setup Guide

Complete guide to set up and run the Semantic Image Search system locally.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Install Dependencies](#install-dependencies)
3. [Configure Environment](#configure-environment)
4. [Database Setup](#database-setup)
5. [Run the Application](#run-the-application)
6. [Using the Application](#using-the-application)
7. [Database Migrations](#database-migrations)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

- **macOS** (tested), Linux, or Windows
- **Python 3.9+**
- At least 4GB RAM (8GB+ recommended)
- 2GB free disk space for models

### Install Homebrew (macOS)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

---

## Install Dependencies

### 1. Install MySQL

```bash
# macOS
brew install mysql

# Start MySQL service
brew services start mysql

# Secure installation (optional but recommended)
mysql_secure_installation
```

**For Linux:**
```bash
sudo apt update
sudo apt install mysql-server
sudo systemctl start mysql
sudo systemctl enable mysql
```

**For Windows:**
- Download from [MySQL Downloads](https://dev.mysql.com/downloads/installer/)
- Run the installer and follow instructions

### 2. Install Qdrant

```bash
# macOS
brew install qdrant

# Start Qdrant service
brew services start qdrant

# Access dashboard at: http://localhost:6333/dashboard
```

**For Linux:**
```bash
# Download binary
wget https://github.com/qdrant/qdrant/releases/download/v1.7.0/qdrant-x86_64-unknown-linux-gnu.tar.gz

# Extract
tar -xzf qdrant-x86_64-unknown-linux-gnu.tar.gz

# Run Qdrant
./qdrant
```

**For Windows:**
- Download .exe from [Qdrant Releases](https://github.com/qdrant/qdrant/releases)
- Run the executable

### 3. Install Python Dependencies

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# macOS/Linux:
source venv/bin/activate

# Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

## Configure Environment

### 1. Create Database

```bash
# Login to MySQL
mysql -u root -p

# Create database and user
CREATE DATABASE semantic_search;
CREATE USER 'semantic_user'@'localhost' IDENTIFIED BY 'semantic_password';
GRANT ALL PRIVILEGES ON semantic_search.* TO 'semantic_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 2. Configure Application

Create `.env` file in the `backend` directory:

```bash
cd backend
nano .env
```

Add the following configuration:

```env
# MySQL Database
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=semantic_user
MYSQL_PASSWORD=semantic_password
MYSQL_DATABASE=semantic_search

# Qdrant Vector Database
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION=images

# Paths
DATA_DIR=../data
THUMBNAILS_PATH=../data/thumbnails

# CLIP Model
CLIP_MODEL=clip-ViT-B-32
EMBEDDING_DIM=512

# OCR Configuration
OCR_LANGUAGES=["en"]
OCR_GPU=false

# Server
HOST=0.0.0.0
PORT=8000
DEBUG=true

# Indexing
BATCH_SIZE=32
THUMBNAIL_SIZE=400
```

### 3. Verify Services

```bash
# Check MySQL is running
mysql -u semantic_user -p -e "SELECT 1;"

# Check Qdrant is running
curl http://localhost:6333/
```

---

## Database Setup

### Automatic Migration System

The application uses Alembic migrations and applies them **automatically** on startup.

**First Time Setup:**

```bash
cd backend

# Initialize database (creates migration and applies it)
python -m app.cli init
```

This command will:
1. Create initial migration with ImageModel schema
2. Apply migration to create tables in MySQL
3. Set up the database completely

**OR** just start the app - it will handle migrations automatically:

```bash
python -m uvicorn app.main:app --reload
```

The app will:
- ✓ Check for pending migrations
- ✓ Apply them automatically
- ✓ Start normally

**No manual SQL scripts needed!**

---

## Run the Application

### Start the Server

```bash
cd backend

# Make sure virtual environment is activated
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate  # Windows

# Run the application
python -m uvicorn app.main:app --reload
```

You should see:

```
============================================================
Starting Semantic Image Search...
============================================================
✓ MySQL database connected
✓ Database tables initialized
✓ Qdrant connected: http://localhost:6333
  Dashboard: http://localhost:6333/dashboard
✓ CLIP model loaded
============================================================
Application ready at http://0.0.0.0:8000
============================================================
```

### Access the Application

Open your browser and go to: **http://localhost:8000**

---

## Using the Application

### 1. Index Your Photos

1. Click the **"Index Photos"** button
2. Enter the full path to your photos directory (e.g., `/Users/yourusername/Pictures`)
3. Check "Include subdirectories" if you want to scan subfolders
4. Click **"Start Indexing"**
5. Watch the progress bar as images are processed

**Note:** Indexing speed depends on your hardware:
- **CPU**: ~2-3 images/second
- **GPU**: ~10-15 images/second

For 1,000 images:
- CPU: ~5-8 minutes
- GPU: ~1-2 minutes

### 2. Search Images

1. Type a query in the search bar:
   - `"sunset on beach"`
   - `"cat sleeping"`
   - `"birthday party"`
   - `"error message"` (searches OCR text in screenshots)

2. Results appear in real-time as you type
3. Click any image to view full size with metadata

### 3. View Statistics

Click the **stats icon** (📊) in the top right to see:
- Total indexed images
- Total storage size
- Vector count
- Last indexing time

---

## Database Migrations

### CLI Commands

```bash
cd backend

# Create a new migration (after modifying models)
python -m app.cli makemigrations "description of changes"

# Apply all pending migrations
python -m app.cli migrate

# Show migration history
python -m app.cli history

# Show current version
python -m app.cli current

# Downgrade one version
python -m app.cli downgrade -1

# Initialize database (without migrations)
python -m app.cli init

# Show help
python -m app.cli help
```

### Adding New Fields to Models

Example: Adding a `tags` field to images

1. **Edit the model:**

```python
# backend/app/models/image.py
class ImageModel(Base):
    # ... existing fields ...
    tags = Column(String(500), nullable=True)  # New field
```

2. **Create migration:**

```bash
python -m app.cli makemigrations "add tags field"
```

3. **Apply migration:**

```bash
python -m app.cli migrate
```

4. **Verify:**

```bash
python -m app.cli current
```

---

## Troubleshooting

### MySQL Connection Error

**Error:** `Can't connect to MySQL server`

**Solution:**
```bash
# Check MySQL is running
brew services list  # macOS
sudo systemctl status mysql  # Linux

# Start MySQL
brew services start mysql  # macOS
sudo systemctl start mysql  # Linux
```

### Database Doesn't Exist

**Error:** `Unknown database 'semantic_search'`

**Solution:**
```bash
mysql -u root -p
CREATE DATABASE semantic_search;
EXIT;
```

### Qdrant Connection Error

**Error:** `Connection refused` on port 6333

**Solution:**
```bash
# Check Qdrant is running
brew services list  # macOS

# Start Qdrant
brew services start qdrant  # macOS

# OR run manually
qdrant
```

Visit dashboard: http://localhost:6333/dashboard

### Model Download Issues

**Error:** `Failed to download CLIP model`

**Solution:**
- Check internet connection
- Models are downloaded on first run (~350MB for CLIP, ~200MB for OCR)
- Wait for downloads to complete
- Models are cached in `~/.cache/torch/` and `~/.EasyOCR/`

### Out of Memory

**Error:** `CUDA out of memory` or system slowdown

**Solution:**
```bash
# Reduce batch size in .env
BATCH_SIZE=8  # Default is 32

# Disable GPU for OCR if needed
OCR_GPU=false
```

### Permission Denied on Directory

**Error:** `Permission denied` when indexing

**Solution:**
- Make sure you have read access to the photo directory
- Use full absolute path (e.g., `/Users/username/Pictures`)
- Check directory exists and contains images

### Port Already in Use

**Error:** `Address already in use` on port 8000

**Solution:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# OR use a different port
uvicorn app.main:app --port 8001
```

### Slow Indexing

**Symptoms:** Very slow image processing

**Solutions:**
1. **Reduce batch size:**
   ```env
   BATCH_SIZE=16
   ```

2. **Disable OCR for non-text images:**
   - OCR processing is automatic but can be optimized
   - Only screenshots and documents are heavily processed

3. **Check disk speed:**
   - Slow hard drives can bottleneck thumbnail generation
   - Consider using SSD storage

4. **Monitor resources:**
   ```bash
   # macOS
   Activity Monitor > CPU/Memory

   # Linux
   htop
   ```

---

## Advanced Configuration

### Using GPU Acceleration

If you have an NVIDIA GPU with CUDA:

```env
# In .env
OCR_GPU=true
```

Make sure you have CUDA-enabled PyTorch installed:
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### Custom CLIP Model

Use a larger/better model for improved accuracy:

```env
# Options:
# - clip-ViT-B-32 (default, balanced)
# - clip-ViT-L-14 (larger, more accurate, slower)
CLIP_MODEL=clip-ViT-L-14
EMBEDDING_DIM=768  # ViT-L uses 768-dim embeddings
```

### Multiple Languages OCR

```env
OCR_LANGUAGES=["en", "es", "fr", "de"]
```

### Production Deployment

For production use:

```bash
# Install gunicorn
pip install gunicorn

# Run with multiple workers
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000
```

---

## Monitoring

### View Qdrant Dashboard

http://localhost:6333/dashboard

- Browse collections
- View vector statistics
- Monitor queries

### Check MySQL Tables

```bash
mysql -u semantic_user -p semantic_search

# Show tables
SHOW TABLES;

# View images
SELECT id, filename, indexed_at FROM images LIMIT 10;

# Count images
SELECT COUNT(*) FROM images;

# Exit
EXIT;
```

### Application Logs

```bash
# Run with verbose logging
uvicorn app.main:app --reload --log-level debug
```

---

## Uninstall

To completely remove the application:

```bash
# Stop services
brew services stop mysql
brew services stop qdrant

# Remove data
rm -rf backend/data/
rm -rf ~/.cache/torch/
rm -rf ~/.EasyOCR/

# Drop database
mysql -u root -p -e "DROP DATABASE semantic_search;"

# Uninstall packages (optional)
brew uninstall mysql qdrant
```

---

## Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review application logs
3. Check that all services are running
4. Verify database credentials

---

**Congratulations! Your Semantic Image Search is now set up and ready to use!** 🎉
