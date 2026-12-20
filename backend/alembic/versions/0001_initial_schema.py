"""Initial schema creation for ShaadiShield AI (idempotent, preserves existing data).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-20
"""

from __future__ import annotations

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.database.session import Base
    from app.models import entities, thank_you_winter  # noqa: F401

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    # Never drop production tables automatically
    pass
