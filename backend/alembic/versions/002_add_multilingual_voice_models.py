"""Add multilingual voice models

Revision ID: 002
Revises: 001
Create Date: 2024-01-20 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create conversation_history table
    op.create_table(
        'conversation_history',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('conversation_id', sa.String(36), unique=True, nullable=False),
        sa.Column('scenario_id', sa.String(50), sa.ForeignKey('scenarios.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.String(50), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('language', sa.String(5), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_conversation_history_id', 'conversation_history', ['id'])
    op.create_index('ix_conversation_history_conversation_id', 'conversation_history', ['conversation_id'])
    op.create_index('ix_conversation_history_scenario_id', 'conversation_history', ['scenario_id'])
    
    # Create conversation_messages table
    op.create_table(
        'conversation_messages',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('conversation_id', sa.Integer(), sa.ForeignKey('conversation_history.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_conversation_messages_id', 'conversation_messages', ['id'])
    op.create_index('ix_conversation_messages_conversation_id', 'conversation_messages', ['conversation_id'])
    
    # Create voice_preferences table
    op.create_table(
        'voice_preferences',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.String(50), sa.ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False),
        sa.Column('preferred_language', sa.String(5), nullable=False, server_default='en'),
        sa.Column('voice_input_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('voice_output_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('speech_speed', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('offline_models_downloaded', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_voice_preferences_id', 'voice_preferences', ['id'])


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('voice_preferences')
    op.drop_table('conversation_messages')
    op.drop_table('conversation_history')
