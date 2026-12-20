"""Add user onboarding fields

Revision ID: 9c4f1d2e8a11
Revises: 5305a7e4231a
Create Date: 2026-12-17 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '9c4f1d2e8a11'
down_revision: Union[str, Sequence[str], None] = '5305a7e4231a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add profile and onboarding columns to user table."""
    op.add_column('user', sa.Column('full_name', sqlmodel.sql.sqltypes.AutoString(), nullable=True))
    op.add_column('user', sa.Column('role_mode', sqlmodel.sql.sqltypes.AutoString(), nullable=False, server_default='candidate'))
    op.add_column('user', sa.Column('target_role', sqlmodel.sql.sqltypes.AutoString(), nullable=True))
    op.add_column('user', sa.Column('experience_level', sqlmodel.sql.sqltypes.AutoString(), nullable=False, server_default='Mid-Level'))
    op.add_column('user', sa.Column('onboarding_completed', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    """Remove profile and onboarding columns from user table."""
    op.drop_column('user', 'onboarding_completed')
    op.drop_column('user', 'experience_level')
    op.drop_column('user', 'target_role')
    op.drop_column('user', 'role_mode')
    op.drop_column('user', 'full_name')
