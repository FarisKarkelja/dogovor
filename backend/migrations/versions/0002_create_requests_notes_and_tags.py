"""Create requests, notes, tags and request_tags

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-23 23:14:57.828431
"""

import sqlalchemy as sa
from alembic import op

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'tags',
        sa.Column('id', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("name ~ '\\S'", name=op.f('ck_tags_name_not_blank')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_tags_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_tags')),
    )
    op.create_index('uq_tags_user_id_lower_name', 'tags', ['user_id', sa.literal_column('lower(name)')], unique=True)
    op.create_table(
        'notes',
        sa.Column('id', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('agreed_on', sa.Date(), server_default=sa.text('CURRENT_DATE'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("content ~ '\\S'", name=op.f('ck_notes_content_not_blank')),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_notes_project_id_projects'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_notes')),
    )
    op.create_index(op.f('ix_notes_project_id'), 'notes', ['project_id'], unique=False)
    op.create_table(
        'requests',
        sa.Column('id', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='open', nullable=False),
        sa.Column('priority', sa.String(length=20), server_default='medium', nullable=False),
        sa.Column('due_date', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("description ~ '\\S'", name=op.f('ck_requests_description_not_blank')),
        sa.CheckConstraint("priority IN ('low', 'medium', 'high')", name=op.f('ck_requests_priority_allowed')),
        sa.CheckConstraint("status IN ('open', 'in_progress', 'done')", name=op.f('ck_requests_status_allowed')),
        sa.CheckConstraint("title ~ '\\S'", name=op.f('ck_requests_title_not_blank')),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_requests_project_id_projects'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_requests')),
    )
    op.create_index(op.f('ix_requests_project_id'), 'requests', ['project_id'], unique=False)
    op.create_table(
        'request_tags',
        sa.Column('request_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['request_id'], ['requests.id'], name=op.f('fk_request_tags_request_id_requests'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], name=op.f('fk_request_tags_tag_id_tags'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('request_id', 'tag_id', name=op.f('pk_request_tags')),
    )
    op.create_index(op.f('ix_request_tags_tag_id'), 'request_tags', ['tag_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_request_tags_tag_id'), table_name='request_tags')
    op.drop_table('request_tags')
    op.drop_index(op.f('ix_requests_project_id'), table_name='requests')
    op.drop_table('requests')
    op.drop_index(op.f('ix_notes_project_id'), table_name='notes')
    op.drop_table('notes')
    op.drop_index('uq_tags_user_id_lower_name', table_name='tags')
    op.drop_table('tags')
