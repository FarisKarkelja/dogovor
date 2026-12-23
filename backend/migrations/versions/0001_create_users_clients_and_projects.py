"""Create users, clients and projects

Revision ID: 0001
Revises: 
Create Date: 2026-12-23 22:57:08.699546
"""

import sqlalchemy as sa
from alembic import op

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=254), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("email ~ '\\S'", name=op.f('ck_users_email_not_blank')),
        sa.CheckConstraint("name ~ '\\S'", name=op.f('ck_users_name_not_blank')),
        sa.CheckConstraint("password_hash ~ '\\S'", name=op.f('ck_users_password_hash_not_blank')),
        sa.CheckConstraint('email = lower(email)', name=op.f('ck_users_email_lowercase')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
        sa.UniqueConstraint('email', name=op.f('uq_users_email')),
    )
    op.create_table(
        'clients',
        sa.Column('id', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('company', sa.String(length=200), nullable=True),
        sa.Column('email', sa.String(length=254), nullable=True),
        sa.Column('phone', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("company ~ '\\S'", name=op.f('ck_clients_company_not_blank')),
        sa.CheckConstraint("email ~ '\\S'", name=op.f('ck_clients_email_not_blank')),
        sa.CheckConstraint("name ~ '\\S'", name=op.f('ck_clients_name_not_blank')),
        sa.CheckConstraint("phone ~ '\\S'", name=op.f('ck_clients_phone_not_blank')),
        sa.CheckConstraint('email = lower(email)', name=op.f('ck_clients_email_lowercase')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_clients_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_clients')),
    )
    op.create_index(op.f('ix_clients_user_id'), 'clients', ['user_id'], unique=False)
    op.create_table(
        'projects',
        sa.Column('id', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('client_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("description ~ '\\S'", name=op.f('ck_projects_description_not_blank')),
        sa.CheckConstraint("name ~ '\\S'", name=op.f('ck_projects_name_not_blank')),
        sa.ForeignKeyConstraint(['client_id'], ['clients.id'], name=op.f('fk_projects_client_id_clients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_projects')),
    )
    op.create_index(op.f('ix_projects_client_id'), 'projects', ['client_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_projects_client_id'), table_name='projects')
    op.drop_table('projects')
    op.drop_index(op.f('ix_clients_user_id'), table_name='clients')
    op.drop_table('clients')
    op.drop_table('users')
