# OrderNexa AI

### AI-Powered Customer-to-Cash & Voice Automation Platform

> From unstructured customer requests to verified business transactions.

OrderNexa AI is a production-style automation platform combining AI document intelligence, backend engineering, REST APIs, ERP integration, workflow orchestration, conversational AI and human-in-the-loop governance.

The platform transforms unstructured customer requests into structured business transactions, validates them against authoritative business data, routes exceptions through role-based approvals, executes approved ERP operations, verifies downstream results and maintains a recoverable audit history.

OrderNexa also integrates a live-tested Vapi voice assistant for order-related interactions and intelligent appointment booking.

Its fundamental engineering principle is:

> **AI interprets. Deterministic software validates. ERP maintains transactional truth. Humans govern consequential exceptions.**

---

## Project Highlights

- End-to-end Customer-to-Cash automation.
- Successfully demonstrated a £13,995 B2B order through verified local ERP execution.
- Live-tested Vapi conversational voice integration.
- Internal appointment booking with conflict prevention and idempotency.
- Five reusable n8n automation workflows.
- AI-powered document extraction and deterministic source grounding.
- Role-based business approvals and policy enforcement.
- Cross-transaction duplicate protection.
- Persistent automation jobs, failure recovery and reconciliation.
- ERP, CRM, Microsoft 365 and payment integration adapters.
- Interactive operations and administration console.
- 162 passing Python backend tests and 11 passing JavaScript tests in an isolated source review.

---

## The Problem

Many businesses receive customer orders through disconnected channels such as:

- Emails and document attachments
- PDF purchase orders
- Excel spreadsheets
- Phone conversations
- CRM applications
- Manual ERP data entry
- Human approval processes

Traditional automation solutions often focus on transferring data between applications.

OrderNexa addresses the broader operational challenge: understanding incoming information, verifying its accuracy, applying business policies, managing exceptions, executing authorized transactions and recovering safely from integration failures.

Rather than trusting AI-generated information directly, OrderNexa combines probabilistic AI capabilities with deterministic business logic and authoritative systems of record.

---

## System Architecture

```mermaid
flowchart TD
    A["Documents / APIs / n8n"] --> B["FastAPI Intake Gateway"]
    B --> C["Document Intelligence"]
    C --> D["Source Grounding & Validation"]
    D --> E["Customer and SKU Resolution"]
    E --> F["Pricing, Inventory and Credit"]
    F --> G{"Policy Decision"}
    G -->|Requires approval| H["Human Approval Center"]
    G -->|Authorized| I["ERP Execution"]
    H -->|Approved| I
    H -->|Rejected| R["Audited Rejection"]
    I --> J["Odoo Order Verification"]
    J --> K["MinIO Verified Archival"]
    K --> L["Completed Transaction"]

    V["Vapi Voice Assistant"] --> W["Authenticated Voice APIs"]
    W --> X["Order Status & Review Requests"]
    W --> Y["Appointment Booking"]

    N["n8n Workflows"] --> O["Durable Automation Worker"]
    O --> P["Microsoft 365 / HubSpot / Teams"]

    B -.-> S[("PostgreSQL Transaction State")]
    H -.-> S
    J -.-> S
    X -.-> S
    Y -.-> S
    O -.-> S

    S --> T["Operations Console & Audit"]
    J -->|Failure or uncertainty| U["Recovery and Reconciliation"]
    K -->|Failure| U
    U --> J
```

FastAPI and PostgreSQL serve as the authoritative transaction-management layer.

n8n provides workflow orchestration and integration transport without bypassing backend business policies.

---

## Core Platform Capabilities

### 1. AI Document Intelligence

OrderNexa converts unstructured customer documents into structured business transaction data.

Capabilities include:

- Multi-format document ingestion
- PDF, spreadsheet and image processing
- Local LLM inference through Ollama
- Text and vision model routing
- Structured output generation
- Pydantic schema validation
- Deterministic source grounding
- Field-level evidence preservation
- Conflict and ambiguity detection
- Human review of uncertain extraction
- Prompt-injection indicators

Model-reported confidence is treated as untrusted metadata.

A high-confidence model response cannot override contradictory source evidence or authoritative business rules.

### 2. Deterministic Business Validation

Extracted transaction data is independently validated against business records.

The validation pipeline includes:

