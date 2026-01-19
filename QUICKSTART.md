# Quick Start Guide

Get up and running in 5 minutes!

## Prerequisites

Make sure these are installed and running:

```bash
# Check MySQL is running
mysql -u root -p -e "SELECT 1;"

# Check Qdrant is running
curl http://localhost:6333/
```

If not running:
```bash
brew services start mysql
brew services start qdrant
```

## Setup (First Time Only)

### 1. Create Database

```bash
mysql -u root -p
```

```sql
CREATE DATABASE semantic_search;
CREATE USER 'semantic_user'@'localhost' IDENTIFIED BY 'semantic_password';
GRANT ALL PRIVILEGES ON semantic_search.* TO 'semantic_user'@'localhost';
EXIT;
```

### 2. Install Python Dependencies

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment

Create `backend/.env`:

```env
MYSQL_HOST=localhost
MYSQL_USER=semantic_user
MYSQL_PASSWORD=semantic_password
MYSQL_DATABASE=semantic_search

QDRANT_HOST=localhost
QDRANT_PORT=6333
```

### 4. Initialize Database (Creates Tables Automatically)

**Option A: Manual initialization (recommended for first time)**

```bash
cd backend
python -m app.cli init
```

This will:
- ✓ Create initial migration
- ✓ Apply migration to create tables
- ✓ Set up database schema

**Option B: Let the app do it automatically**

Just start the app (see step 5) - it will run migrations automatically!

## Run Application

```bash
cd backend
source venv/bin/activate  # if not already activated
python -m uvicorn app.main:app --reload
```

You'll see:

```
============================================================
Starting Semantic Image Search...
============================================================
✓ MySQL database connected
✓ Database is up to date (revision: abc123)
✓ Qdrant connected: http://localhost:6333
  Dashboard: http://localhost:6333/dashboard
✓ CLIP model loaded
============================================================
Application ready at http://0.0.0.0:8000
============================================================
```

## Access the Application

**Main App**: http://localhost:8000

**Qdrant Dashboard**: http://localhost:6333/dashboard

## Usage

### Index Your Photos

1. Click **"Index Photos"**
2. Enter path: `/Users/yourusername/Pictures`
3. Click **"Start Indexing"**
4. Wait for completion (progress bar shows status)

### Search Images

Type queries like:
- `sunset on beach`
- `cat sleeping`
- `code screenshot`
- `error message`

Results appear instantly!

## What Happens Automatically?

### On First Run:
1. ✓ Checks if database exists
2. ✓ Creates migration files (in `backend/alembic/versions/`)
3. ✓ Applies migrations to create tables
4. ✓ Connects to Qdrant
5. ✓ Downloads AI models (~550MB, one-time)
6. ✓ Starts web server

### On Subsequent Runs:
1. ✓ Checks for new migrations
2. ✓ Applies any pending migrations automatically
3. ✓ Starts normally

You never need to manually run migrations unless you're developing!

## Database Migrations (For Developers)

### When You Modify Models

After editing `backend/app/models/image.py`:

```bash
# Create migration
python -m app.cli makemigrations "description of change"

# Apply it (or just restart the app - it auto-applies!)
python -m app.cli migrate
```

### Check Migration Status

```bash
# Current version
python -m app.cli current

# History
python -m app.cli history
```

### Rollback if Needed

```bash
# Undo last migration
python -m app.cli downgrade -1
```

## Troubleshooting

### Database Connection Failed

```bash
# Make sure MySQL is running
brew services list
brew services start mysql

# Test connection
mysql -u semantic_user -p semantic_search -e "SELECT 1;"
```

### Qdrant Connection Failed

```bash
# Start Qdrant
brew services start qdrant

# Or run manually
qdrant
```

### Migration Failed

```bash
# Check current state
python -m app.cli current

# Try manual migration
python -m app.cli migrate

# If stuck, recreate database
mysql -u root -p
DROP DATABASE semantic_search;
CREATE DATABASE semantic_search;
EXIT;

# Then reinitialize
python -m app.cli init
```

### Models Not Downloaded

On first run, the app downloads:
- CLIP model (~350MB)
- OCR models (~200MB)

This is automatic but requires internet. If it fails:
- Check internet connection
- Wait and retry
- Models cache to: `~/.cache/torch/` and `~/.EasyOCR/`

## Next Steps

- See [SETUP.md](SETUP.md) for detailed configuration
- See [README.md](README.md) for API documentation
- Access Qdrant dashboard to visualize vectors

## Performance Tips

### Faster Indexing

```env
# In .env
BATCH_SIZE=64  # Increase if you have more RAM
OCR_GPU=true    # If you have NVIDIA GPU
```

### Reduce Memory Usage

```env
BATCH_SIZE=8
OCR_GPU=false
```

---

**That's it! You're ready to search your images with AI!** 🎉

For issues, check [SETUP.md](SETUP.md#troubleshooting)
