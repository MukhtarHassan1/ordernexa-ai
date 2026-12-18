# OrderNexa AI — Targeted Voice / Loom Readiness Patch

**Patch version:** 2026-11-12  
**Scope:** precise voice integration corrections and supporting documentation; not a full product rewrite.  
**Compatibility:** no database migration or Docker Compose changes; existing order/ERP/Graph/n8n integrations are left intact. The original status GET endpoint remains supported.

## Fixes shipped

1. **Reliable Vapi status lookup:** new `POST /api/v1/voice/studio/status-lookup` receives a required JSON `transaction_public_id`. No fragile `{{ transaction_public_id }}` dynamic GET URL. The exact original four year digits and six suffix digits are required; spaces/dots between *individual* characters are normalized without inventing missing zeros. The reply includes the normalized public reference and the existing privacy-minimized status.
2. **Voice action reference validation:** change-request tool now accepts accurately spaced/spoken characters but rejects missing digits. Request type remains an explicit uppercase enum and requests still require caller-confirmed review, with no ERP mutation.
3. **Vapi call ID hardening:** booking and action-request payloads reject an unresolved literal `{{call.id}}` or invalid call ID format. **Manually verify the live Vapi runtime field expands before recording.** Neither this validation nor a Boolean from the model proves real-world caller identity.
4. **One booking per provider call:** PostgreSQL advisory lock + existing slot locks prevent a second distinct appointment being created during the same call under a different `booking_key`. Existing idempotent replays remain supported. Human assistance is still needed for rescheduling/cancellation.
5. **Auditability in operator console:** Voice Review now displays the linked **public TXN reference**, not only the internal database UUID, making live demos easier to verify.
6. **Malformed callback robustness:** JSON arrays are rejected as invalid provider messages rather than risking an unhandled exception.
7. **Gateway route allowlist:** permits only the new authenticated POST status lookup in addition to previously allowed voice-only paths. Full transaction/operator APIs are still blocked by the development gateway.
8. **Vapi configuration and consent instructions:** corrected four-tool API Request contract, combined assistant playbook, explicit final verbal confirmation, correct year/timezone handling, and exact backend success criteria.
9. **Safe future source-sharing script:** avoids `.env` backups, `.git` history, databases, local volumes and typical secrets when creating ZIPs. This is not a full DLP scan; inspect source and docs manually before sharing.

## Replace/add files safely on Ubuntu WSL

**1. Back up the existing project folder locally.** Do NOT delete Docker volumes.

```bash
cd ~/projects
cp -a ordernexa-ai "ordernexa-ai-before-voice-patch-$(date +%Y%m%d-%H%M%S)"
cd ~/projects/ordernexa-ai
```

**2. Put `OrderNexa_Voice_Loom_Patch_2026-11-12.zip` in Windows Downloads and extract from the project root.** Replace the Windows username with your actual Windows username:

```bash
unzip -l "/mnt/c/Users/YOUR_WINDOWS_USERNAME/Downloads/OrderNexa_Voice_Loom_Patch_2026-11-12.zip"
unzip -o "/mnt/c/Users/YOUR_WINDOWS_USERNAME/Downloads/OrderNexa_Voice_Loom_Patch_2026-11-12.zip" -d .
```

**3. Restart the API and restricted gateway (no migrations necessary).**

```bash
docker compose restart api
# In the gateway terminal press Ctrl+C once; then restart:
python3 scripts/voice-public-gateway.py
# Keep ngrok http 8765 running in its own terminal.
```

If API isn't already started, use `bash scripts/core-up.sh` before the API restart. Do **not** run `docker compose down -v` or wipe any data.

**4. Run regression tests in your project's own test images if available.**

```bash
docker compose --profile test run --rm api-tests
docker compose --profile test run --rm console-tests
```

**5. Manually update Vapi's existing `ordernexa_status_lookup` tool (no fifth active tool).**

- HTTP method: `POST` (formerly `GET`).
- Request URL: `https://YOUR-NGROK-DOMAIN/api/v1/voice/studio/status-lookup`.
- JSON request body: **required** `transaction_public_id` string; Vapi should extract the exact reference the caller confirms.
- Authorization: existing `OrderNexa Voice Backend` custom credential (secret header unchanged).
- Publish and ensure the assistant is using the updated POST tool. If Vapi cannot change a tool's method, save a replacement tool and detach the previous GET tool; keep only four attached tools.
- Add/refresh the assistant prompt from `integrations/vapi/ORDERNEXA_VOICE_AGENT_PLAYBOOK.md` and republish.
- Confirm in Vapi logs that `call_id` and `booking_key` contain **real expanded provider call IDs**, not literal `{{call.id}}` or model-invented placeholders.

**6. No need to change your stable ngrok hostname or existing three other tool URLs.** The event webhook remains `/api/v1/voice/studio/vapi/events` and is NOT a fifth tool.

## Minimal post-patch acceptance (synthetic demo records only)

1. Invalid `TXN-2026-00003` (five suffix digits) must reject with validation error; the assistant must ask the caller to clarify, **not** guess a missing zero.
2. Confirmed `TXN-2026-000003` must POST, return canonical reference + safe status, and reveal no price or personal details.
3. A confirmed `DELIVERY_CHANGE` must create one pending human verification item displaying the public reference in Voice Review. Verify actual order remains unchanged.
4. The availability/booking flows should continue to work; a repeat with same booking key remains `created: false` while another different-key booking from the **same call** is rejected (409).
5. Live conversation must ask for separate, explicit confirmation BEFORE any write tool call. The assistant prompt is guidance; verify actual Vapi tool-call chronology and backend outcome.
6. Confirm no new calls are triggered by applying the patch. Outbound remains opt-in and requires separate provider/telephony validation.

## Verification limits

- Offline Python tests and JavaScript tests were executed on the reviewed code. They are NOT a live Microsoft Graph, Odoo, PostgreSQL, Vapi, Retell, Twilio or PSTN validation. The separate `asyncpg` dependency was not installed in the analysis environment; a test-only import stand-in prevented real database connections. Run tests in your real Docker test image for complete dependency confirmation.
- No production security audit, load test or external phone-call verification was performed.
- Backend `caller_confirmed`/`customer_confirmed` are model-supplied declarations; they do not themselves constitute independent consent or identity verification. Human approval and truthful portfolio labels are essential.
- A live browser-call demo is NOT a PSTN telephony demo or a paid-client deployment.

## Security concern in original uploaded ZIP

The uploaded `OrderNexa_AI_Latest.zip` contains historical `.env.*` **backup files** and an entire `.git` directory, despite the original exclusion command. Those backup files may contain reusable passwords or API credentials. **This patch ZIP deliberately excludes all of them.** If the old ZIP was shared outside a trusted private context, review and rotate any exposed live credentials. Do not publish that ZIP on GitHub or share it with clients.

For future safe source exports:

```bash
python3 scripts/create-share-safe-zip.py --output "/mnt/c/Users/YOUR_WINDOWS_USERNAME/Downloads/OrderNexa_Source_Review.zip"
```

This makes a source-only ZIP and does not include the `.env.*` backups or `.git` history. Manually check the resulting files before sharing externally.