- Customer and account resolution
- Product and SKU alias resolution
- Contract pricing validation
- Inventory availability checks
- Multi-warehouse fulfillment allocation
- Credit exposure calculations
- Risk classification
- Policy-based exception detection
- Role-specific approval requirements

AI assists with interpretation and recommendations, while executable business decisions remain controlled by deterministic software.

### 3. Transaction Digital Twin

Every customer request becomes a durable transaction containing:

- Transaction identity and lifecycle state
- Original documents and source artifacts
- Normalized customer requests
- Customer and product matches
- Order line items
- Validation decisions
- Evidence references
- Approval history
- Integration commands
- External system identifiers
- Recovery checkpoints
- Incidents and audit events

This enables traceability throughout the transaction lifecycle.

### 4. Human-in-the-Loop Governance

The platform implements policy-driven approvals for consequential business actions.

Supported governance capabilities include:

- Sales Manager approvals
- Finance Manager approvals
- Operations Manager authorization
- Risk-based approval routing
- Approval and rejection history
- Evidence-backed decision inspection
- Server-side role enforcement

Pricing discrepancies, credit-limit violations and other consequential exceptions cannot be independently overridden by an AI model.

### 5. ERP Integration and Verified Execution

OrderNexa includes a custom Odoo integration connector.

Capabilities include:

- Authenticated ERP API communication
- Validated sales-order creation
- Business-level transaction identity
- Persistent integration commands
- Idempotent execution
- Read-after-write verification
- Uncertain-response reconciliation
- Verified external record tracking

Repeated requests are handled using stable business identity and integration idempotency keys, reducing the risk of duplicate ERP transactions.

### 6. Recovery and Reliability Engineering

OrderNexa is designed to recover from partial failures without unnecessarily restarting completed operations.

Reliability mechanisms include:

- Persistent automation jobs
- Bounded retries
- Failure classification
- Integration checkpoints
- Duplicate-event detection
- Cross-transaction duplicate protection
- Safe replay
- Incident management
- Recovery planning
- External-state reconciliation
- Read-before-replay verification

For example, if ERP execution succeeds but document archival fails, the recovery path is designed to preserve the existing ERP order and resume the failed archival operation.

---

## Vapi Voice Studio

OrderNexa integrates conversational voice AI with its existing transaction and operations backend through Vapi.

The voice assistant has been personally tested through live voice conversations for order-related interactions and internal appointment booking.

### Voice Capabilities

- Live conversational voice interactions
- Order status retrieval
- Transaction reference recognition and validation
- Customer request collection
- Delivery and quantity change requests
- Callback request handling
- Human-reviewed operational requests
- Appointment availability retrieval
- Confirmed appointment booking
- Call-event processing
- Operator-facing voice management

### Backend Integration

The voice assistant communicates with OrderNexa through four authenticated REST API tools:

| Tool | Function |
| --- | --- |
| `ordernexa_status_lookup` | Retrieves privacy-minimized transaction status |
| `ordernexa_confirmed_action_request` | Records confirmed operational requests for human review |
| `ordernexa_reception_availability` | Retrieves available appointment slots |
| `ordernexa_reception_book` | Confirms and persists an appointment |

### Voice Reliability and Safety

The implementation includes:

- Authenticated tool requests and webhooks
- Durable call-event deduplication
- Provider call-ID validation
- Transaction reference normalization
- Explicit confirmation before write operations
- Appointment conflict prevention
- PostgreSQL concurrency locking
- One-booking-per-call enforcement
- Idempotent booking replay
- Privacy-minimized order responses
- Redacted call records
- Restricted voice-only development gateway
- Optional consented outbound-call functionality

The voice assistant does not independently modify ERP orders, override business policies or grant approvals.

Appointment bookings are persisted in the internal OrderNexa calendar. External calendar synchronization and commercial telephony deployment are separate integration milestones.

Technical documentation:

- [Vapi Tool Contracts](integrations/vapi/OrderNexa_Vapi_Tool_Contracts.json)
- [Voice Agent Playbook](integrations/vapi/ORDERNEXA_VOICE_AGENT_PLAYBOOK.md)
- [Voice Integration Runbook](docs/runbooks/VOICE_STUDIO_LIVE_VALIDATION.md)

---

## Workflow Automation and Integrations

### n8n Automation

OrderNexa includes five importable n8n workflow templates:

