"""add_template_name_and_email_to_template

Revision ID: 96ea713f58ad
Revises: 211ba4b15f7b
Create Date: 2026-03-27 04:35:25.652639

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '96ea713f58ad'
down_revision: Union[str, Sequence[str], None] = '211ba4b15f7b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def column_exists(table_name, column_name):
    """Check if a column already exists in a table."""
    from alembic import op as _op
    conn = _op.get_bind()
    result = conn.execute(
        sa.text(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = :table AND column_name = :col"
        ),
        {"table": table_name, "col": column_name}
    )
    return result.fetchone() is not None


def upgrade() -> None:
    """Upgrade schema."""
    if not column_exists('templates', 'template_name'):
        op.add_column('templates', sa.Column('template_name', sa.String(), nullable=False, server_default='Default Template Name'))
        op.alter_column('templates', 'template_name', server_default=None)

    if not column_exists('templates', 'email'):
        op.add_column('templates', sa.Column('email', sa.String(), nullable=False, server_default='default@example.com'))
        op.alter_column('templates', 'email', server_default=None)

    # Drop columns only if they exist
    for col in ['charge_type', 'file_uuid', 'criterion3', 'criterion4', 'value2',
                'transport_mode', 'supplier', 'basic_amount1', 'is_deleted',
                'unit_cost2', 'expiration_date', 'criterion1', 'uploaded_by',
                'uploaded_at', 'service_type']:
        if column_exists('templates', col):
            op.drop_column('templates', col)
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('templates', 'email')
    op.drop_column('templates', 'template_name')
