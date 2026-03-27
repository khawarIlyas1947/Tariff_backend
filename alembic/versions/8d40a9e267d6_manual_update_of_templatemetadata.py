"""Manual update of TemplateMetadata

Revision ID: 8d40a9e267d6
Revises: 2ba329b029ba
Create Date: 2026-03-27 01:11:23.063978

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8d40a9e267d6'
down_revision: Union[str, Sequence[str], None] = '2ba329b029ba'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('templates_metadata', sa.Column('service_type', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('transport_mode', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('route', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('customer', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('supplier', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('equipment_type', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('charge_type', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('currency', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('uom', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('rate', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('criterion1', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('value1', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('criterion2', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('value2', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('criterion3', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('value3', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('criterion4', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('value4', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('criterion5', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('value5', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('effective_date', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('expiration_date', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('basic_amount1', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('unit_cost1', sa.String(), nullable=False))
    op.add_column('templates_metadata', sa.Column('basic_amount2', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('unit_cost2', sa.String(), nullable=True))
    op.add_column('templates_metadata', sa.Column('notes', sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column('templates_metadata', 'notes')
    op.drop_column('templates_metadata', 'unit_cost2')
    op.drop_column('templates_metadata', 'basic_amount2')
    op.drop_column('templates_metadata', 'unit_cost1')
    op.drop_column('templates_metadata', 'basic_amount1')
    op.drop_column('templates_metadata', 'expiration_date')
    op.drop_column('templates_metadata', 'effective_date')
    op.drop_column('templates_metadata', 'value5')
    op.drop_column('templates_metadata', 'criterion5')
    op.drop_column('templates_metadata', 'value4')
    op.drop_column('templates_metadata', 'criterion4')
    op.drop_column('templates_metadata', 'value3')
    op.drop_column('templates_metadata', 'criterion3')
    op.drop_column('templates_metadata', 'value2')
    op.drop_column('templates_metadata', 'criterion2')
    op.drop_column('templates_metadata', 'value1')
    op.drop_column('templates_metadata', 'criterion1')
    op.drop_column('templates_metadata', 'rate')
    op.drop_column('templates_metadata', 'uom')
    op.drop_column('templates_metadata', 'currency')
    op.drop_column('templates_metadata', 'charge_type')
    op.drop_column('templates_metadata', 'equipment_type')
    op.drop_column('templates_metadata', 'supplier')
    op.drop_column('templates_metadata', 'customer')
    op.drop_column('templates_metadata', 'route')
    op.drop_column('templates_metadata', 'transport_mode')
    op.drop_column('templates_metadata', 'service_type')
