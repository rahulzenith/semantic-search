"""Database migration utilities"""
import asyncio
from pathlib import Path
from alembic.config import Config
from alembic import command
from alembic.script import ScriptDirectory
from alembic.runtime.migration import MigrationContext
from sqlalchemy import pool

from .config import settings


def get_alembic_config():
    """Get Alembic configuration"""
    alembic_ini = Path(__file__).parent.parent / "alembic.ini"
    config = Config(str(alembic_ini))
    config.set_main_option("sqlalchemy.url", settings.database_url)
    return config


async def get_current_revision(engine) -> str:
    """Get current database revision"""
    async with engine.connect() as conn:
        def _get_revision(connection):
            context = MigrationContext.configure(connection)
            return context.get_current_revision()
        
        revision = await conn.run_sync(_get_revision)
        return revision


async def get_head_revision() -> str:
    """Get head revision from migration scripts"""
    config = get_alembic_config()
    script = ScriptDirectory.from_config(config)
    return script.get_current_head()


async def has_pending_migrations(engine) -> bool:
    """Check if there are pending migrations"""
    try:
        current = await get_current_revision(engine)
        head = await get_head_revision()
        return current != head
    except Exception as e:
        print(f"Error checking migrations: {e}")
        # If we can't check, assume we need to run migrations
        return True


def run_migrations():
    """Run all pending migrations (synchronous)"""
    print("Checking for pending migrations...")
    config = get_alembic_config()
    
    try:
        # Run migrations to head
        command.upgrade(config, "head")
        print("✓ Migrations applied successfully")
        return True
    except Exception as e:
        print(f"Error applying migrations: {e}")
        return False


async def check_table_exists(engine, table_name: str) -> bool:
    """Check if a table exists in the database"""
    async with engine.connect() as conn:
        def _check(connection):
            from sqlalchemy import inspect
            inspector = inspect(connection)
            return table_name in inspector.get_table_names()
        
        return await conn.run_sync(_check)


def stamp_database(revision: str = "head"):
    """Mark database as being at a specific revision without running migrations"""
    print(f"Stamping database with revision: {revision}")
    config = get_alembic_config()
    try:
        command.stamp(config, revision)
        print(f"✓ Database stamped with revision: {revision}")
        return True
    except Exception as e:
        print(f"Error stamping database: {e}")
        return False


async def run_migrations_async(engine):
    """Run migrations asynchronously with status check"""
    try:
        # Check if migrations are needed
        current = await get_current_revision(engine)
        head = await get_head_revision()
        
        if current == head:
            print(f"✓ Database is up to date (revision: {current or 'none'})")
            return True
        
        # Special case: If no current revision but tables exist, stamp instead of migrate
        if current is None:
            # Check if images table exists (main table)
            tables_exist = await check_table_exists(engine, 'images')
            
            if tables_exist:
                print("⚠ Tables exist but no migration history found")
                print(f"Stamping database with current schema: {head}")
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(None, stamp_database, head)
                if result:
                    print("✓ Database migration history initialized")
                return result
        
        print(f"Applying migrations: {current or 'none'} → {head}")
        
        # Run migrations in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, run_migrations)
        
        return result
    except Exception as e:
        print(f"Error in migration process: {e}")
        # Try to stamp the database if migration fails
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, stamp_database, "head")


def create_initial_migration():
    """Create initial migration if none exists"""
    config = get_alembic_config()
    script = ScriptDirectory.from_config(config)
    
    # Check if any migrations exist
    revisions = list(script.walk_revisions())
    
    if not revisions:
        print("Creating initial migration...")
        command.revision(
            config,
            autogenerate=True,
            message="initial schema - create images table"
        )
        print("✓ Initial migration created")
        return True
    
    return False
