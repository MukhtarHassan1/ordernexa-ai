"""Opt-in Vapi calling, authenticated provider events and safe receptionist slots.

This adds to OrderNexa's existing review-only voice contract; it does not
introduce automatic ERP mutations, unsolicited calling or paid provider calls.
"""
from __future__ import annotations
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
import hashlib
import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from app.automation.jobs import canonical_hash, verify_webhook_secret
from app.core.config import settings
from app.core.security import DemoPrincipal, require_operator
from app.db.session import get_db
from app.models.voice_studio import VoiceCall, VoiceEvent, VoiceSlot
from app.models.transaction import Transaction
from app.voice.logic import normalize_number, phone_digest, safe_message, redacted_call, parse_iso, TERMINAL, normalize_spoken_transaction_reference, validate_provider_call_id

router = APIRouter(prefix='/voice/studio', tags=['voice studio'])


def operator_only(principal: DemoPrincipal):
    if principal.role not in {'ADMIN', 'OPERATIONS_MANAGER', 'SALES_MANAGER'}:
        raise HTTPException(403, 'Voice operations require an authorized operator.')


def secret_only(value: str | None):
    if not verify_webhook_secret(value, settings.voice_server_secret):
        raise HTTPException(403, 'Invalid or unconfigured voice webhook credentials.')


class OutboundRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request_key: str = Field(min_length=12, max_length=100, pattern=r'^[a-zA-Z0-9_.:-]+$')
    destination: str = Field(min_length=9, max_length=16)
    transaction_public_id: str | None = Field(default=None, pattern=r'^TXN-[0-9]{4}-[0-9]{6}$')
    consent_confirmed: bool = False

    @field_validator('destination')
    @classmethod
    def check_number(cls, v):
        return normalize_number(v)


class SlotInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    start_at: datetime
    duration_minutes: int = Field(default=30, ge=10, le=120)
    service_name: str = Field(min_length=3, max_length=80)

    @field_validator('start_at')
    @classmethod
    def aware(cls, v):
        if v.tzinfo is None:
            raise ValueError('Appointment must include timezone.')
        return v.astimezone(UTC)


class BookSlot(BaseModel):
    model_config = ConfigDict(extra='forbid')
    booking_key: str = Field(min_length=12, max_length=100, pattern=r'^[a-zA-Z0-9_.:-]+$')
    start_at: datetime
    caller_alias: str = Field(min_length=2, max_length=80)
    caller_phone_last4: str = Field(pattern=r'^[0-9]{4}$')
    call_id: str = Field(min_length=6, max_length=180)
    customer_confirmed: bool = False

    @field_validator('call_id')
    @classmethod
    def trusted_call_id_format(cls, value):
        return validate_provider_call_id(value)

    @field_validator('start_at')
    @classmethod
    def aware(cls, v):
        if v.tzinfo is None:
            raise ValueError('Appointment must include timezone.')
        return v.astimezone(UTC)


class TransactionStatusLookup(BaseModel):
    """Model-generated POST body replaces fragile Liquid URL substitution."""
    model_config = ConfigDict(extra='forbid')
    transaction_public_id: str = Field(min_length=10, max_length=64)

    @field_validator('transaction_public_id', mode='before')
    @classmethod
    def canonical_reference(cls, value):
        return normalize_spoken_transaction_reference(value)


@router.post('/status-lookup')
async def status_lookup(data: TransactionStatusLookup,
                        x_ordernexa_voice_secret: str | None = Header(default=None),
                        db: AsyncSession = Depends(get_db)):
    """Coarse status only; no prices, private details or write authority."""
    secret_only(x_ordernexa_voice_secret)
    from app.api.routes.automation import voice_status
    result = await voice_status(data.transaction_public_id, x_ordernexa_voice_secret, db)
    return {'transaction_public_id': data.transaction_public_id, **result}


