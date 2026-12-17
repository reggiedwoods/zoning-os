"""Initial schema: users, documents, pages, passages with vectors, runs, questions.

Revision ID: 0001
Revises:
"""

import pgvector.sqlalchemy
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Cloud SQL has no init scripts, so the migration enables pgvector itself.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('documents',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('corpus', sa.Text(), nullable=False),
    sa.Column('source_key', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('edition', sa.Text(), nullable=False),
    sa.Column('sha256', sa.Text(), nullable=False),
    sa.Column('page_count', sa.Integer(), nullable=False),
    sa.Column('ingested_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("corpus IN ('ibc-2021', 'irc-2021', 'ma-225cmr22', 'boston-zoning')", name=op.f('ck_documents_corpus')),
    sa.CheckConstraint('page_count > 0', name=op.f('ck_documents_page_count_positive')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_documents')),
    sa.UniqueConstraint('sha256', name=op.f('uq_documents_sha256')),
    sa.UniqueConstraint('source_key', name=op.f('uq_documents_source_key'))
    )
    op.create_index(op.f('ix_documents_corpus'), 'documents', ['corpus'], unique=False)
    op.create_table('users',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('role', sa.Text(), nullable=False),
    sa.CheckConstraint("role IN ('employee', 'admin')", name=op.f('ck_users_role')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users'))
    )
    op.create_table('ingestion_runs',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=True),
    sa.Column('source_key', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('empty_pages', postgresql.ARRAY(sa.Integer()), nullable=False),
    sa.Column('skipped_nodes', postgresql.ARRAY(sa.Text()), nullable=False),
    sa.Column('passage_count', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.CheckConstraint("status IN ('running', 'succeeded', 'skipped', 'failed')", name=op.f('ck_ingestion_runs_status')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_ingestion_runs_document_id_documents'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ingestion_runs'))
    )
    op.create_index(op.f('ix_ingestion_runs_source_key'), 'ingestion_runs', ['source_key'], unique=False)
    op.create_table('pages',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('page_number', sa.Integer(), nullable=False),
    sa.Column('label', sa.Text(), nullable=True),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('text', sa.Text(), nullable=False),
    sa.CheckConstraint('page_number >= 1', name=op.f('ck_pages_page_number_positive')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_pages_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pages'))
    )
    op.create_index('uq_pages_document_id_page_number', 'pages', ['document_id', 'page_number'], unique=True)
    op.create_table('passages',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('ordinal', sa.Integer(), nullable=False),
    sa.Column('section_id', sa.Text(), nullable=True),
    sa.Column('heading', sa.Text(), nullable=False),
    sa.Column('page_start', sa.Integer(), nullable=False),
    sa.Column('page_end', sa.Integer(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=384), nullable=False),
    sa.Column('tsv', postgresql.TSVECTOR(), sa.Computed("to_tsvector('english', coalesce(section_id, '') || ' ' || heading || ' ' || text)", persisted=True), nullable=False),
    sa.CheckConstraint('page_end >= page_start', name=op.f('ck_passages_page_range')),
    sa.CheckConstraint('page_start >= 1', name=op.f('ck_passages_page_start_positive')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_passages_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_passages'))
    )
    op.create_index('ix_passages_embedding', 'passages', ['embedding'], unique=False, postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.create_index('ix_passages_section_id', 'passages', ['section_id'], unique=False)
    op.create_index('ix_passages_tsv', 'passages', ['tsv'], unique=False, postgresql_using='gin')
    op.create_index('uq_passages_document_id_ordinal', 'passages', ['document_id', 'ordinal'], unique=True)
    op.create_table('questions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('question', sa.Text(), nullable=False),
    sa.Column('corpora', postgresql.ARRAY(sa.Text()), nullable=False),
    sa.Column('answer_status', sa.Text(), nullable=False),
    sa.Column('answer_text', sa.Text(), nullable=True),
    sa.Column('citations', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("answer_status IN ('answered', 'insufficient_evidence', 'unavailable')", name=op.f('ck_questions_answer_status')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_questions_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_questions'))
    )
    op.create_index('ix_questions_user_id_created_at', 'questions', ['user_id', 'created_at'], unique=False)


def downgrade() -> None:
    # The vector extension stays: other objects in the database may use it.
    op.drop_index('ix_questions_user_id_created_at', table_name='questions')
    op.drop_table('questions')
    op.drop_index('uq_passages_document_id_ordinal', table_name='passages')
    op.drop_index('ix_passages_tsv', table_name='passages', postgresql_using='gin')
    op.drop_index('ix_passages_section_id', table_name='passages')
    op.drop_index('ix_passages_embedding', table_name='passages', postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.drop_table('passages')
    op.drop_index('uq_pages_document_id_page_number', table_name='pages')
    op.drop_table('pages')
    op.drop_index(op.f('ix_ingestion_runs_source_key'), table_name='ingestion_runs')
    op.drop_table('ingestion_runs')
    op.drop_table('users')
    op.drop_index(op.f('ix_documents_corpus'), table_name='documents')
    op.drop_table('documents')
