"""empty message

Revision ID: dfe19bf8f2f1
Revises: 2ded4de10b59
Create Date: 2023-12-13 18:27:35.416876

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'dfe19bf8f2f1'
down_revision: Union[str, None] = 'e71248bb63d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    offer_status_type = postgresql.ENUM('SAMPLED', 'PENDING', 'REJECTED', 'ACCEPTED', name='offerstatustype')
    offer_status_type.create(op.get_bind())

    op.add_column('offers', sa.Column(
        'status', sa.Enum('SAMPLED', 'PENDING', 'REJECTED', 'ACCEPTED', name='offerstatustype'), nullable=True))


def downgrade() -> None:
    op.drop_column('offers', 'status')

    offer_status_type = postgresql.ENUM('SAMPLED', 'PENDING', 'REJECTED', 'ACCEPTED', name='offerstatustype')
    offer_status_type.drop(op.get_bind())
