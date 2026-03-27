"""add_fields_to_job_status

Revision ID: 211ba4b15f7b
Revises: 0f095c6ef57f
Create Date: 2026-03-27 03:14:36.183425

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '211ba4b15f7b'
down_revision: Union[str, Sequence[str], None] = '0f095c6ef57f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('job_status', sa.Column('rate_card_path', sa.String(), nullable=True))
    op.execute("UPDATE job_status SET rate_card_path = 'NOT_SET'")
    op.alter_column('job_status', 'rate_card_path', nullable=False)

    op.add_column('job_status', sa.Column('requires_user_action', sa.Boolean(), nullable=True, server_default='false'))
    op.alter_column('job_status', 'requires_user_action', nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('job_status', 'requires_user_action')
    op.drop_column('job_status', 'rate_card_path')
