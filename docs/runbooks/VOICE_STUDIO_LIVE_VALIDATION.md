# OrderNexa AI — Voice Studio: owner setup, real-call acceptance & proof

**Edition:** 2026-11-12 (targeted safe voice patch). **Status:** Source implemented; Vapi/phone/real-time
provider integration **NOT** verified against your account. This is a test-first,
optional feature, not a production ready telephony service. It extends the existing
OrderNexa voice actions, does not recreate the project, and leaves all ERP actions
human-controlled. Do not call the separate receptionist demo a commercial client
installation or claim Outlook/Google Calendar sync.

## A. What the ZIP includes

- Existing OrderNexa platform, SQL migrations, console, integrations and tests.
- Existing privacy-minimized order status lookup and human-reviewed voice requests.
- **New:** Server-side outbound Vapi `/call` integration, with operator authorization,
  recipient consent confirmation, opt-in allowlist, request idempotency,
  persistent call references and fail-closed ambiguous-provider handling.
- **New:** Signed-by-shared-secret Vapi server events (event status/end-of-call
  report); event dedupe and operational status history in PostgreSQL. Transcripts,
  customer phone numbers, recordings and provider auth tokens are NOT stored.
- **New:** An internal (OrderNexa-only) appointment calendar with safe slot
  availability, consent-gated booking, row locking and repeat protection. No
  Google Calendar, Outlook Calendar, SMS, CRM upsert or emails are falsely claimed.
- **New:** Operator console Voice review tab includes call readyness, outbound
  test controls, call history, slots and the existing human review queue.
- **New:** Provider assistant playbook and local-only restricted URL gateway.
- No paid provider, Twilio number, Vapi assistant, credentials or phone credit is
  included. Switching on paid telephony is an explicit **owner action**.

## B. Safely install the replacement on Ubuntu / WSL

Do not delete the original folder or overwrite its private `.env`.
Docker named volumes retain your PostgreSQL, Redis, MinIO, n8n and Odoo state.

```bash
cd ~/projects
cp -a ordernexa-ai "ordernexa-ai-backup-$(date +%Y%m%d-%H%M%S)"
cd ~/projects/ordernexa-ai
# Set ZIP to the actual path in your Windows Downloads directory.
# From WSL, Windows Downloads usually resembles /mnt/c/Users/YOUR_WINDOWS_USER/Downloads/
unzip -o "/mnt/c/Users/YOUR_WINDOWS_USER/Downloads/OrderNexa_AI_Voice_Upgrade.zip" -d .
test -f .env && echo 'Existing private .env preserved'
# NEVER run: docker compose down -v
bash scripts/demo-up.sh
# After the database service is healthy, apply the ADDITIVE migration:
docker compose exec api alembic upgrade head
# Confirm voice migration is the head (must show 20261023_voice):
docker compose exec api alembic current
# Restart only the API if needed:
docker compose restart api
bash scripts/health-check.sh
```

If Docker complains that the DB hasn't started, troubleshoot the existing
stack first. Do not create an empty database or reseed your live project just
because a migration failed. The new migration only creates 3 `voice_` tables.

Open `http://127.0.0.1:8000/console/` → **Voice review** and connect your
existing OPERATIONS_MANAGER/ADMIN/SALES_MANAGER operator key.

## C. FREE accounts / credits (check your own current dashboard)

