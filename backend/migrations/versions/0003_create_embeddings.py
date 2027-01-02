"""Create embeddings

Revision ID: 0003
Revises: 0002
Create Date: 2027-01-01 22:14:18.744440
"""

import sqlalchemy as sa
from alembic import op

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'embeddings',
        sa.Column('id', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('note_id', sa.Integer(), nullable=True),
        sa.Column('request_id', sa.Integer(), nullable=True),
        sa.Column('fingerprint', sa.String(length=64), nullable=False),
        sa.Column('vector', sa.ARRAY(sa.REAL()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("fingerprint ~ '\\S'", name=op.f('ck_embeddings_fingerprint_not_blank')),
        sa.CheckConstraint('num_nonnulls(note_id, request_id) = 1', name=op.f('ck_embeddings_exactly_one_record')),
        sa.ForeignKeyConstraint(['note_id'], ['notes.id'], name=op.f('fk_embeddings_note_id_notes'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['request_id'], ['requests.id'], name=op.f('fk_embeddings_request_id_requests'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_embeddings')),
        sa.UniqueConstraint('note_id', name=op.f('uq_embeddings_note_id')),
        sa.UniqueConstraint('request_id', name=op.f('uq_embeddings_request_id')),
    )


def downgrade():
    op.drop_table('embeddings')
