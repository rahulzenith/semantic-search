"""initial schema - create images table

Revision ID: 001_initial
Revises: 
Create Date: 2026-01-14 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create images table"""
    op.create_table(
        'images',
        sa.Column('id', sa.String(length=32), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('filepath', sa.String(length=1024), nullable=False),
        sa.Column('file_hash', sa.String(length=64), nullable=False),
        sa.Column('size', sa.BigInteger(), nullable=False),
        sa.Column('width', sa.Integer(), nullable=True),
        sa.Column('height', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('indexed_at', sa.DateTime(), nullable=False),
        sa.Column('ocr_text', sa.Text(), nullable=True),
        sa.Column('thumbnail_path', sa.String(length=1024), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indices with prefix length for long columns (MySQL limitation)
    # Use raw SQL for prefix indexes
    op.execute('CREATE INDEX idx_filepath ON images (filepath(255))')
    op.create_index('idx_file_hash', 'images', ['file_hash'], unique=False)
    op.create_index('idx_indexed_at', 'images', ['indexed_at'], unique=False)
    
    # Create unique constraint on filepath with prefix
    op.execute('CREATE UNIQUE INDEX uq_images_filepath ON images (filepath(255))')


def downgrade() -> None:
    """Drop images table"""
    op.drop_index('idx_indexed_at', table_name='images')
    op.drop_index('idx_file_hash', table_name='images')
    op.execute('DROP INDEX idx_filepath ON images')
    op.execute('DROP INDEX uq_images_filepath ON images')
    op.drop_table('images')