1. Open [Vapi](https://vapi.ai/) → Sign Up and create your own workspace.
2. Check **Usage / Billing** for the actual credit granted to your account.
   Vapi has advertised **$5 starting credit**; that is not 90 or 200 guaranteed
   calling minutes. TTS, STT, model and telephony charges vary by configuration.
3. Create one *saved assistant*; give it a short first message, use a low-cost
   balanced model, and paste the business-specific prompt from
   `integrations/vapi/ORDERNEXA_VOICE_AGENT_PLAYBOOK.md`.
4. In the Vapi dashboard retrieve your **private API key** and saved Assistant ID.
   Never put your private key in JavaScript, public repositories or demo videos.
5. **For a browser/web live conversation**, use Vapi's assistant Test / Talk
   interface. This can exercise live voice/model/tool behavior without buying a
   phone number, but it is **not** proof of end-to-end phone telephony.
6. **For inbound phone tests**, a Vapi free US number may be available; it is
   inbound-only and uses credits. International dialing may incur additional
   costs. Use your own permitted/consented device.
7. **For outbound phone tests**, Vapi FREE numbers **cannot** place outbound
   calls. Import an actual number from Twilio, Telnyx or another supported
   provider. It can require payment, a verified number and geographic approval.
   Do not invent or claim 90 free minutes or bypass trial restrictions.
8. Retell AI also offers a trial/credit programme, but it is **not included in
   this upgrade**; don't configure Retell credentials as Vapi credentials.

Official guides: https://docs.vapi.ai/quickstart/web
https://docs.vapi.ai/quickstart/phone
https://docs.vapi.ai/phone-calling
https://docs.vapi.ai/phone-numbers/import-twilio
https://docs.vapi.ai/server-url/server-authentication

## D. Private `.env` entries to add manually

Generate a **new** 32+-character voice secret (separate from existing keys):

```bash
python3 -c 'import secrets;print(secrets.token_urlsafe(40))'
```

Copy output privately into the existing `~/projects/ordernexa-ai/.env`:

```dotenv
VOICE_SERVER_SECRET=<different-random-40-byte-secret>
VAPI_API_KEY=<PRIVATE_VAPI_API_KEY>
VAPI_ASSISTANT_ID=<ID_OF_YOUR_SAVED_ASSISTANT>
VAPI_PHONE_NUMBER_ID=
VOICE_OUTBOUND_ENABLED=false
VOICE_OUTBOUND_ALLOWLIST=
VOICE_APPOINTMENTS_ENABLED=false
```

The Vapi API key and assistant ID are used **only** by the outbound adapter.
Tool endpoints and event callbacks instead use the dedicated voice secret.
Provider credentials go into your private `.env` or Vapi's credential vault,
**never** in screenshots, shared ZIPs, code or public portfolio pages.

Apply new config: `docker compose up -d --force-recreate api` (does not delete
named database volumes). The voice-only gateway is run outside Docker below.

## E. Expose ONLY voice tools through a temporary HTTPS URL

Vapi needs a public TLS callback URL. Do **not** tunnel port 8000 directly,
since that would expose all of OrderNexa (including the development console).
The included **development-only** gateway exposes a tiny allowlist of voice
functions, proxying them to OrderNexa on 127.0.0.1:8000.

Terminal 1 in WSL:

```bash
cd ~/projects/ordernexa-ai
python3 scripts/voice-public-gateway.py
# listens on 127.0.0.1:8765
```

Terminal 2: install `cloudflared` following Cloudflare's **official** guide
https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
then run:

```bash
cloudflared tunnel --url http://127.0.0.1:8765
```

Use the generated `https://<random>.trycloudflare.com` hostname in Vapi tool
URLs, **not** your WSL IP and **not** localhost. Restarting the temporary
tunnel changes its URL, so update Vapi tools. Quick Tunnels are demo-only and
may have usage limits. The gateway itself is not a production reverse proxy;
for real customers deploy a dedicated gateway with TLS, WAF/rate limiting,
restricted egress, secret management and actual OIDC for operator APIs.

Optional sanity checks from Windows/Ubuntu:

```bash
# This route MUST be rejected by the gateway:
curl -i https://YOUR-TUNNEL.trycloudflare.com/api/v1/transactions
# Without secret this voice endpoint MUST be rejected too:
curl -i https://YOUR-TUNNEL.trycloudflare.com/api/v1/voice/studio/availability
```

Do not paste an access secret into commands captured by the screen recorder.

## F. Vapi webhook and tool setup (saved assistant)

1. Vapi Dashboard → **Integrations / Server Configuration** → create a **Custom
   Credential** of type Bearer Token with **Header Name**:
   `X-OrderNexa-Voice-Secret`, **Include Bearer Prefix** OFF, and token equal
   to your private `VOICE_SERVER_SECRET`. Save it in Vapi's vault.
2. Under **Tools**, create reusable **API Request** tools, using the precise
   methods and paths in `integrations/vapi/ORDERNEXA_VOICE_AGENT_PLAYBOOK.md`.
   Choose the saved credential under the tool's Authorization section. Do NOT
   put the secret in tool body, model prompt or public headers.
3. Order status tool: **POST**
   `https://YOUR-TUNNEL/api/v1/voice/studio/status-lookup`.
   Configure a required JSON request-body property `transaction_public_id` (string).
   Unlike the old GET URL, this does not rely on `{{ transaction_public_id }}` being available as a Liquid variable. The legacy GET route still works for other clients. Ask the caller to confirm all 6 reference digits; never guess missing zeros.
   Use only synthetic transaction references for the demonstration.
4. Change request tool (preferred): POST
   `https://YOUR-TUNNEL/api/v1/voice/studio/action-request`, JSON fields:
   `call_id`, `transaction_public_id`, `request_type`, `request_note`,
   `caller_confirmed: true` only after the caller verbally confirms. The backend
   generates a stable event key; no fabricated event_id is required.
   Legacy `/api/v1/automation/voice/change-request` also works if the tool
   supplies a unique, stable `event_id`.
   Use trusted Vapi `{{call.id}}` as call_id; do not ask the model to invent
   provider call IDs. `request_type` is one of CALLBACK, DELIVERY_CHANGE,
   QUANTITY_CHANGE, GENERAL_QUERY. Only creates a HUMAN REVIEW request.
5. For the demo receptionist, add GET
   `https://YOUR-TUNNEL/api/v1/voice/studio/availability` and POST
   `https://YOUR-TUNNEL/api/v1/voice/studio/book`. Booking requires confirmed
   consent, an available slot, `call_id` and idempotent `booking_key`. Keep
   availability tool distinct from appointment creation. We recommend one
   booking per call ID; a human must handle rescheduling and cancellation.
6. On the SAVED assistant **Server URL**, enter
   `https://YOUR-TUNNEL/api/v1/voice/studio/vapi/events`, select the same
   credential, and enable **status-update** and **end-of-call-report** events.
7. Publish the assistant and test. Verify Vapi **Logs → Calls** and
   **Logs → Webhooks** after each attempt. Endpoint 202 only means a callback
   was accepted, not that a phone call connected or a result was delivered.

*Important:* Vapi's API Request tool and Function tool are **different**;
these OrderNexa REST paths use API Request tools. The existing
`integrations/vapi/OrderNexa_Vapi_Tool_Contracts.json` is reference metadata,
**not** directly importable Vapi assistant setup. Configure in the current
Dashboard and inspect exactly what data the tool sends and receives.

## G. First real test sequence — NO outbound calling yet

1. Ensure `VOICE_SERVER_SECRET` is configured. Keep
   `VOICE_OUTBOUND_ENABLED=false`, `VOICE_APPOINTMENTS_ENABLED=false`.
2. In OrderNexa console, locate a **synthetic** `TXN-YYYY-NNNNNN`.
3. In Vapi assistant Test/Talk, say you want a coarse order status. Confirm the
   **real OrderNexa** POST status-lookup tool returns exact canonical `transaction_public_id`, `found` and `safe_status`, never price or PII.
4. Ask for a quantity or delivery change. The agent repeats it, confirms, and
   invokes the real POST tool. Confirm exactly one new row under **Voice review**.
5. Replay the same **event_id + call_id + request**: verify the same request ID
   is returned and no duplicate review row appears. A mismatched reuse must 409.
6. Verify the order is unchanged and still requires authorized human review.
7. Check Vapi's call logs and webhook logs for live request/response evidence.
8. Record sanitized evidence with actual provider call ID and response status;
   no customer names, secret headers or sensitive transcripts.

## H. Receptionist booking demo (real internal database, no calendar fees)

1. Edit the private `.env`: `VOICE_APPOINTMENTS_ENABLED=true`; restart API.
2. Voice review → **Receptionist test calendar**, add two future slots using
   the local date/time input. OrderNexa stores all times in UTC and provides
   UTC ISO-8601 availability through its tool.
3. Configure the second assistant prompt and two booking tools from the
   playbook. You may reuse the first assistant but separate prompts generally
   make the portfolio demonstrations easier to understand and evaluate.
4. In Vapi's Test/Talk, ask for available consultation times. Confirm actual
   slots are returned. Select one; the assistant must repeat exact time and
   timezone and wait for explicit confirmation.
5. On confirmation, POST `/book` with `customer_confirmed: true` and the
   exact `start_at` provided by availability. Use `{{call.id}}` (provider call
   ID) as booking_key/call_id. Collect only a test alias and last four digits.
6. Verify the database row appears **BOOKED** on the console. Replaying the
   identical booking returns `created: false`; booking the same slot with a
   different key returns HTTP 409.
7. Confirm that no Outlook/Google calendar sync, SMS or email was sent. This
   module is **internal appointment booking** only, not an external CRM rollout.

## I. Optional outbound calling — MAY COST MONEY

1. Acquire and import a **paid/outbound-capable** Twilio or supported telephony
   number using Vapi's official dashboard guide. Confirm geographical routing
   and trial/verified-recipient restrictions in your actual account.
2. Add its Vapi `phoneNumberId` to `VAPI_PHONE_NUMBER_ID`.
3. Put one or two **consented** E.164 test numbers in `VOICE_OUTBOUND_ALLOWLIST`
   as a comma-separated list. Do not automate an unrestricted dial list.
4. Set `VOICE_OUTBOUND_ENABLED=true` and restart the API. This is explicit
   permission to use your balance for **one operator-requested call**.
5. Open Voice review. Confirm `readiness` displays configured assistant/key,
   number, allowlist and enabled state. Enter the same allowlisted test number,
   check consent and click "Place ONE test call".
6. Read the response: `QUEUED` means Vapi returned a call ID. It **does not**
   guarantee the phone rang or a person answered. Check the actual ringing,
   connection, dialogue, results and callback in Vapi Logs → Calls/Webhooks.
7. Verify the OrderNexa Voice review page records the call status and
   sanitized end reason. The status webhook remains independent of ERP changes.
8. Test network timeout and duplicate request key offline before attempting
   another paid call. In an **UNCERTAIN** state, do not redial automatically;
   investigate Vapi logs first.
9. Turn `VOICE_OUTBOUND_ENABLED=false` after the demonstration and restart API.

**Never claim “90–200 free minutes” without checking the current meter.**
Credit balances, charges, destination restrictions and account approvals can
change. Vapi and Retell are distinct providers: this code implements Vapi's
API (Retell isn't an interchangeable drop-in API).

## J. Required proof before writing “live-tested” in a proposal

| Evidence | Expected check |
| --- | --- |
| Real voice interaction | Actual Vapi call/session ID and provider call log |
| Real backend connection | Vapi tool trace & FastAPI response refer to same test run |
| Privacy | No price/customer/financial data spoken before verification |
| Review-only business action | One pending Voice Review row, order unchanged |
| Duplicate replay | Same request key/event ID does not duplicate actions |
| Appointments | Confirmed real DB slot update; conflicting second booking rejected |
| Outbound (optional) | Imported number, destination ring, real call outcome |
| Fail-closed handling | Missing/wrong webhook secret 403; bad input 4xx; no silent success |
| Content | Demo uses synthetic data and explains any unverified external connectors |

Only mark each capability **live-tested** after verifying that specific line.
Unit tests do not prove actual carrier routing, transcript quality, latency,
billing, scheduling time-zone UX or provider-initiated retries in the wild.

## K. Run code checks / recovery

```bash
# Offline suite (in Docker with pinned requirements):
bash scripts/test-all.sh
# Syntax checks:
node --check apps/api/app/console/automation.js
# Migrations:
docker compose exec api alembic current
# Health:
curl -fsS http://127.0.0.1:8000/api/v1/health/live
```

**Never** run `docker compose down -v` on a project with data. Keep the old
project directory backup and the actual PostgreSQL volume snapshot if you
plan to restore a database. Unzipping does not migrate existing tables by
itself. The original `.env` was purposely excluded from the export; preserve
and edit the existing private one instead. The ZIP also excludes `.git` and
any recovered legacy `.env.*` backups because they may contain secrets.


## J. November 2026 patch notes — preserving live demos

- **No destructive migrations or resets.** The change is backward-compatible at the backend and restricted gateway layers; only a new status-lookup POST path was added.
- **Important manual Vapi action:** Change the existing `ordernexa_status_lookup` tool from GET to POST `/api/v1/voice/studio/status-lookup`, with a required JSON `transaction_public_id`. If Vapi cannot edit its method, create a replacement POST tool, attach it, and detach the old GET. Continue with FOUR active tools, plus the separate assistant event webhook.
- **Static trusted fields:** Validate `{{call.id}}` in the saved Vapi tool's test logs; a literal unexpanded string or hallucinated call ID is not acceptable. Backend permissions and review gating remain unchanged.
- **No guarantee from a prompt:** `caller_confirmed` and `customer_confirmed` are supplied by the conversational model, not a verifiable transcript-based consent protocol. Review live transcripts and enforce separate verbal confirmation before any write action.
- **Booking protection:** A single provider call may now create at most one appointment, even if its booking_key changes between tool invocations. Run the regression tests after applying the patch.
- **Operator UX:** Voice Review now displays the linked public transaction ID beside each human-review request. It remains protected by the existing operator key.
- **Privacy warning:** User-created ZIP archives may accidentally include `.env.*` backups and `.git` history. Use the included `scripts/create-share-safe-zip.py` for future sharing. Rotate any real credentials accidentally shared outside your own controlled environment.
- **Evidence standard:** Live browser Vapi tests validate the browser-to-backend integration; external telephone calls, Graph/Odoo live APIs and external calendar sync remain distinct and unproven until tested.
