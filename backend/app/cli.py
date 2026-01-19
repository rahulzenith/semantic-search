"""CLI tool for database migrations and management"""
import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from alembic.config import Config
from alembic import command
from app.config import settings


def get_alembic_config():
    """Get Alembic configuration"""
    alembic_ini = Path(__file__).parent.parent / "alembic.ini"
    config = Config(str(alembic_ini))
    config.set_main_option("sqlalchemy.url", settings.database_url)
    return config


def makemigrations(message: str = "auto migration"):
    """Create a new migration"""
    print(f"Creating new migration: {message}")
    config = get_alembic_config()
    command.revision(config, autogenerate=True, message=message)
    print("✓ Migration created successfully")


def migrate():
    """Apply all pending migrations"""
    print("Applying migrations...")
    config = get_alembic_config()
    command.upgrade(config, "head")
    print("✓ Migrations applied successfully")


def downgrade(revision: str = "-1"):
    """Downgrade to a previous migration"""
    print(f"Downgrading to revision: {revision}")
    config = get_alembic_config()
    command.downgrade(config, revision)
    print("✓ Downgrade completed")


def history():
    """Show migration history"""
    config = get_alembic_config()
    command.history(config)


def current():
    """Show current migration version"""
    config = get_alembic_config()
    command.current(config)


def init_db():
    """Initialize database with migrations (recommended)"""
    print("Initializing database with migrations...")
    from app.migrations import create_initial_migration, run_migrations
    
    # Create initial migration if needed
    created = create_initial_migration()
    
    if created:
        print("Initial migration created. Applying...")
    
    # Apply migrations
    success = run_migrations()
    
    if success:
        print("✓ Database initialized successfully")
    else:
        print("✗ Database initialization failed")
        sys.exit(1)


def show_help():
    """Show help message"""
    print("""
Semantic Image Search - Database CLI

Usage: python -m app.cli <command> [options]

Commands:
    makemigrations [message]  - Create a new migration (autogenerate from models)
    migrate                   - Apply all pending migrations to database
    downgrade [revision]      - Downgrade to previous migration (default: -1)
    history                   - Show complete migration history
    current                   - Show current database migration version
    init                      - Initialize database (create & apply migrations)
    help                      - Show this help message

Examples:
    # First time setup
    python -m app.cli init

    # After modifying models
    python -m app.cli makemigrations "add tags field to images"
    python -m app.cli migrate

    # View migration status
    python -m app.cli current
    python -m app.cli history

    # Rollback if needed
    python -m app.cli downgrade -1

Note: The 'init' command will automatically create initial migration
      and apply it if no migrations exist yet.
""")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        show_help()
        sys.exit(1)
    
    command_name = sys.argv[1]
    
    try:
        if command_name == "makemigrations":
            message = sys.argv[2] if len(sys.argv) > 2 else "auto migration"
            makemigrations(message)
        elif command_name == "migrate":
            migrate()
        elif command_name == "downgrade":
            revision = sys.argv[2] if len(sys.argv) > 2 else "-1"
            downgrade(revision)
        elif command_name == "history":
            history()
        elif command_name == "current":
            current()
        elif command_name == "init":
            init_db()
        elif command_name == "help":
            show_help()
        else:
            print(f"Unknown command: {command_name}")
            print("Run 'python -m app.cli help' for usage")
            sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
