"""Add provider configuration registry for file storage."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0036_storage_provider_registry"
down_revision = "0035_align_schema_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "storage_providers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column(
            "provider_type",
            sa.String(16),
            nullable=False,
        ),
        sa.Column("status", sa.String(16), nullable=False, server_default="inactive"),
        sa.Column(
            "configuration",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("credential_reference", sa.String(500), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("name", name="uq_storage_providers_name"),
    )
    op.create_index("ix_storage_providers_provider_type", "storage_providers", ["provider_type"])
    op.create_index("ix_storage_providers_status", "storage_providers", ["status"])
    op.create_index("ix_storage_providers_created_by", "storage_providers", ["created_by"])


def downgrade() -> None:
    op.drop_index("ix_storage_providers_created_by", table_name="storage_providers")
    op.drop_index("ix_storage_providers_status", table_name="storage_providers")
    op.drop_index("ix_storage_providers_provider_type", table_name="storage_providers")
    op.drop_table("storage_providers")
