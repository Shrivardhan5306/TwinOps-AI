# TwinOps AI

## Agentic Digital Twin Platform for Autonomous Multi-Cloud Decision Intelligence

TwinOps AI is a state-of-the-art intelligent multi-cloud decision platform combining Digital Twin state modeling, Neo4j Knowledge Graph topology analysis, Multi-Agent AI evaluation, predictive analytics, and production-ready system observability.

---

## Phase Overview

- **Phase 0 — Foundation**: Core infrastructure setup, database schemas, configuration, and logging framework (COMPLETED).
- **Phase 1 — Cloud Resource Discovery**: Multi-cloud resource discovery (AWS, Azure) and unified schema normalization (COMPLETED).
- **Phase 2 — Digital Twin & Infrastructure Topology**: Digital Twin state modeling, relationship extraction (`runs_in`, `belongs_to`, `uses`), and PostgreSQL twin persistence (COMPLETED).
- **Phase 3 — Knowledge Graph Integration**: Neo4j analytical graph projection, topological traversal, dependency analysis, and impact assessment (COMPLETED).
- **Phase 4 — Multi-Agent AI Decision Layer**: Specialized decision-support AI agents (Cost, Performance, Security, Reliability) evaluating infrastructure context concurrently without mutating resources (COMPLETED).
- **Phase 5 — Multi-Cloud Decision Intelligence**: Multi-criteria scoring engine ranking cloud candidates (AWS, Azure, GCP) across Cost, Performance, Security, Reliability, Sustainability, and Risk with explainable AI reports (COMPLETED).
- **Phase 6 — Frontend & Dashboard Integration**: Production-ready React (Vite) Digital Twin Command Center featuring live health gauges, collapsible sidebar, command palette search (`⌘K`), animated metric counters, interactive graph visualizers, multi-agent AI panel, and toast notification system (COMPLETED).
- **Phase 7 — System Integration, Observability & Reliability**: Centralized environment settings (`.env.example`), structured credential-redacted logging, health/liveness/readiness probes (`/health/live`, `/health/ready`), global FastAPI exception handling, and full regression validation (COMPLETED).
- **Phase 8 — Production Readiness, Security, Deployment & Final System Hardening**: Containerization (`backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`), connection pooling (`pool_pre_ping`), environment-configurable CORS, non-sensitive credential redaction, complete system health verification on port 8001, and 93-test validation suite (COMPLETED).
- **Phase 9 — Real-World Cloud Integration, Data Ingestion & Digital Twin Synchronization**: Real & mock AWS/Azure cloud resource discovery (EC2, S3, VPC, Subnets, SGs, RDS, IAM Roles / Azure VMs, Storage Accounts, VNets), idempotent PostgreSQL & Neo4j upserting, `CloudSyncService` orchestrator, Neo4j offline resilience, cloud synchronization control UI, and 98-test suite validation (COMPLETED).

---

## System Architecture

```
Cloud Accounts (AWS, Azure, GCP)
      ↓ (Discovery & Normalization)
Discovered Infrastructure Resources (PostgreSQL)
      ↓ (State Modeling & Topology)
Digital Twin Layer
      ↓ (Graph Projection)
Neo4j Knowledge Graph & Dependency Graph
      ↓ (Multi-Criteria Evaluation)
Multi-Agent AI Decision Engine (Cost, Performance, Security, Reliability)
      ↓ (Explainable Scoring & Trade-off Analysis)
Command Center UI Dashboard (React + Vite)
```

---

## Technical Requirements

- **Python**: `3.11.9`
- **Node.js**: `20.x` or higher (`npm` package manager)
- **Database**: PostgreSQL 16 (Port 5433 local/Docker)
- **Graph Database**: Neo4j 5 Community/Enterprise (Bolt Port 7687, HTTP Port 7474)
- **Container Runtime**: Docker Desktop / Docker Engine & Docker Compose

---

## Environment Variables & Secrets Management

Configuration is completely environment-driven. Template files are provided in `.env.example` and `backend/.env.example`.

### Required Placeholders (`.env`)

```env
# Application & Server Settings
APP_NAME=TwinOps AI
ENVIRONMENT=development
DEBUG=true
API_HOST=127.0.0.1
API_PORT=8001

# PostgreSQL Database Configuration
DATABASE_URL=postgresql+psycopg2://twinops_user:twinops_password@127.0.0.1:5433/twinops_db
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433
POSTGRES_DB=twinops_db
POSTGRES_USER=twinops_user
POSTGRES_PASSWORD=twinops_password

# Neo4j Graph Database Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=twinops_password

# Multi-Agent LLM Configuration ("mock" or "openai")
LLM_PROVIDER=mock
LLM_API_KEY=your_openai_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
LLM_MODEL=gpt-4o-mini

# AWS Credentials (Optional - Mock mode active by default if omitted)
AWS_ACCESS_KEY_ID=your_aws_access_key_here
AWS_SECRET_ACCESS_KEY=your_aws_secret_key_here
AWS_REGION=us-east-1

# Azure Credentials (Optional - Mock mode active by default if omitted)
AZURE_CLIENT_ID=your_azure_client_id_here
AZURE_CLIENT_SECRET=your_azure_client_secret_here
AZURE_TENANT_ID=your_azure_tenant_id_here
AZURE_SUBSCRIPTION_ID=your_azure_subscription_id_here

# Security & CORS Configuration
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000,http://localhost:8001,http://127.0.0.1:8001
```

> **Security Note**: Never commit `.env` or production secrets to source control. `.gitignore` is configured to exclude all `.env` files. Real cloud credentials are optional for local demo/testing; mock connectors activate automatically when credentials are absent.

