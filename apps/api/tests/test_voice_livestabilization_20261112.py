"""Offline regression coverage for November 2026 voice live-test fixes.

No provider calls, network traffic, database writes or credentials are required.
"""
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.voice.logic import normalize_spoken_transaction_reference, safe_message
from app.api.routes.voice_studio import (
    TransactionStatusLookup, ConfirmedVoiceAction, BookSlot, book, status_lookup
)
from app.core.config import settings


@pytest.mark.parametrize('spoken, expected', [
    ('TXN-2026-000003','TXN-2026-000003'),
    ('txn 2026 000003','TXN-2026-000003'),
    ('T X N 2026 0 0 0 0 0 3','TXN-2026-000003'),
    ('TXN.2026.0.0.0.0.0.3', 'TXN-2026-000003'),
])
def test_exact_reference_normalization(spoken, expected):
    assert normalize_spoken_transaction_reference(spoken) == expected
    assert TransactionStatusLookup(transaction_public_id=spoken).transaction_public_id == expected


@pytest.mark.parametrize('invalid', [
    'TXN-2026-00003',    # missing 0: do not silently pad
    'TXN-2026-0000003',  # extra digit: do not truncate
    'TXN-2023-000003?',
    'TXN-2026-000003 extra',
    '',
])
def test_missing_or_extra_digits_fail_closed(invalid):
    with pytest.raises(ValueError):
        normalize_spoken_transaction_reference(invalid)
    with pytest.raises(ValidationError):
        TransactionStatusLookup(transaction_public_id=invalid)


def test_action_request_accepts_separator_normalization_but_not_invented_digits():
    base = dict(call_id='vapi-call-123456', request_type='DELIVERY_CHANGE',
                request_note='Change requested date to November 12, 2026; review only.',
                caller_confirmed=True)
    a=ConfirmedVoiceAction(transaction_public_id='T X N 2026 0 0 0 0 0 3',**base)
    assert a.transaction_public_id == 'TXN-2026-000003'
    with pytest.raises(ValidationError):
        ConfirmedVoiceAction(transaction_public_id='TXN-2026-00003',**base)
    with pytest.raises(ValidationError):
        ConfirmedVoiceAction(transaction_public_id='TXN-2026-000003',
                            **(base | {'request_type':'change delivery date'}))


@pytest.mark.asyncio
async def test_status_lookup_post_preserves_legacy_privacy_response(monkeypatch):
    secret='offline-test-voice-secret-12345678901234567890'
    monkeypatch.setattr(settings, 'voice_server_secret',secret)
    db=SimpleNamespace(scalar=AsyncMock(return_value=SimpleNamespace(status='APPROVAL_REQUIRED')))
    result=await status_lookup(TransactionStatusLookup(transaction_public_id='TXN 2026 000003'),
                               secret, db)
    assert result['transaction_public_id']=='TXN-2026-000003'
    assert result['found'] is True
    assert result['safe_status']=='IN_REVIEW'
    assert all(field not in result for field in ('customer_name','price','delivery_date'))
    with pytest.raises(HTTPException) as err:
        await status_lookup(TransactionStatusLookup(transaction_public_id='TXN-2026-000003'), 'wrong', db)
    assert err.value.status_code==403


@pytest.mark.asyncio
async def test_one_booking_per_provider_call_rejects_new_booking_key(monkeypatch):
    secret='offline-test-voice-secret-12345678901234567890'
    monkeypatch.setattr(settings, 'voice_server_secret',secret)
    monkeypatch.setattr(settings, 'voice_appointments_enabled', True)
    db=SimpleNamespace(execute=AsyncMock())
    db.scalar=AsyncMock(side_effect=[None, SimpleNamespace(booking_key='previous-key')])
    data=BookSlot(booking_key='different-qa-key-123456',
                  start_at=datetime.now(UTC)+timedelta(days=3),
                  caller_alias='QA Customer', caller_phone_last4='1234',
                  call_id='vapi-call-123456', customer_confirmed=True)
    with pytest.raises(HTTPException) as err:
        await book(data, secret, db)
    assert err.value.status_code==409
    assert 'already has a booking' in err.value.detail
    assert db.scalar.await_count==2


def test_malformed_webhook_array_is_validation_error_not_server_crash():
    with pytest.raises(ValueError):
        safe_message([{'message':{'type':'status-update'}}])


def test_vapi_tool_contract_stays_four_and_gateway_restricts_access():
    root=Path(__file__).resolve().parents[3]
    contract=json.loads((root/'integrations/vapi/OrderNexa_Vapi_Tool_Contracts.json').read_text())
    assert len(contract['tools'])==4
    first=next(t for t in contract['tools'] if t['name']=='ordernexa_status_lookup')
    assert first['method']=='POST'
    assert first['path']=='/api/v1/voice/studio/status-lookup'
    import runpy
    gateway=runpy.run_path(str(root/'scripts/voice-public-gateway.py'), run_name='test_only')
    assert ('POST', '/api/v1/voice/studio/status-lookup') in gateway['ALLOWED']
    assert ('GET', '/api/v1/transactions') not in gateway['ALLOWED']


def test_unexpanded_vapi_call_id_rejected_before_any_database_write():
    from app.voice.logic import validate_provider_call_id
    assert validate_provider_call_id('vapi-12345-abcdef')=='vapi-12345-abcdef'
    for bad in ('{{call.id}}', 'call.id', 'unknown'):
        with pytest.raises(ValueError):
            validate_provider_call_id(bad)
    with pytest.raises(ValidationError):
        BookSlot(booking_key='qa-booking-12345',
                 start_at=datetime.now(UTC)+timedelta(days=1),
                 caller_alias='Test', caller_phone_last4='1234',
                 call_id='{{call.id}}', customer_confirmed=True)
