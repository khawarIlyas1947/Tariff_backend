"""add_versioning_and_refactor_models

Revision ID: bec055fb2b99
Revises: 8d40a9e267d6
Create Date: 2026-03-27 02:18:29.312560

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
import uuid

# revision identifiers, used by Alembic.
revision: str = 'bec055fb2b99'
down_revision: Union[str, Sequence[str], None] = '8d40a9e267d6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.rename_table('templates_metadata', 'templates')
    op.add_column('templates', sa.Column('uuid', UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")))
    op.create_unique_constraint("uq_templates_uuid", "templates", ["uuid"])
    op.add_column('templates', sa.Column('version', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('templates', sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'))
    op.add_column('templates', sa.Column('header_fingerprint', sa.String(length=64), nullable=True))
    op.add_column('templates', sa.Column('supported_transport_types', sa.JSON(), nullable=True))
    op.create_unique_constraint('_lss_from_zone_version_uc', 'templates', ['lss_id', 'from_zone', 'version'])

    op.add_column('job_status', sa.Column('template_id', UUID(as_uuid=True), nullable=True))
    op.create_foreign_key(None, 'job_status', 'templates', ['template_id'], ['uuid'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('_lss_from_zone_version_uc', 'templates', type_='unique')
    op.drop_column('templates', 'supported_transport_types')
    op.drop_column('templates', 'header_fingerprint')
    op.drop_column('templates', 'is_active')
    op.drop_column('templates', 'version')
    op.drop_column('templates', 'uuid')
    op.rename_table('templates', 'templates_metadata')

    op.drop_column('job_status', 'template_id')