class ConfirmedVoiceAction(BaseModel):
    """A low-friction Vapi tool: server creates the event fingerprint, not the LLM."""
    model_config = ConfigDict(extra='forbid')
    call_id: str = Field(min_length=6, max_length=180)
    transaction_public_id: str = Field(pattern=r'^TXN-[0-9]{4}-[0-9]{6}$')
    request_type: str
    request_note: str = Field(min_length=8, max_length=1500)
    caller_confirmed: bool = False

    @field_validator('call_id')
    @classmethod
    def trusted_call_id_format(cls, value):
        return validate_provider_call_id(value)

    @field_validator('transaction_public_id', mode='before')
    @classmethod
    def canonical_reference(cls, value):
        return normalize_spoken_transaction_reference(value)

    @field_validator('request_type')
    @classmethod
    def request_kind(cls, v):
        if v not in {'CALLBACK', 'DELIVERY_CHANGE', 'QUANTITY_CHANGE', 'GENERAL_QUERY'}:
            raise ValueError('Only reviewable requests are supported.')
        return v


@router.post('/action-request', status_code=202)
async def confirmed_action(data: ConfirmedVoiceAction,
                           x_ordernexa_voice_secret: str | None = Header(default=None),
                           db: AsyncSession = Depends(get_db)):
    secret_only(x_ordernexa_voice_secret)
    if not data.caller_confirmed:
        raise HTTPException(422, 'Caller must confirm the request before it enters human review.')
    # Idempotency is stable for identical retries. The original guarded handler
    # still applies all transaction and review-only rules.
    from app.automation.contracts import VoiceChangeIn
    from app.api.routes.automation import voice_change
    action_hash = canonical_hash({'call': data.call_id, 'tx': data.transaction_public_id,
                                  'type': data.request_type, 'note': data.request_note})
    event = VoiceChangeIn(event_id='vapi-action-' + action_hash[:48],
        call_id=data.call_id, transaction_public_id=data.transaction_public_id,
        request_type=data.request_type, request_note=data.request_note)
    return await voice_change(event, x_ordernexa_voice_secret, db)


@router.get('/readiness')
async def readiness(principal: DemoPrincipal = Depends(require_operator)):
    operator_only(principal)
    return {'voice_secret_configured': len(settings.voice_server_secret) >= 32,
            'vapi_key_configured': bool(settings.vapi_api_key),
            'assistant_configured': bool(settings.vapi_assistant_id),
            'imported_outbound_number_configured': bool(settings.vapi_phone_number_id),
            'outbound_enabled': settings.voice_outbound_enabled,
            'allowlisted_recipients': len([v for v in settings.voice_outbound_allowlist.split(',') if v.strip()]),
            'appointments_enabled': settings.voice_appointments_enabled,
            'live_provider_verified': False, # Real calls require owner test evidence.
            'warning': 'Configuration is not proof of a completed provider call.'}


