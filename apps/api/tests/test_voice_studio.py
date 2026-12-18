"""Offline voice acceptance: never contacts a provider or a real database."""
import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock
import json
import pytest
import httpx

from app.voice.logic import normalize_number, phone_digest, safe_message, send_vapi_call, parse_iso


def test_phone_strict_consent_format():
    assert normalize_number(' +15551234567 ') == '+15551234567'
    for bad in ('1234567', '+000123456789', '+92 300 1234567', '+9999999999999999999'):
        with pytest.raises(ValueError): normalize_number(bad)


def test_no_plaintext_phone_hashes():
    token = 'this-is-a-dedicated-32-character-voice-secret'
    digest = phone_digest('+15551234567',token)
    assert '+15551234567' not in digest
    assert digest == phone_digest('+15551234567', token)
    assert digest != phone_digest('+15559876543', token)
    with pytest.raises(ValueError): phone_digest('+15551234567', 'bad')


def test_vapi_event_sanitizes_transcripts_and_audio():
    payload={'message':{'type':'end-of-call-report','call':{'id':'call-123456'},
             'endedReason':'customer-ended-call',
             'artifact':{'transcript':'private customer data', 'recordingUrl':'private'}}}
    result = safe_message(payload)
    assert result == ('call-123456','end-of-call-report','ended','customer-ended-call')
    assert 'private' not in repr(result)
    assert safe_message({'message':{'type':'transcript','call':{'id':'call-123456'},'transcript':'secret'}}) is None
    with pytest.raises(ValueError): safe_message({'message':{'type':'status-update','status':'arbitrary','call':{'id':'call-123456'}}})


def test_timezone_rules():
    assert parse_iso('2032-01-01T13:00:00+05:00').hour == 8
    with pytest.raises(ValueError):parse_iso('2032-01-01T13:00:00')


def test_vapi_one_call_payload_and_no_secret_in_body():
    seen=[]
    def transport(req):
        seen.append(req)
        return httpx.Response(201,json={'id':'vapi-call-12345'})
    r=asyncio.run(send_vapi_call(token='token-secret',assistant_id='asst1',phone_number_id='imported-num1',
        destination='+15551234567',reference='TXN-2026-000123',transport=httpx.MockTransport(transport)))
    assert r=='vapi-call-12345' and len(seen)==1
    body=json.loads(seen[0].content)
    assert body['customer']['number']=='+15551234567'
    assert body['assistantOverrides']['variableValues']['transaction_public_id']=='TXN-2026-000123'
    assert 'token-secret' not in seen[0].content.decode()
    assert seen[0].headers['Authorization']=='Bearer token-secret'


def test_provider_failure_never_silent_success():
    async def call():
        return await send_vapi_call(token='x',assistant_id='a',phone_number_id='p',
         destination='+15551234567',transport=httpx.MockTransport(lambda req:httpx.Response(401,json={'error':'unauthorized'})))
    with pytest.raises(httpx.HTTPStatusError):asyncio.run(call())


def test_booking_schema_requires_explicit_confirmation_and_timezone():
    # Isolate route schema from SQLAlchemy's asyncpg engine; no real database used.
    from app.api.routes.voice_studio import BookSlot, SlotInput, OutboundRequest
    time=datetime.now(UTC)+timedelta(days=1)
    model=BookSlot(booking_key='test-booking-12345',start_at=time,caller_alias='Demo User',
                   caller_phone_last4='4567',call_id='call-123456',customer_confirmed=True)
    assert model.customer_confirmed
    with pytest.raises(Exception): SlotInput(start_at=time.replace(tzinfo=None), service_name='Demo')
    with pytest.raises(Exception): OutboundRequest(request_key='bad key',destination='+15551234567')


def test_webhook_and_outbound_are_fail_closed_without_live_configuration():
    # API surface integration test: no network or database is touched.
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.routes.voice_studio import router
    from app.core.config import settings
    app = FastAPI()
    app.include_router(router, prefix='/api/v1')
    client = TestClient(app)
    denied = client.post('/api/v1/voice/studio/vapi/events', json={'message':{'type':'transcript'}})
    assert denied.status_code == 403
    denied = client.get('/api/v1/voice/studio/availability')
    assert denied.status_code == 403
    denied = client.post('/api/v1/voice/studio/book',json={})
    assert denied.status_code in (403, 422)
    with pytest.MonkeyPatch.context() as m:
        m.setattr(settings, 'voice_outbound_enabled', False)
        r=client.post('/api/v1/voice/studio/outbound',
            headers={'X-OrderNexa-Operator-Key':'test-operator-key-larger-than-24-chars'},
            json={'request_key':'test-call-key-123456', 'destination':'+15551234567',
                  'consent_confirmed':True})
        assert r.status_code in (403, 409)  # 403 if configured local operator role is read-only
