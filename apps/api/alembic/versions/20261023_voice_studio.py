"""Additive voice events/calls and internal receptionist booking slots.

Revision ID: 20261023_voice
Revises: 20261002_hardening
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = '20261023_voice'
down_revision = '20261002_hardening'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('voice_calls',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('request_key', sa.String(100), unique=True),
        sa.Column('request_hash', sa.String(64)),
        sa.Column('provider_call_id', sa.String(180), unique=True),
        sa.Column('transaction_public_id', sa.String(32)),
        sa.Column('direction', sa.String(15), nullable=False),
        sa.Column('status', sa.String(32), nullable=False),
        sa.Column('destination_digest', sa.String(64)),
        sa.Column('destination_last4', sa.String(4)),
        sa.Column('outcome', sa.String(60)),
        sa.Column('last_error', sa.String(120)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table('voice_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('event_key', sa.String(90), nullable=False, unique=True),
        sa.Column('payload_hash', sa.String(64), nullable=False),
        sa.Column('provider_call_id', sa.String(180), nullable=False),
        sa.Column('kind', sa.String(45), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_voice_events_provider_call_id', 'voice_events', ['provider_call_id'])
    op.create_table('voice_slots',
        sa.Column('start_at', sa.DateTime(timezone=True), primary_key=True),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('service_name', sa.String(80), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('booking_id', postgresql.UUID(as_uuid=True), unique=True),
        sa.Column('booking_key', sa.String(100), unique=True),
        sa.Column('booking_hash', sa.String(64)),
        sa.Column('caller_alias', sa.String(80)),
        sa.Column('caller_phone_last4', sa.String(4)),
        sa.Column('provider_call_id', sa.String(180)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('booked_at', sa.DateTime(timezone=True)),
    )

def downgrade():
    op.drop_table('voice_slots')
    op.drop_index('ix_voice_events_provider_call_id', table_name='voice_events')
    op.drop_table('voice_events')
    op.drop_table('voice_calls')
