"""update_template_model_for_phase2_take2

Revision ID: 0f095c6ef57f
Revises: bec055fb2b99
Create Date: 2026-03-27 03:08:38.873548

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0f095c6ef57f'
down_revision: Union[str, Sequence[str], None] = 'bec055fb2b99'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('templates', sa.Column('from_zones', sa.String(), nullable=True))
    op.execute("UPDATE templates SET from_zones = from_zone")
    op.alter_column('templates', 'from_zones', nullable=False)

    op.add_column('templates', sa.Column('direction', sa.String(), nullable=True))
    op.execute("UPDATE templates SET direction = 'NOT_SET'")
    op.alter_column('templates', 'direction', nullable=False)

    op.add_column('templates', sa.Column('template_file_hash', sa.String(length=64), nullable=True))
    op.execute("UPDATE templates SET template_file_hash = 'NOT_SET'")
    op.alter_column('templates', 'template_file_hash', nullable=False)

    op.add_column('templates', sa.Column('tt_mapping_file_hash', sa.String(length=64), nullable=True))
    op.execute("UPDATE templates SET tt_mapping_file_hash = 'NOT_SET'")
    op.alter_column('templates', 'tt_mapping_file_hash', nullable=False)

    op.add_column('templates', sa.Column('validation_warnings', sa.JSON(), nullable=True))
    
    op.drop_constraint('_lss_from_zone_version_uc', 'templates', type_='unique')
    op.create_unique_constraint('_lss_zones_direction_version_uc', 'templates', ['lss_id', 'from_zones', 'direction', 'version'])
    
    op.drop_column('templates', 'from_zone')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('templates', sa.Column('from_zone', sa.VARCHAR(), autoincrement=False, nullable=True))
    op.execute("UPDATE templates SET from_zone = from_zones")
    op.alter_column('templates', 'from_zone', nullable=False)

    op.drop_constraint('_lss_zones_direction_version_uc', 'templates', type_='unique')
    op.create_unique_constraint('_lss_from_zone_version_uc', 'templates', ['lss_id', 'from_zone', 'version'])
    
    op.drop_column('templates', 'validation_warnings')
    op.drop_column('templates', 'tt_mapping_file_hash')
    op.drop_column('templates', 'template_file_hash')
    op.drop_column('templates', 'direction')
    op.drop_column('templates', 'from_zones')