---

## Local Setup & Quickstart

### 1. Database Infrastructure Setup (Docker Containers)

Start PostgreSQL and Neo4j via Docker Compose:

```bash
docker-compose up -d postgres neo4j
```

Verify running containers:

```bash
docker ps
```

### 2. Backend Setup & Virtual Environment

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # On Windows PowerShell/CMD
pip install -r requirements.txt
```

### 3. Run FastAPI Backend Server (Port 8001)

```bash
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

The application logs startup completion:
- **Root Info**: `http://127.0.0.1:8001/`
- **Swagger Docs**: `http://127.0.0.1:8001/docs`
- **ReDoc API**: `http://127.0.0.1:8001/redoc`

### 4. Frontend Setup & Run (Port 5173)

```bash
cd frontend
npm install
npm run dev
```

Open **`http://127.0.0.1:5173/`** in your browser.

---

## Docker Containerized Deployment

To build and launch the complete multi-container stack (Backend, Frontend, PostgreSQL, Neo4j):

```bash
docker-compose up --build -d
```

### Container Services

| Service | Container Name | Port Mapping | Healthcheck Probe |
| :--- | :--- | :--- | :--- |
| `postgres` | `twinops-postgres` | `5433:5432` | `pg_isready -U twinops_user -d twinops_db` |
| `neo4j` | `twinops-neo4j` | `7474:7474`, `7687:7687` | `cypher-shell RETURN 1` |
| `backend` | `twinops-backend` | `8001:8001` | `curl -f http://localhost:8001/health/live` |
| `frontend` | `twinops-frontend` | `5173:80` | Nginx HTTP Status `200 OK` |

---

## Health & Observability Endpoints

| Method | Endpoint | Description | Status Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Root application metadata & doc URLs | `200 OK` |
| `GET` | `/health` | Application status & timestamp | `200 OK` |
| `GET` | `/health/live` | Liveness probe for container orchestrators | `200 OK` |
| `GET` | `/health/ready` | Deep readiness probe (PostgreSQL + Neo4j) | `200 OK` / `503 Service Unavailable` |
| `GET` | `/api/v1/health/ready` | Versioned API readiness check | `200 OK` / `503 Service Unavailable` |

---

## API Endpoints Summary

### Cloud Accounts & Discovery (Phases 0–1, 9)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/cloud-accounts/` | List registered cloud accounts |
| `POST` | `/cloud-accounts/` | Register new AWS/Azure cloud account |
| `GET` | `/api/v1/resources` | List normalized discovered resources |
| `POST` | `/api/v1/resources/discover/{account_id}` | Trigger multi-cloud resource discovery |
| `POST` | `/api/v1/sync/account/{account_id}` | Trigger full end-to-end cloud sync (PostgreSQL + Neo4j + Digital Twin) |
| `GET` | `/api/v1/sync/status/{account_id}` | Retrieve cloud synchronization status & last synced timestamp |

### Digital Twin & Knowledge Graph (Phases 2–3)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/digital-twins` | List Digital Twin states |
| `POST` | `/api/v1/digital-twins/sync/{account_id}` | Sync PostgreSQL Digital Twins |
| `GET` | `/api/v1/digital-twins/topology/{account_id}` | Retrieve twin topology graph |
| `POST` | `/api/v1/knowledge-graph/sync/{account_id}` | Project twins to Neo4j Knowledge Graph |
| `GET` | `/api/v1/knowledge-graph/twin/{twin_id}/impact` | Graph impact & blast-radius assessment |

### Decision Intelligence & Multi-Agent AI (Phases 4–5)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/agents/health` | Multi-agent AI engine health status |
| `POST` | `/api/v1/agents/analyze` | Concurrent 4-agent evaluation (Cost, Perf, Sec, Rel) |
| `POST` | `/api/v1/decision/evaluate` | Multi-criteria scoring & candidate ranking |
| `POST` | `/api/v1/decision/recommend` | Generate explainable deployment recommendation report |

---

## Running Automated Tests

Run the full automated pytest suite (98 unit & integration tests covering Phases 0–9):

```bash
cd backend
.venv\Scripts\python.exe -m pytest -v
```

---

## Troubleshooting & Security Hardening

1. **Port Conflicts**: Ensure PostgreSQL is bound to port `5433` (or set `POSTGRES_PORT` in `.env`), Neo4j to `7687`, and Backend to `8001`.
2. **Database Resilience**: SQLAlchemy engine uses `pool_pre_ping=True` and connection pooling (`pool_size=10, max_overflow=20`) to handle transient database drops without crashing.
3. **Log Privacy**: The backend `RedactingFormatter` automatically replaces passwords, secret keys, API tokens, and credentials with `[REDACTED]` in log output.
4. **CORS Security**: CORS origins are restricted to configured values in `CORS_ORIGINS` (defaults to local dev ports `5173`, `3000`, `8001`, `8000`).
5. **Idempotent Sync**: Running `CloudSyncService.sync_cloud_account` repeatedly updates existing records in PostgreSQL and Neo4j (`MERGE`) without producing duplicate resources or twins.

---

## Team Modules

- **Member 1**: Multi-Cloud Infrastructure, Digital Twin, Knowledge Graph, & Multi-Agent Decision Layer (Phases 0–4)
- **Member 2**: Multi-Cloud Decision Intelligence & Recommendation Engine (Phase 5)
- **Member 3**: Adaptive Multi-Agent Negotiation Framework (AMNF)
- **Member 4**: Production Hardening, System Observability, Containerization, Real Cloud Ingestion & Digital Twin Synchronization (Phases 6–9)
