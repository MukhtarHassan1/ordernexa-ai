"""Optional voice operations. Independent of transaction/ERP authority.

Only minimal operational metadata is retained; provider transcripts, recordings,
raw customer phone numbers and payment details are intentionally not stored.
"""
from datetime import UTC, datetime
from uuid import UUID, uuid4
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class VoiceCall(Base):
    __tablename__ = 'voice_calls'
    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    request_key: Mapped[str | None] = mapped_column(String(100), unique=True)
    request_hash: Mapped[str | None] = mapped_column(String(64))
    provider_call_id: Mapped[str | None] = mapped_column(String(180), unique=True)
    transaction_public_id: Mapped[str | None] = mapped_column(String(32))
    direction: Mapped[str] = mapped_column(String(15), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    destination_digest: Mapped[str | None] = mapped_column(String(64))
    destination_last4: Mapped[str | None] = mapped_column(String(4))
    outcome: Mapped[str | None] = mapped_column(String(60))
    last_error: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class VoiceEvent(Base):
    __tablename__ = 'voice_events'
    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    event_key: Mapped[str] = mapped_column(String(90), nullable=False, unique=True)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_call_id: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(45), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class VoiceSlot(Base):
    """A simple transaction-safe internal appointment calendar for the demo.
    No Google/Microsoft Calendar synchronization is claimed.
    """
    __tablename__ = 'voice_slots'
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    service_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='AVAILABLE')
    booking_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), unique=True)
    booking_key: Mapped[str | None] = mapped_column(String(100), unique=True)
    booking_hash: Mapped[str | None] = mapped_column(String(64))
    caller_alias: Mapped[str | None] = mapped_column(String(80))
    caller_phone_last4: Mapped[str | None] = mapped_column(String(4))
    provider_call_id: Mapped[str | None] = mapped_column(String(180))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    booked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