@router.post('/outbound', status_code=202)
async def outbound(data: OutboundRequest, db: AsyncSession = Depends(get_db),
                   principal: DemoPrincipal = Depends(require_operator)):
    operator_only(principal)
    if not data.consent_confirmed:
        raise HTTPException(422, 'Obtain recipient consent before placing test calls.')
    if not settings.voice_outbound_enabled:
        raise HTTPException(409, 'Outbound calls disabled. Enable explicitly after provider setup.')
    allowed = {v.strip() for v in settings.voice_outbound_allowlist.split(',') if v.strip()}
    if data.destination not in allowed or not allowed:
        raise HTTPException(403, 'Destination is not a permitted, consented test recipient.')
    if not (settings.vapi_api_key and settings.vapi_assistant_id and settings.vapi_phone_number_id):
        raise HTTPException(503, 'Vapi outbound configuration incomplete.')
    try:
        destination_hash = phone_digest(data.destination, settings.voice_server_secret)
    except ValueError:
        raise HTTPException(503, 'Voice secret not configured.') from None
    hash_value = canonical_hash({'destination_digest': destination_hash, 'reference': data.transaction_public_id})
    existing_request = await db.scalar(select(VoiceCall).where(VoiceCall.request_key == data.request_key))
    if existing_request:
        if existing_request.request_hash != hash_value:
            raise HTTPException(409, 'Request key was reused with different call parameters.')
        return {'created': False, 'call': redacted_call(existing_request),
                'notice': 'Previous call request retained. Never auto-redial; inspect Vapi first.'}
    if data.transaction_public_id and not await db.scalar(select(Transaction.id).where(Transaction.public_id == data.transaction_public_id)):
        raise HTTPException(404, 'No matching OrderNexa reference.')
    # Restrict rapid duplicate calling even if the browser creates new request keys.
    # Serialize per test-recipient number using a database advisory transaction lock.
    await db.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key': int(destination_hash[:12], 16)})
    recent = await db.scalar(select(VoiceCall.id).where(
        VoiceCall.destination_digest == destination_hash,
        VoiceCall.status.in_(['REQUESTING','QUEUED','RINGING','IN-PROGRESS','UNCERTAIN']),
        VoiceCall.created_at >= datetime.now(UTC) - timedelta(minutes=20)).limit(1))
    if recent:
        raise HTTPException(409, 'Another call to this number is active or uncertain. Inspect provider logs first.')
    # Atomic reservation prevents duplicate external calls on double-click/repeated HTTP requests.
    stmt = pg_insert(VoiceCall).values(id=uuid4(), request_key=data.request_key, request_hash=hash_value,
        transaction_public_id=data.transaction_public_id, direction='outbound', status='REQUESTING',
        destination_digest=destination_hash, destination_last4=data.destination[-4:])
    stmt = stmt.on_conflict_do_nothing(index_elements=['request_key']).returning(VoiceCall.id)
    new_id = (await db.execute(stmt)).scalar_one_or_none()
    row = await db.scalar(select(VoiceCall).where(VoiceCall.request_key == data.request_key))
    if row is None:
        raise HTTPException(503, 'Concurrent request pending; retry status lookup.')
    if row.request_hash != hash_value:
        raise HTTPException(409, 'Request key was reused with different call parameters.')
    await db.commit()
    if new_id is None:
        return {'created': False, 'call': redacted_call(row),
                'notice': 'Previous call request retained. Never auto-redial; inspect Vapi first.'}
    from app.voice.logic import send_vapi_call
    try:
        external_id = await send_vapi_call(token=settings.vapi_api_key,
            assistant_id=settings.vapi_assistant_id, phone_number_id=settings.vapi_phone_number_id,
            destination=data.destination, reference=data.transaction_public_id)
    except httpx.HTTPStatusError as exc:
        # 4xx is rejected, 5xx is uncertain because provider may have accepted.
        row.status = 'REJECTED' if 400 <= exc.response.status_code < 500 else 'UNCERTAIN'
        row.last_error = f'Provider HTTP {exc.response.status_code}; verify in Vapi logs.'
    except (httpx.RequestError, ValueError) as exc:
        row.status = 'UNCERTAIN'
        row.last_error = 'Provider response uncertain; verify in Vapi logs before retrying.'
    else:
        row.provider_call_id = external_id
        row.status = 'QUEUED'
    await db.commit()
    return {'created': True, 'call': redacted_call(row),
            'notice': 'Queued does not prove the phone rang or connected. Confirm in Vapi Logs → Calls.'}


@router.get('/calls')
async def calls(principal: DemoPrincipal = Depends(require_operator), db: AsyncSession = Depends(get_db)):
    operator_only(principal)
    rows = (await db.execute(select(VoiceCall).order_by(VoiceCall.created_at.desc()).limit(50))).scalars().all()
    return {'items': [redacted_call(r) for r in rows]}


