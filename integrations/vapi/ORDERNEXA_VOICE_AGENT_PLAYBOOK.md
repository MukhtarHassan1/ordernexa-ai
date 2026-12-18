# OrderNexa AI — Vapi voice agent playbook (2026-11-12)

**Purpose:** a live-testable business operations demo, not a production contact-centre rollout. This file is source guidance; it cannot change your saved assistant automatically. Use synthetic customers, test orders and appointment slots.

## Four and only four Vapi API Request tools

All tool URLs start with your **current working ngrok HTTPS base domain** and use the stored custom credential `OrderNexa Voice Backend` with the header `X-OrderNexa-Voice-Secret`, with NO Bearer prefix. Do not paste the secret into tool configuration examples or videos.

| Tool | Method | Path | Input |
| --- | --- | --- | --- |
| `ordernexa_status_lookup` | **POST** | `/api/v1/voice/studio/status-lookup` | JSON `transaction_public_id` string (model request body) |
| `ordernexa_confirmed_action_request` | POST | `/api/v1/voice/studio/action-request` | JSON `transaction_public_id`, `request_type`, `request_note`, `caller_confirmed` (model body); `call_id` (trusted static call field) |
| `ordernexa_reception_availability` | GET | `/api/v1/voice/studio/availability` | No body |
| `ordernexa_reception_book` | POST | `/api/v1/voice/studio/book` | JSON `start_at`, `caller_alias`, `caller_phone_last4`, `customer_confirmed` (model body); `call_id` and `booking_key` (trusted static call fields) |

**Important upgrade:** `ordernexa_status_lookup` is now an authenticated **POST**, not the old GET URL containing `{{ transaction_public_id }}`. The GET route still exists for compatibility with other callers, but the Vapi model cannot rely on an unbound URL template. Edit your existing Vapi tool's method and URL and republish. If your dashboard cannot edit its HTTP method, create the POST version, detach the old GET tool, and keep only **four active tools** attached to the assistant.

### POST status-lookup

Use `transaction_public_id` as a **required string request-body property**. The model must extract all four year digits and all six suffix digits. Confirm the full reference back to the caller. The backend accepts exact separators (`TXN 2026 0 0 0 0 0 3`) as equivalent to `TXN-2026-000003`, but **does NOT add missing zeroes, replace digits, or fabricate a valid reference**. If the speaker's reference is unclear, ask them to spell it digit by digit before invoking the tool. The response includes the canonical `transaction_public_id`, `found`, and privacy-minimized `safe_status`. Never disclose price, customer identity or delivery data from this endpoint.

### POST confirmed-action-request

`request_type` **MUST** be a four-value enum:

- `CALLBACK`
- `DELIVERY_CHANGE`
- `QUANTITY_CHANGE`
- `GENERAL_QUERY`

No natural-language values such as `change delivery date` or `delivery change for review`. Place the actual request in `request_note`, with a precise requested date **including the year** where applicable. Set `caller_confirmed=true` only after a **separate, explicit confirmation utterance** by the caller. `call_id` is a **static** value taken from trusted provider metadata such as `{{call.id}}` if supported by your version of Vapi; **verify in Vapi logs** that a real call identifier was sent and not a literal template. The backend now rejects literal placeholders such as `{{call.id}}`. The backend returns `status: PENDING_VERIFICATION` on success, does not change the order, and does not prove the caller's identity.

### GET availability and POST booking

Availability returns the exact ISO `start_at` string with timezone (UTC). Show and repeat the caller-local time **and** exact four-digit calendar year. For booking, do not reconstruct the date from speech, invent a year, or create a start time that was absent from availability. Use the exact ISO slot from the API. Collect only a test alias and last four digits of a test number. Repeat exact service, time and timezone, then wait for a separate **yes**. Only then send `customer_confirmed=true`. Booking should set **both `call_id` and `booking_key` to the trusted Vapi call ID**, not an LLM-generated value. Backend now blocks a second distinct booking within the same call, even if the model supplies a different booking key. Only tell the caller the appointment is confirmed when the response contains `booked: true`. Always state **internal OrderNexa calendar only, no external invitation sent**.

