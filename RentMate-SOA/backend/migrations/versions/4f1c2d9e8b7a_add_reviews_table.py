"""add reviews table

Revision ID: 4f1c2d9e8b7a
Revises: ce7ed668ba77
Create Date: 2026-12-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4f1c2d9e8b7a'
down_revision = 'ce7ed668ba77'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('reviews',
    sa.Column('review_id', sa.String(length=36), nullable=False),
    sa.Column('rental_id', sa.String(length=36), nullable=False),
    sa.Column('reviewer_id', sa.String(length=36), nullable=False),
    sa.Column('target_asset_id', sa.String(length=36), nullable=True),
    sa.Column('target_user_id', sa.String(length=36), nullable=True),
    sa.Column('review_type', sa.String(length=16), nullable=False),
    sa.Column('rating', sa.Integer(), nullable=False),
    sa.Column('comment', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('rating >= 1 AND rating <= 5', name='ck_reviews_rating_range'),
    sa.CheckConstraint("review_type IN ('ITEM', 'OWNER')", name='ck_reviews_type'),
    sa.CheckConstraint(
        "(review_type = 'ITEM' AND target_asset_id IS NOT NULL "
        "AND target_user_id IS NULL) OR "
        "(review_type = 'OWNER' AND target_user_id IS NOT NULL "
        "AND target_asset_id IS NULL)",
        name='ck_reviews_target_matches_type',
    ),
    sa.ForeignKeyConstraint(['rental_id'], ['rentals.rental_id'], ),
    sa.ForeignKeyConstraint(['reviewer_id'], ['users.user_id'], ),
    sa.ForeignKeyConstraint(['target_asset_id'], ['assets.asset_id'], ),
    sa.ForeignKeyConstraint(['target_user_id'], ['users.user_id'], ),
    sa.PrimaryKeyConstraint('review_id'),
    sa.UniqueConstraint('rental_id', 'reviewer_id', 'review_type', name='uq_reviews_rental_reviewer_type')
    )
    with op.batch_alter_table('reviews', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_reviews_rental_id'), ['rental_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reviews_reviewer_id'), ['reviewer_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reviews_target_asset_id'), ['target_asset_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reviews_target_user_id'), ['target_user_id'], unique=False)


def downgrade():
    with op.batch_alter_table('reviews', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_reviews_target_user_id'))
        batch_op.drop_index(batch_op.f('ix_reviews_target_asset_id'))
        batch_op.drop_index(batch_op.f('ix_reviews_reviewer_id'))
        batch_op.drop_index(batch_op.f('ix_reviews_rental_id'))

    op.drop_table('reviews')
