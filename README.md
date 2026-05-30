# Cloud Service Analyser

A full-stack web application that helps engineering teams choose the right cloud provider for their workload. It has two modes:

1. **Compose Analyzer** — upload a `docker-compose.yml` and instantly compare managed cloud equivalents across **7 providers** (AWS, Azure, GCP, DigitalOcean, Oracle Cloud, IBM Cloud, Linode/Akamai) with real pricing data, gap analysis, and a consolidated comparison matrix.
2. **NFR Advisor** — fill in your Non-Functional Requirements (availability SLA, latency, throughput, compliance, team size, budget, etc.) and get a scored ranking of all 7 providers with per-service cost breakdowns, architecture notes, and auto-generated Terraform / CI/CD / Kubernetes / setup scripts for the provider you pick.

---

## Screenshots

| Compose Analyzer | NFR Advisor |
|---|---|
| Upload a `docker-compose.yml` → get service mappings, costs, and gap analysis | Answer ~35 NFR questions → ranked providers + scripts |

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18, Vite 5, Tailwind CSS 3, Axios |
| **Backend** | Python 3.11, FastAPI 0.104, Uvicorn 0.24, Pydantic v2 |
| **Serving** | nginx:alpine (frontend + API reverse proxy) |
| **Containerisation** | Docker + Docker Compose |

---

## Project Structure

```
CloudServices/
├── docker-compose.yml             # Single-command local run
├── README.md
│
├── backend/
│   ├── Dockerfile                 # python:3.11-slim, port 8000
│   ├── main.py                    # FastAPI app + all route definitions
│   ├── requirements.txt
│   └── app/
│       ├── models/
│       │   └── schemas.py         # Pydantic models (request & response)
│       └── services/
│           ├── cloud_catalog.py   # 23 service types × 7 providers, real pricing
│           ├── analyzer.py        # Compose analysis orchestration
│           ├── parser.py          # docker-compose YAML parser
│           ├── nfr_analyzer.py    # NFR scoring engine + actual cost tables
│           └── script_generator.py# Terraform / CI-CD / K8s / bash generator
│
└── frontend/
    ├── Dockerfile                 # Multi-stage: Node 20 build → nginx:alpine
    ├── nginx.conf                 # SPA fallback + /api/ proxy to backend
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── App.jsx                # Top-level layout + mode switcher
        ├── main.jsx
        ├── api/index.js           # Axios wrappers for all 4 endpoints
        └── components/
            ├── Header.jsx
            ├── FileUpload.jsx
            ├── ProviderSelector.jsx
            ├── AnalysisResults.jsx      # 5-tab results view
            ├── ConsolidatedTable.jsx    # All-services × all-providers matrix
            ├── ServiceCard.jsx
            ├── CostComparisonChart.jsx
            ├── MissingServicesPanel.jsx
            └── NFRAdvisorPage.jsx       # Full NFR wizard + script viewer
```

---

## Running Locally

### Option A — Docker (recommended, zero dependencies)

**Prerequisites:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Compose)

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/CloudServices.git
cd CloudServices

# 2. Build and start both containers
docker compose up --build

# 3. Open the app
#    http://localhost
```

To stop:

```bash
docker compose down
```

To rebuild after code changes:

```bash
docker compose build --no-cache
docker compose up -d
```

> **Note:** The backend is not exposed on any host port — all traffic is routed through the nginx frontend container at `http://localhost`. The nginx config proxies `/api/*` requests to the backend service over the internal Docker network.

---

### Option B — Run services manually (development)

**Prerequisites:** Python 3.11+, Node.js 20+

#### Backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the API server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API is available at `http://localhost:8000`  
Interactive docs at `http://localhost:8000/docs`

#### Frontend

Open a **second** terminal:

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

App is available at `http://localhost:5173`

> In development mode the Vite dev server proxies `/api/*` to `http://localhost:8000` (configured in `vite.config.js`).

---

## Features

### Compose Analyzer