@router.post('/vapi/events', status_code=202)
async def vapi_events(request: Request, x_ordernexa_voice_secret: str | None = Header(default=None),
                      db: AsyncSession = Depends(get_db)):
    secret_only(x_ordernexa_voice_secret)
    raw = await request.body()
    if len(raw) > 750_000:
        raise HTTPException(413, 'Voice webhook exceeded allowed size.')
    try:
        event = json.loads(raw)
        extracted = safe_message(event)
    except (json.JSONDecodeError, ValueError, TypeError):
        raise HTTPException(400, 'Malformed voice webhook.') from None
    if extracted is None:
        return {'accepted': False, 'reason': 'Unsupported event safely ignored.'}
    provider_id, kind, status, outcome = extracted
    fingerprint = canonical_hash({'id': provider_id, 'kind': kind, 'status': status, 'outcome': outcome})
    event_key = 'evt-' + fingerprint
    stmt = pg_insert(VoiceEvent).values(id=uuid4(), event_key=event_key,
        payload_hash=fingerprint, provider_call_id=provider_id, kind=kind)
    created = (await db.execute(stmt.on_conflict_do_nothing(index_elements=['event_key'])
                                .returning(VoiceEvent.id))).scalar_one_or_none()
    if created is None:
        await db.commit()
        return {'accepted': True, 'duplicate': True}
    row = await db.scalar(select(VoiceCall).where(VoiceCall.provider_call_id == provider_id).with_for_update())
    if row is None:
        # Inbound calls were not initiated by our API, so create a minimal record.
        result = await db.execute(pg_insert(VoiceCall).values(id=uuid4(),
            provider_call_id=provider_id, direction='inbound', status=status.upper(), outcome=outcome or None)
            .on_conflict_do_nothing(index_elements=['provider_call_id']).returning(VoiceCall.id))
        if result.scalar_one_or_none() is None:
            row = await db.scalar(select(VoiceCall).where(VoiceCall.provider_call_id == provider_id).with_for_update())
    if row is not None:
        if row.status.lower() not in TERMINAL:
            row.status = status.upper()
        if kind == 'end-of-call-report' and outcome:
            row.outcome = outcome
    await db.commit()
    return {'accepted': True, 'duplicate': False}


@router.post('/slots', status_code=201)
async def add_slot(data: SlotInput, principal: DemoPrincipal = Depends(require_operator),
                   db: AsyncSession = Depends(get_db)):
    operator_only(principal)
    if data.start_at < datetime.now(UTC) + timedelta(minutes=2):
        raise HTTPException(422, 'Slot must start in the future.')
    # A shared, single-calendar advisory transaction lock avoids concurrent overlapping slots.
    await db.execute(text('SELECT pg_advisory_xact_lock(20261023)'))
    existing = (await db.execute(select(VoiceSlot).where(
        VoiceSlot.start_at < data.start_at + timedelta(minutes=data.duration_minutes),
        VoiceSlot.start_at >= data.start_at - timedelta(minutes=120)).with_for_update())).scalars().all()
    if any(item.start_at + timedelta(minutes=item.duration_minutes) > data.start_at for item in existing):
        raise HTTPException(409, 'Slot overlaps an existing slot.')
    row = VoiceSlot(start_at=data.start_at, duration_minutes=data.duration_minutes,
                    service_name=data.service_name, status='AVAILABLE')
    db.add(row)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, 'Duplicate slot.') from None
    return {'created': True, 'start_at': data.start_at.isoformat(), 'service_name': data.service_name}


@router.get('/availability')
async def availability(x_ordernexa_voice_secret: str | None = Header(default=None),
                       db: AsyncSession = Depends(get_db)):
    secret_only(x_ordernexa_voice_secret)
    if not settings.voice_appointments_enabled:
        raise HTTPException(409, 'Receptionist bookings are disabled.')
    horizon = datetime.now(UTC) + timedelta(days=30)
    rows = (await db.execute(select(VoiceSlot).where(VoiceSlot.status == 'AVAILABLE',
            VoiceSlot.start_at > datetime.now(UTC), VoiceSlot.start_at < horizon)
            .order_by(VoiceSlot.start_at).limit(20))).scalars().all()
    return {'timezone': 'UTC', 'slots': [{'start_at': r.start_at.isoformat(),
             'duration_minutes': r.duration_minutes, 'service_name': r.service_name} for r in rows],
            'notice': 'Times are UTC. Confirm the exact date and time with the caller.'}


