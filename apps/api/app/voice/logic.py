"""Pure voice safety, normalization and provider boundary functions."""
from __future__ import annotations
import hashlib
import hmac
import re
from datetime import datetime, timezone
from typing import Any

import httpx

E164 = re.compile(r'^\+[1-9][0-9]{7,14}$')
TXN = re.compile(r'^TXN-[0-9]{4}-[0-9]{6}$')


def normalize_spoken_transaction_reference(value: str) -> str:
    """Canonicalize exact spoken characters, but never guess missing zeroes.

    Accepts separators and pauses from speech transcription such as
    'T X N 2026 0 0 0 0 0 3'. Any missing/extra digit remains invalid.
    Validation must happen before making a data lookup or review request.
    """
    if not isinstance(value, str) or not (10 <= len(value.strip()) <= 64):
        raise ValueError('Provide an exact transaction reference: TXN-YYYY-NNNNNN.')
    raw = value.strip().upper()
    if not re.fullmatch(r'[A-Z0-9.\s-]+', raw):
        raise ValueError('Transaction reference contains unsupported characters.')
    compact = re.sub(r'[.\s-]+', '', raw)
    if not re.fullmatch(r'TXN[0-9]{10}', compact):
        raise ValueError('Reference must contain TXN, four year digits and exactly six reference digits; do not infer zeroes.')
    return f'TXN-{compact[3:7]}-{compact[7:]}'

TERMINAL = {'ended', 'failed', 'rejected', 'uncertain'}
SAFE_CALL_STATUSES = {'scheduled', 'queued', 'ringing', 'in-progress', 'forwarding', 'ended'}


def validate_provider_call_id(value: str) -> str:
    """Reject unresolved Vapi templates without claiming caller authentication."""
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{6,180}', value):
        raise ValueError('Provide a real provider call ID; check Vapi static-field expansion.')
    if value in {'call.id', 'call_id', 'call-id', 'unknown'}:
        raise ValueError('Unresolved or placeholder provider call ID.')
    return value


def normalize_number(raw: str) -> str:
    value = raw.strip()
    if not E164.fullmatch(value):
        raise ValueError('Use E.164, e.g. +15551234567, for a consented test number.')
    return value


def phone_digest(number: str, secret: str) -> str:
    if len(secret) < 32:
        raise ValueError('Configure a 32+ character voice secret before storing phone hashes.')
    return hmac.new(secret.encode(), number.encode(), hashlib.sha256).hexdigest()


def parse_iso(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Appointment times must specify a timezone.')
    return parsed.astimezone(timezone.utc)


def redacted_call(row) -> dict:
    return {'id': str(row.id), 'provider_call_id': row.provider_call_id,
            'direction': row.direction, 'status': row.status,
            'transaction_public_id': row.transaction_public_id,
            'destination_last4': row.destination_last4,
            'outcome': row.outcome, 'last_error': row.last_error,
            'created_at': row.created_at.isoformat() if row.created_at else None}


def safe_message(event: dict[str, Any]) -> tuple[str, str, str, str] | None:
    """Extract only operational metadata. Never copy transcripts or audio URLs."""
    if not isinstance(event, dict):
        raise ValueError('Expected a JSON voice event object.')
    message = event.get('message')
    if not isinstance(message, dict):
        raise ValueError('Expected a Vapi server message object.')
    kind = message.get('type')
    if kind not in {'status-update', 'end-of-call-report'}:
        return None
    call = message.get('call')
    external_id = call.get('id') if isinstance(call, dict) else None
    if not isinstance(external_id, str) or not (6 <= len(external_id) <= 180):
        raise ValueError('Missing provider call reference.')
    if kind == 'status-update':
        status = message.get('status')
        if status not in SAFE_CALL_STATUSES:
            raise ValueError('Unknown call status.')
        return external_id, kind, status, ''
    # End-of-call-report may contain transcript and recording; do not persist them.
    raw_reason = message.get('endedReason', '')
    reason = re.sub(r'[^a-zA-Z0-9_\-]', '_', raw_reason)[:60] if isinstance(raw_reason, str) else ''
    return external_id, kind, 'ended', reason


async def send_vapi_call(*, token: str, assistant_id: str, phone_number_id: str,
                         destination: str, reference: str | None = None,
                         transport: httpx.AsyncBaseTransport | None = None) -> str:
    """Calls provider once. Caller is responsible for durable write-before-send.

    No automatic HTTP retries: a timeout might mean the call started remotely.
    """
    if not token or not assistant_id or not phone_number_id:
        raise ValueError('Vapi credentials, assistant and imported number are required.')
    payload: dict = {'assistantId': assistant_id, 'phoneNumberId': phone_number_id,
                     'customer': {'number': normalize_number(destination)}}
    if reference:
        if not TXN.fullmatch(reference):
            raise ValueError('Invalid OrderNexa reference.')
        payload['assistantOverrides'] = {'variableValues': {'transaction_public_id': reference}}
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0), transport=transport) as client:
        res = await client.post('https://api.vapi.ai/call', json=payload,
                                headers={'Authorization': f'Bearer {token}',
                                         'Content-Type': 'application/json'})
        res.raise_for_status()
        data = res.json()
    call_id = data.get('id') if isinstance(data, dict) else None
    if not isinstance(call_id, str) or not 6 <= len(call_id) <= 180:
        raise ValueError('Provider response did not contain a valid call ID; reconcile in Vapi logs.')
    return call_id