| Workflow | Purpose |
| --- | --- |
| Manual Synthetic Intake | Demonstrates controlled transaction ingestion and duplicate replay |
| Authenticated Intake Bridge | Receives external webhook events and forwards validated intake requests |
| Read-Only KPI Digest | Retrieves operational metrics |
| Controlled External Sync | Queues authorized external synchronization operations |
| Approval Notification | Queues approval-context notifications |

The workflows utilize REST APIs, webhooks, HTTP Request nodes and JavaScript logic.

n8n acts as an orchestration layer, while the backend retains ownership of transaction state, policy enforcement and consequential business actions.

All templates are inactive by default until credentials and execution settings are configured.

See [n8n Workflow Documentation](workflows/n8n/README.md).

### Microsoft 365 Integration

Implemented Microsoft Graph integration capabilities include:

- Outlook mailbox intake
- Purchase-order attachment retrieval
- Webhook notification handling
- Subscription lifecycle management
- Delta synchronization
- SharePoint document archival
- Archive readback verification
- Outlook confirmation draft creation
- Controlled customer email release
- Microsoft Teams approval-context notifications

Live tenant-level acceptance requires authorized Microsoft 365 credentials and permissions.

### HubSpot CRM Integration

The CRM integration layer supports:

- Contact and company resolution
- Customer synchronization
- Contact matching
- Idempotent record upserts
- Remote record verification
- Transaction-linked synchronization jobs

### Stripe Sandbox Integration

The platform includes a guarded Stripe sandbox implementation providing:

- Test-mode checkout session creation
- Deterministic amount and currency validation
- Signed webhook verification
- Payment-event processing
- Replay protection
- Persistent payment records
- Transaction-linked payment reconciliation

Stripe integration contracts are implemented and offline-tested. Live sandbox acceptance remains dependent on configured provider credentials.

---

## Advanced Operations

### Progressive Autonomy

OrderNexa includes a server-side progressive autonomy policy engine for controlling which actions may be performed under specific conditions.

Policies support:

- Configurable autonomy levels
- Action allowlisting
- Risk restrictions
- Transaction value limits
- Verified evidence requirements
- Human-requested execution
- Explicit enablement controls

High-consequence actions such as bypassing credit restrictions or changing payment destinations remain prohibited from autonomous execution.

The policy engine is implemented and regression-tested. Full unattended autonomous execution is not claimed.

### Ask Ops

Ask Ops is a restricted natural-language operations assistant that retrieves information from approved, database-backed queries.

Supported queries include:

- Transaction status and decision evidence
- Blocked transactions
- Pending approvals
- Integration failures
- Recovery incidents
- Operational KPIs

The assistant is read-only and cannot execute arbitrary SQL or perform unauthorized business actions.

### Knowledge and AI Quality

The platform includes:

- Controlled knowledge-document ingestion
- Evidence retrieval
- Contract evidence inspection
- Model routing
- AI inference probes
- Extraction evaluation utilities
- Evaluation report infrastructure
- Generated synthetic evaluation datasets

The included 500-case generated evaluation draft requires human curation before it can be represented as a validated model benchmark.

---

## Verified Business Demonstration

OrderNexa has successfully demonstrated a complete local order-processing workflow using fictional B2B business data.

### Demonstration Scenario

| Property | Value |
| --- | --- |
| Company | Atlas Industrial Systems |
| Customer | Northstar Engineering Ltd |
| Transaction | TXN-2026-000036 |
| Customer Purchase Order | PO-88192 |
| Authoritative Order Value | GBP 13,995 |
| Risk Classification | HIGH |
| Final Transaction Status | COMPLETED |

### Business Validation Results

The demonstration identified:

- Customer product aliases requiring SKU resolution
- Requested-price discrepancies
- Multi-warehouse fulfillment requirements
- Customer credit-limit violations
- Required Sales and Finance approvals

The authoritative projected credit exposure was £101,995 against a £100,000 credit limit.

The transaction proceeded through the appropriate approval workflow before ERP execution.

### Verified Downstream Results

| Integration | Action | Result |
| --- | --- | --- |
| Odoo | CREATE_SALE_ORDER | VERIFIED |
| MinIO | ARCHIVE_CONFIRMATION | VERIFIED |

This documented local demonstration establishes the platform's ability to process an order through AI extraction, deterministic validation, governed approval, ERP execution and verified archival.

---

## Operations Console

OrderNexa includes an interactive operations console for managing transactions and monitoring automation activities.

Available operational surfaces include:

