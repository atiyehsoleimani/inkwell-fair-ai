"""add duplicate_of_id to posts

Revision ID: d5f0a8b3c912
Revises: 7d89cc2325fd
Create Date: 2026-12-09

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd5f0a8b3c912'
down_revision: Union[str, Sequence[str], None] = '7d89cc2325fd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('posts', sa.Column('duplicate_of_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_posts_duplicate_of_id', 'posts', 'posts', ['duplicate_of_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_posts_duplicate_of_id', 'posts', type_='foreignkey')
    op.drop_column('posts', 'duplicate_of_id')