@router.post('/book', status_code=201)
async def book(data: BookSlot, x_ordernexa_voice_secret: str | None = Header(default=None),
               db: AsyncSession = Depends(get_db)):
    secret_only(x_ordernexa_voice_secret)
    if not settings.voice_appointments_enabled:
        raise HTTPException(409, 'Receptionist bookings are disabled.')
    if not data.customer_confirmed:
        raise HTTPException(422, 'Caller must explicitly confirm the selected slot.')
    if data.start_at < datetime.now(UTC):
        raise HTTPException(422, 'Cannot book past appointments.')
    digest = canonical_hash({'key': data.booking_key, 'slot': data.start_at,
                             'alias': data.caller_alias, 'last4': data.caller_phone_last4,
                             'call': data.call_id})
    # Serialize bookings from one call even if a model mistakenly changes its
    # booking_key; replays with a DIFFERENT key must not create a second booking.
    # The PostgreSQL advisory lock is transaction-scoped and released at commit.
    call_lock = int.from_bytes(hashlib.sha256(('voice-book:' + data.call_id).encode()).digest()[:8],
                               'big', signed=True)
    await db.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key': call_lock})
    previous = await db.scalar(select(VoiceSlot).where(VoiceSlot.booking_key == data.booking_key))
    if previous:
        if previous.booking_hash != digest:
            raise HTTPException(409, 'Booking key was reused with different details.')
        return {'booked': True, 'created': False, 'booking_id': str(previous.booking_id),
                'start_at': previous.start_at.isoformat(), 'timezone': 'UTC'}
    # Preserve one booking per provider call, not merely one per booking_key.
    # Previously a call could book multiple distinct slots with different keys.
    prior_for_call = await db.scalar(select(VoiceSlot).where(
        VoiceSlot.provider_call_id == data.call_id,
        VoiceSlot.status == 'BOOKED').limit(1))
    if prior_for_call:
        raise HTTPException(409, 'This call already has a booking; a human must handle another appointment.')
    row = await db.scalar(select(VoiceSlot).where(VoiceSlot.start_at == data.start_at).with_for_update())
    if row and row.status == 'BOOKED' and row.booking_key == data.booking_key:
        if row.booking_hash != digest:
            raise HTTPException(409, 'Booking key was reused with different details.')
        return {'booked': True, 'created': False, 'booking_id': str(row.booking_id),
                'start_at': row.start_at.isoformat(), 'timezone': 'UTC'}
    if not row or row.status != 'AVAILABLE':
        raise HTTPException(409, 'That time is no longer available. Offer another slot.')
    row.status = 'BOOKED'
    row.booking_id = uuid4()
    row.booking_key = data.booking_key
    row.booking_hash = digest
    row.caller_alias = data.caller_alias
    row.caller_phone_last4 = data.caller_phone_last4
    row.provider_call_id = data.call_id
    row.booked_at = datetime.now(UTC)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, 'Concurrent booking detected. Check existing booking before retrying.') from None
    return {'booked': True, 'created': True, 'booking_id': str(row.booking_id),
            'start_at': row.start_at.isoformat(), 'timezone': 'UTC',
            'notice': 'Booked in OrderNexa internal calendar; no external calendar/email confirmation was sent.'}


@router.get('/slots')
async def slots(principal: DemoPrincipal = Depends(require_operator), db: AsyncSession = Depends(get_db)):
    operator_only(principal)
    rows = (await db.execute(select(VoiceSlot).where(VoiceSlot.start_at >= datetime.now(UTC) - timedelta(days=1))
             .order_by(VoiceSlot.start_at).limit(100))).scalars().all()
    return {'items': [{'start_at': r.start_at.isoformat(), 'duration_minutes': r.duration_minutes,
                       'service_name': r.service_name, 'status': r.status,
                       'booking_id': str(r.booking_id) if r.booking_id else None,
                       'caller_alias': r.caller_alias, 'caller_phone_last4': r.caller_phone_last4}
                      for r in rows]}
