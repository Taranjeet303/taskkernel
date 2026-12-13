"""baseline existing database

Revision ID: 33a6b124c3f2
Revises:
Create Date: 2026-11-20 19:29:58.360592
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '33a6b124c3f2'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # 1. Create scripts table
    op.create_table(
        'scripts',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('source', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # 2. Create executions table
    op.create_table(
        'executions',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('script_id', sa.Uuid(), nullable=False),
        sa.Column(
            'status',
            sa.Enum(
                'SUBMITTED',
                'RUNNING',
                'SUCCEEDED',
                'FAILED',
                name='executionstatus'
            ),
            nullable=False
        ),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_line', sa.Integer(), nullable=True),
        sa.Column('error_col', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['script_id'], ['scripts.id'])
    )

    # 3. Create execution_logs table
    op.create_table(
        'execution_logs',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('execution_id', sa.Uuid(), nullable=False),
        sa.Column('step', sa.String(255), nullable=False),
        sa.Column('event_type', sa.String(50), nullable=False),
        sa.Column('name', sa.String(255), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('line', sa.Integer(), nullable=True),
        sa.Column('col', sa.Integer(), nullable=True),
        sa.Column('args', postgresql.JSONB(), nullable=True),
        sa.Column('result_summary', postgresql.JSONB(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('sequence', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(
            ['execution_id'], ['executions.id']
        )
    )


def downgrade() -> None:

    op.drop_table('execution_logs')
    op.drop_table('executions')
    op.drop_table('scripts')

    sa.Enum(name='executionstatus').drop(
        op.get_bind(),
        checkfirst=True
    )