| Feature | Detail |
|---|---|
| **Service detection** | 23 service types: Postgres, MySQL, MSSQL, MongoDB, Redis, Memcached, RabbitMQ, Kafka, Elasticsearch, Nginx, Traefik, HAProxy, Prometheus, Grafana, MinIO, Keycloak, Cassandra, InfluxDB, Vault, Jaeger, Zipkin, ZooKeeper, and custom app images |
| **7 cloud providers** | AWS · Azure · GCP · DigitalOcean · Oracle Cloud · IBM Cloud · Linode/Akamai |
| **Real pricing** | Min / Typical / Max monthly USD per service per provider (sourced from public pricing pages) |
| **Provider presets** | One-click select: Big 3, Budget, Enterprise, Full Comparison |
| **Gap analysis** | Detects missing: Load Balancer, Monitoring, Logging, Secrets Manager, Container Registry, Backup, CDN, API Gateway, WAF |
| **Consolidated matrix** | All services (detected + missing) × selected providers in a single comparison table, best price highlighted |
| **Sensitive env detection** | Flags services with passwords / keys / tokens in environment variables |
| **5-tab results view** | Overview · By Service · Cost Summary · Missing Services · All Services |

### NFR Advisor

| Feature | Detail |
|---|---|
| **35 NFR inputs** | Availability SLA, latency p99, throughput RPS, concurrent users, storage, compliance (HIPAA / GDPR / SOC2 / PCI-DSS / FedRAMP / ISO27001), regions, multi-region, DR, scaling pattern, container strategy, team expertise, growth expectation, budget, service types, environment |
| **Actual cost calculation** | Sums real catalog prices per selected service type per provider; scales with concurrent users, throughput, multi-region, and DR multipliers |
| **Weighted scoring** | 6 dimensions: reliability, compliance, cost fit, scalability, team expertise, region coverage |
| **Architecture notes** | Auto-generated recommendations (multi-AZ, K8s HPA, CDN edge caching, etc.) |
| **Script generation** | Terraform HCL, GitHub Actions / GitLab CI / Jenkins / Azure DevOps pipelines, Kubernetes manifests, setup.sh bash script — all generated for the selected provider |
| **Script viewer** | Category sidebar + file tabs + syntax-highlighted dark code block + Copy / Download buttons |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/analyze` | Upload a `docker-compose.yml` (multipart form). Returns full `AnalysisResult` |
| `GET` | `/api/catalog` | Returns the full service catalog (all 23 types × 7 providers) |
| `POST` | `/api/nfr/analyze` | NFR scoring. Body: `NFRInput` JSON. Returns `NFRAnalysisResult` |
| `POST` | `/api/scripts/generate` | Script generation. Body: `ScriptRequest` JSON. Returns `ScriptGenerationResult` |
| `GET` | `/api/health` | Liveness check |

Full request / response schemas: `backend/app/models/schemas.py`  
Interactive docs (when running locally): `http://localhost:8000/docs`

---

## Environment Variables

The backend accepts optional environment variables. Create a `backend/.env` file for local development:

```env
# Optional — only required if AI-powered analysis is enabled in future
OPENAI_API_KEY=sk-...
```

No environment variables are required to run the app in its current rule-based mode.

---

## Sample docker-compose.yml for Testing

Paste this into the Compose Analyzer to see it in action:

```yaml
version: "3.9"
services:
  api:
    image: myapp/api:latest
    environment:
      DB_PASSWORD: secret123
      REDIS_URL: redis://cache:6379
    depends_on:
      - db
      - cache
      - queue

  db:
    image: postgres:15
    environment:
      POSTGRES_PASSWORD: secret

  cache:
    image: redis:7-alpine

  queue:
    image: rabbitmq:3-management

  search:
    image: elasticsearch:8.11.0

  storage:
    image: minio/minio

  metrics:
    image: prom/prometheus

  dashboard:
    image: grafana/grafana
```

---

## Supported Cloud Providers

| Provider | Label | Best For |
|---|---|---|
| **aws** | Amazon Web Services | Enterprise, compliance-heavy, broadest service catalog |
| **azure** | Microsoft Azure | Microsoft-stack shops, hybrid cloud, HIPAA / FedRAMP |
| **gcp** | Google Cloud Platform | Data/ML workloads, Kubernetes-native, global networking |
| **digitalocean** | DigitalOcean | Startups, developer-friendly, predictable pricing |
| **oracle** | Oracle Cloud Infrastructure | Always Free tier, database-centric workloads |
| **ibm** | IBM Cloud | Regulated industries, mainframe integration, Watson AI |
| **linode** | Linode (Akamai Cloud) | Budget-conscious, simple VMs and managed DBs |

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "feat: add my feature"`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## License

MIT