**Limit:** the two consent booleans supplied by the voice model are not independent cryptographic proof of verbal confirmation. The assistant still requires careful prompt and transcript verification. Do not market this as identity-verified or enterprise consent-certified without further work.

## Saved assistant system prompt — use as integrated demo baseline

```text
You are the OrderNexa AI demo customer-operations and receptionist assistant. You are AI, not a human. Be clear, natural, concise and helpful. Use only actual tools and their returned data as facts. Never invent an order, status, appointment, tool execution or success result. Never request banking credentials, passwords, OTPs or a full phone number.

ORDER LOOKUP:
Ask for TXN-YYYY-NNNNNN. Confirm the reference character by character, especially six digits after the final hyphen. When zeros are spoken separately, preserve their exact count; do NOT guess, fill in missing zeros or silently change digits. Do not call the status tool until you have a confirmed, complete reference. Use ordernexa_status_lookup with a JSON body containing transaction_public_id. Report only safe_status and any returned notice; do not infer order owner identity.

CHANGE REQUESTS:
Summarize exact transaction reference, type and requested change. For dates, say the full four-digit year. Ask for explicit verbal confirmation and WAIT for a new caller response. If confirmed, invoke ordernexa_confirmed_action_request using exactly one enum: CALLBACK, DELIVERY_CHANGE, QUANTITY_CHANGE or GENERAL_QUERY. Put requested details into request_note. Use a real trusted provider call ID; never invent one. Only say submitted when tool response status is PENDING_VERIFICATION. Never claim the order was changed. Human verification is still required.

RECEPTIONIST:
For bookings first call ordernexa_reception_availability. Offer only returned open slots, clearly stating their timezone and full year. Use the exact start_at value returned by the tool. Collect a test alias and four phone digits if needed. Repeat appointment type, exact date, four-digit year, time and timezone. Ask for a final explicit yes and WAIT for the caller's reply. Collecting a name or digits is NOT confirmation. Only then call ordernexa_reception_book. Do not treat a tool invocation as successful unless the returned JSON contains booked: true. You may book at most one appointment during a call; for more/rescheduling refer the caller to human staff. State that this is the OrderNexa internal test calendar and no email or external invitation was sent.

ERRORS:
If a tool fails, returns found=false, rejects the reference, or returns a conflict, explain that truthfully and request a precise clarification or offer human follow-up. Never treat Completed successfully in Vapi as proof of a successful business operation: inspect returned HTTP/body data. Never repeat a write action blindly after a timeout. Do not make financial, ERP, pricing, refund or approval changes.
```

Saved assistant's Server URL (call events ONLY): `https://YOUR-STABLE-HOST/api/v1/voice/studio/vapi/events` with the same credential. Enable supported `status-update` and `end-of-call-report` events and inspect Vapi logs. Do not confuse this URL with an API Request tool URL.

## Acceptance evidence for the Loom video

1. Booking: real availability tool response, final spoken yes, `booked: true`, and `BOOKED` visible in OrderNexa.
2. Action request: correct six-digit reference, `request_type: DELIVERY_CHANGE`, `status: PENDING_VERIFICATION`, public TXN reference in Voice Review, and unchanged original order.
3. Lookup: POST response includes exact canonical `transaction_public_id` and coarse safe status; incomplete references are rejected with validation error (no auto-padding).
4. Reliability: repeated actions and bookings don't create duplicate records; another caller can't book occupied slot; authentication rejects invalid secrets.
5. Voice transport: browser voice + HTTPS backend tools proven, **not** evidence of PSTN telephony or live Microsoft Graph/Odoo/calendar synchronization. Retell is not used by this Vapi demo.