- Operations Overview
- Transaction Inbox
- Transaction Detail
- Decision Inspector
- Approval Center
- Exception Workbench
- Recovery Center
- Document Intake
- Human Document Review
- Automation Queue
- Integration Health
- AI Quality Lab
- Model Routing
- Policy and Autonomy Management
- Ask Ops
- Voice Review
- Internal Appointment Calendar
- Call History
- Audit Explorer
- Release Readiness

The console retrieves operational data from the backend rather than relying on hardcoded demonstration metrics.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| API Integration | REST APIs, Webhooks, HTTPX |
| Frontend | JavaScript, HTML, CSS |
| Database | PostgreSQL, pgvector |
| Data Infrastructure | Redis, MinIO |
| Artificial Intelligence | Ollama, Qwen, Granite Vision |
| Conversational AI | Vapi |
| Workflow Automation | n8n |
| ERP | Odoo Community |
| CRM | HubSpot |
| Enterprise Integration | Microsoft Graph, Outlook, SharePoint, Teams |
| Payment Integration | Stripe Sandbox |
| Infrastructure | Docker, Docker Compose, Ubuntu, WSL2 |
| Testing and CI | pytest, Node.js Test Runner, GitHub Actions |

---

## Current Completion Matrix

The following matrix distinguishes implemented capabilities from their current verification status.

| Capability | Implementation | Verification Status |
| --- | --- | --- |
| Transaction Digital Twin | ✅ Implemented | Local transaction demonstrated |
| PostgreSQL state and audit | ✅ Implemented | Local transaction demonstrated |
| Multi-format document intake | ✅ Implemented | Tested |
| Ollama document extraction | ✅ Implemented | Local demonstration |
| Source grounding | ✅ Implemented | Regression-tested |
| Human document review | ✅ Implemented | Tested |
| Customer resolution | ✅ Implemented | Local demonstration |
| SKU alias resolution | ✅ Implemented | Local demonstration |
| Contract pricing authority | ✅ Implemented | Local demonstration |
| Inventory allocation | ✅ Implemented | Local demonstration |
| Credit validation | ✅ Implemented | Local demonstration |
| Policy engine | ✅ Implemented | Tested |
| Role-based approvals | ✅ Implemented | Tested |
| Odoo integration connector | ✅ Implemented | Locally verified |
| ERP order execution | ✅ Implemented | Locally verified |
| MinIO document storage | ✅ Implemented | Locally verified |
| Confirmation archival | ✅ Implemented | Locally verified |
| Operations dashboard | ✅ Implemented | Console contract-tested |
| Approval Center | ✅ Implemented | Available in console |
| Decision Inspector | ✅ Implemented | Available in console |
| Automation worker | ✅ Implemented | Documented local startup |
| Persistent automation jobs | ✅ Implemented | Offline-tested |
| n8n workflow templates | ✅ Implemented | Five validated templates |
| n8n authenticated intake | ✅ Implemented | API contract-tested |
| Failure and recovery mechanisms | ✅ Implemented | Regression-tested |
| Cross-transaction duplicate protection | ✅ Implemented | Regression-tested |
| Microsoft Graph email intake | ✅ Implemented | Offline contract-tested |
| SharePoint archival | ✅ Implemented | Offline contract-tested |
| HubSpot CRM synchronization | ✅ Implemented | Offline contract-tested |
| Teams notifications | ✅ Implemented | Live-channel acceptance pending |
| Outlook customer messaging | ✅ Implemented | Offline contract-tested |
| Vapi Voice Studio | ✅ Implemented | Live-tested by developer |
| Order-related voice interactions | ✅ Implemented | Live-tested by developer |
| Appointment booking | ✅ Implemented | Live-tested by developer |
| Voice event deduplication | ✅ Implemented | Offline-tested |
| Progressive autonomy policy engine | ✅ Implemented | Regression-tested |
| Ask Ops | ✅ Implemented | Read-only query layer |
| Stripe Sandbox | ✅ Implemented | Offline contract-tested |
| AI Quality Lab | ✅ Implemented | Evaluation infrastructure available |
| Curated AI benchmark | 🟡 Evaluation remaining | Human labeling required |
| Commercial telephony deployment | 🟡 Validation remaining | Separate carrier-level acceptance |
| Production deployment | 🟡 Deployment milestone | Production acceptance remaining |

Core platform functionality is implemented. The remaining milestones primarily concern external-account acceptance, benchmark curation and production deployment rather than the initial implementation of these capabilities.

---

## Testing and Quality Assurance

OrderNexa includes automated testing across its backend, integration contracts and frontend console.

### Latest Isolated Source Review

| Test Suite | Result |
| --- | --- |
| Python backend tests | 162 passed |
| JavaScript console tests | 11 passed |
| n8n workflow JSON validation | 5 templates validated |

The backend and JavaScript results were obtained during an isolated source review on 18 December 2026.

Regression coverage includes:

- Document extraction and source grounding
- File upload validation
- Business rules and approval policies
- Authorization and request validation
- ERP replay safety
- Cross-transaction duplicate protection
- External-provider API contracts
- Failure classification and recovery
- Voice transaction-reference validation
- Voice webhook authentication
- Appointment booking safeguards
- Payment webhook validation
- AI evaluation dataset integrity

Automated tests validate implementation behavior and provider contracts. They do not independently establish live external-provider performance or production deployment readiness.

Run the complete local quality suite:

```bash
bash scripts/test-all.sh
```

---

## Repository Structure

```text
ordernexa-ai/
├── apps/
│   └── api/
│       ├── app/
│       │   ├── api/
│       │   ├── automation/
│       │   ├── console/
│       │   ├── core/
│       │   ├── db/
│       │   ├── integrations/
│       │   ├── models/
│       │   ├── schemas/
│       │   ├── services/
│       │   └── voice/
│       ├── alembic/
│       ├── tests/
│       └── tests-js/
├── database/
├── docs/
├── evals/
├── infra/
├── integrations/
├── sample-data/
├── scripts/
├── workflows/
│   └── n8n/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Git
- Python 3.12
- Ollama for local AI inference
- Authorized provider credentials for optional external integrations

### 1. Clone the Repository

```bash
git clone https://github.com/MukhtarHassan1/ordernexa-ai.git
cd ordernexa-ai
```

### 2. Configure the Environment

For a fresh installation:

```bash
cp .env.example .env
```

Configure local application, database, storage and operator credentials.

Never overwrite an existing configured environment file or commit private credentials.

### 3. Start Core Services

```bash
docker compose config --quiet

docker compose up -d \
  postgres \
  redis \
  minio \
  minio-init \
  api
```

Apply database migrations:

```bash
docker compose exec -T api alembic upgrade head
```

Verify application readiness:

```bash
curl -fsS http://localhost:8000/api/v1/health/ready
```

### 4. Access the Application

| Service | Local URL |
| --- | --- |
| Operations Console | http://localhost:8000/console/ |
| FastAPI Documentation | http://localhost:8000/docs |
| n8n | http://localhost:5678 |
| Odoo | http://localhost:8069 |

The n8n and Odoo services must be started separately when required.

### 5. Start Optional Integrations

```bash
# n8n automation
docker compose up -d n8n-db n8n

# Odoo ERP
docker compose up -d odoo-db odoo
```

For the optional automation worker:

```bash
docker compose --profile automation up -d automation-worker
```

Enable and configure the worker through your private environment configuration.

Refer to the dedicated integration runbooks for Vapi, Ollama, Microsoft Graph, CRM and payment-provider configuration.

---

## Security and Engineering Principles

OrderNexa follows defensive engineering principles:

- Secrets remain outside source control.
- External documents and AI outputs are treated as untrusted input.
- Business decisions are enforced server-side.
- Integration endpoints require appropriate authentication.
- Consequential exceptions require authorized human approval.
- External writes are explicitly controlled.
- Duplicate events are handled using stable identities.
- External execution results are independently verified.
- Uncertain writes require reconciliation before replay.
- Sensitive voice records are minimized and redacted.
- Autonomous actions are constrained by explicit policy.

OrderNexa is a production-style portfolio system demonstrating applied automation and integration engineering. Commercial deployment, production security certification and enterprise service-level guarantees are outside its currently verified scope.

---

## About the Developer

Developed independently by **Syed Mukhtar Ul Hassan**, a Software Engineering graduate focused on AI engineering, intelligent automation, backend systems and API integration.

OrderNexa AI demonstrates how artificial intelligence can be integrated into practical business operations through reliable software engineering, deterministic business validation and governed automation.

[GitHub Profile](https://github.com/MukhtarHassan1)

---

## License

See the [LICENSE](LICENSE) file for applicable usage terms.
