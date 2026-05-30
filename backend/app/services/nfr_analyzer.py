from __future__ import annotations
from app.models.schemas import NFRInput, NFRProviderScore, NFRAnalysisResult

# ──────────────────────────────────────────────────────────────────────────────
# Provider capability profiles
# ──────────────────────────────────────────────────────────────────────────────
PROVIDER_PROFILES: dict[str, dict] = {
    "aws": {
        "label": "Amazon Web Services",
        "sla_max_pct": 99.999,
        "compliance": ["HIPAA", "GDPR", "SOC2", "PCI-DSS", "FedRAMP", "ISO27001", "HITRUST", "CCPA"],
        "region_count": 33,
        "cost_factor": 1.2,
        "expertise_fit": ["mid", "enterprise"],
        "enterprise_grade": True,
        "ml_capable": True,
        "free_tier": True,
        "multi_region_native": True,
        "kubernetes_managed": True,
        "serverless": True,
    },
    "azure": {
        "label": "Microsoft Azure",
        "sla_max_pct": 99.999,
        "compliance": ["HIPAA", "GDPR", "SOC2", "PCI-DSS", "FedRAMP", "ISO27001", "HITRUST", "CCPA"],
        "region_count": 60,
        "cost_factor": 1.25,
        "expertise_fit": ["mid", "enterprise"],
        "enterprise_grade": True,
        "ml_capable": True,
        "free_tier": True,
        "multi_region_native": True,
        "kubernetes_managed": True,
        "serverless": True,
    },
    "gcp": {
        "label": "Google Cloud Platform",
        "sla_max_pct": 99.99,
        "compliance": ["HIPAA", "GDPR", "SOC2", "PCI-DSS", "ISO27001", "CCPA"],
        "region_count": 40,
        "cost_factor": 1.0,
        "expertise_fit": ["mid", "enterprise"],
        "enterprise_grade": True,
        "ml_capable": True,
        "free_tier": True,
        "multi_region_native": True,
        "kubernetes_managed": True,
        "serverless": True,
    },
    "digitalocean": {
        "label": "DigitalOcean",
        "sla_max_pct": 99.99,
        "compliance": ["SOC2"],
        "region_count": 14,
        "cost_factor": 0.5,
        "expertise_fit": ["startup", "mid"],
        "enterprise_grade": False,
        "ml_capable": False,
        "free_tier": False,
        "multi_region_native": False,
        "kubernetes_managed": True,
        "serverless": True,
    },
    "oracle": {
        "label": "Oracle Cloud Infrastructure",
        "sla_max_pct": 99.99,
        "compliance": ["HIPAA", "GDPR", "SOC2", "PCI-DSS", "FedRAMP", "ISO27001"],
        "region_count": 46,
        "cost_factor": 0.8,
        "expertise_fit": ["mid", "enterprise"],
        "enterprise_grade": True,
        "ml_capable": False,
        "free_tier": True,
        "multi_region_native": False,
        "kubernetes_managed": True,
        "serverless": True,
    },
    "ibm": {
        "label": "IBM Cloud",
        "sla_max_pct": 99.99,
        "compliance": ["HIPAA", "GDPR", "SOC2", "PCI-DSS", "FedRAMP", "ISO27001", "HITRUST"],
        "region_count": 20,
        "cost_factor": 1.3,
        "expertise_fit": ["enterprise"],
        "enterprise_grade": True,
        "ml_capable": True,
        "free_tier": True,
        "multi_region_native": False,
        "kubernetes_managed": True,
        "serverless": True,
    },
    "linode": {
        "label": "Linode (Akamai Cloud)",
        "sla_max_pct": 99.9,
        "compliance": ["SOC2"],
        "region_count": 11,
        "cost_factor": 0.4,
        "expertise_fit": ["startup", "mid"],
        "enterprise_grade": False,
        "ml_capable": False,
        "free_tier": False,
        "multi_region_native": False,
        "kubernetes_managed": True,
        "serverless": False,
    },
}

# ──────────────────────────────────────────────────────────────────────────────
# Actual catalog-sourced monthly costs per service type per provider (USD)
# Prices reflect typical production tier, researched from public pricing pages
# ──────────────────────────────────────────────────────────────────────────────
ACTUAL_SERVICE_COSTS: dict[str, dict[str, float]] = {
    # Managed relational/NoSQL database (smallest production tier)
    "database": {
        "aws": 65,           # RDS PostgreSQL db.t4g.small Single-AZ
        "azure": 55,         # PostgreSQL Flexible Burstable B2ms (2vCPU/4GB)
        "gcp": 50,           # Cloud SQL db-g1-small (0.5 vCPU / 1.7 GB)
        "digitalocean": 50,  # Managed PostgreSQL 1-node Basic
        "oracle": 55,        # PostgreSQL on VM.Standard.E4.Flex 1 OCPU
        "ibm": 85,           # IBM Databases for PostgreSQL Standard (2 GB RAM)
        "linode": 50,        # Akamai Managed PostgreSQL 1-node
    },
    # Managed in-memory cache (Redis / Memcached)
    "cache": {
        "aws": 40,           # ElastiCache for Redis cache.t4g.micro (0.5 GB)
        "azure": 45,         # Azure Cache for Redis Basic C1 (1 GB)
        "gcp": 45,           # Memorystore for Redis Basic 1 GB
        "digitalocean": 40,  # Managed Redis 1-node Basic (1 GB)
        "oracle": 0,         # OCI Cache (Redis-compatible) Always Free 2 GB
        "ibm": 55,           # IBM Databases for Redis Standard (1 GB / 2 members)
        "linode": 38,        # Akamai Managed Redis 1-node (1 GB)
    },
    # Managed message queue / pub-sub / streaming
    "queue": {
        "aws": 5,            # Amazon SQS pay-per-use ~1 M msgs/day
        "azure": 20,         # Azure Service Bus Standard
        "gcp": 15,           # Cloud Pub/Sub pay-per-use ~5 GB/mo data
        "digitalocean": 40,  # Managed Kafka basic (smallest node)
        "oracle": 1,         # OCI Queue pay-per-use (1 M msg/mo free)
        "ibm": 0,            # IBM MQ on Cloud Lite plan (free)
        "linode": 35,        # RabbitMQ self-managed on Linode 2 GB
    },
    # Managed object / blob storage (50 GB baseline)
    "storage": {
        "aws": 15,           # Amazon S3 50 GB + typical PUT/GET requests
        "azure": 14,         # Azure Blob LRS Hot 50 GB
        "gcp": 12,           # Cloud Storage Standard 50 GB
        "digitalocean": 5,   # Spaces 250 GB base flat fee
        "oracle": 2,         # OCI Object Storage 50 GB (10 GB Always Free)
        "ibm": 5,            # IBM Cloud Object Storage Lite+ 50 GB
        "linode": 5,         # Linode Object Storage 250 GB base flat fee
    },
    # Managed Kubernetes cluster + 3 small worker nodes
    "container": {
        "aws": 173,          # EKS $73/mo + 3× t3.medium @ $33 each
        "azure": 105,        # AKS free control-plane + 3× Standard_B2s @ $35 each
        "gcp": 170,          # GKE $73/mo + 3× e2-standard-2 @ $32 each
        "digitalocean": 144, # DOKS 3× Basic 2 vCPU/4 GB @ $48 each
        "oracle": 90,        # OKE free control-plane + 3× VM.Standard.E4.Flex 1 OCPU
        "ibm": 180,          # IKS 3× standard worker nodes
        "linode": 36,        # LKE 3× Linode 2 GB @ $12 each
    },
    # Serverless / FaaS (Lambda / Functions / Cloud Run)
    "serverless": {
        "aws": 10,           # AWS Lambda + API Gateway — typical small app
        "azure": 10,         # Azure Functions Consumption plan
        "gcp": 8,            # Cloud Run + Cloud Functions
        "digitalocean": 5,   # App Platform Functions
        "oracle": 2,         # Oracle Functions (pay-per-use)
        "ibm": 10,           # IBM Code Engine
        "linode": 0,         # Not available natively
    },
    # CDN / edge delivery (100 GB outbound/mo)
    "cdn": {
        "aws": 20,           # CloudFront 100 GB transfer
        "azure": 15,         # Azure CDN 100 GB
        "gcp": 12,           # Cloud CDN 100 GB
        "digitalocean": 0,   # Spaces CDN included with Spaces subscription
        "oracle": 15,        # OCI CDN 100 GB
        "ibm": 20,           # IBM Cloud CDN 100 GB
        "linode": 0,         # Akamai CDN (basic included via Akamai)
    },
    # Secrets / key management
    "secrets": {
        "aws": 5,            # AWS Secrets Manager ~10 secrets + API calls
        "azure": 5,          # Azure Key Vault Standard ~100K operations
        "gcp": 2,            # GCP Secret Manager ~10 secret versions
        "digitalocean": 0,   # App Platform env vars (included)
        "oracle": 5,         # OCI Vault
        "ibm": 10,           # IBM Secrets Manager
        "linode": 10,        # HashiCorp Vault self-managed on Linode 1 GB
    },
    # Managed monitoring / observability
    "monitoring": {
        "aws": 20,           # CloudWatch metrics + dashboards + 5 alarms
        "azure": 18,         # Azure Monitor + App Insights basic ingestion
        "gcp": 15,           # Cloud Monitoring + Managed Prometheus
        "digitalocean": 5,   # DigitalOcean Monitoring (built-in)
        "oracle": 0,         # OCI Monitoring Always Free (500 M datapoints)
        "ibm": 18,           # IBM Cloud Monitoring Graduated tier
        "linode": 10,        # Linode Longview Pro
    },
    # Managed search engine (1-node dev/small-prod cluster)
    "search": {
        "aws": 100,          # Amazon OpenSearch t3.small.search 1-node
        "azure": 75,         # Azure AI Search Basic tier
        "gcp": 120,          # Elastic Cloud on GCP 4 GB RAM
        "digitalocean": 75,  # Elasticsearch on Droplet 4 GB
        "oracle": 90,        # OCI OpenSearch 3-node dev cluster
        "ibm": 110,          # IBM Databases for Elasticsearch Standard
        "linode": 80,        # Elasticsearch on Linode 4 GB Marketplace
    },
    # Transactional email service (~30 K emails/mo)
    "email": {
        "aws": 3,            # Amazon SES 30 K emails/mo
        "azure": 3,          # Azure Communication Services Email
        "gcp": 5,            # SendGrid Essentials via Marketplace
        "digitalocean": 15,  # Mailgun via partner listing
        "oracle": 5,         # OCI Email Delivery
        "ibm": 10,           # IBM Cloud Email
        "linode": 10,        # Mailgun / SendGrid partner
    },
    # ML / AI platform base (notebook + small training instance)
    "ml": {
        "aws": 100,          # SageMaker Studio + ml.t3.medium notebook
        "azure": 80,         # Azure ML compute cluster (DS2 v2)
        "gcp": 90,           # Vertex AI Workbench user-managed notebook
        "digitalocean": 50,  # GPU Droplet RTX 4000 ($0.60/hr × 80 h)
        "oracle": 40,        # OCI Data Science VM.Standard.E4.Flex
        "ibm": 100,          # IBM watsonx / Watson Studio Standard
        "linode": 0,         # Not available natively
    },
}

# Compute costs when "container" is NOT in service_types
# Managed K8s cluster (control plane + 3 small nodes) — same as container above
COMPUTE_COSTS: dict[str, float] = {
    "aws": 173,
    "azure": 105,
    "gcp": 170,
    "digitalocean": 144,
    "oracle": 90,
    "ibm": 180,
    "linode": 36,
}

# Base VM compute (2 small app servers, no orchestration)
BASE_COMPUTE_COSTS: dict[str, float] = {
    "aws": 60,           # 2× t3.small @ $15 + OS + network
    "azure": 50,         # 2× B1ms VMs
    "gcp": 45,           # 2× e2-small
    "digitalocean": 24,  # 2× Basic 1 vCPU/1 GB Droplets @ $12 each
    "oracle": 0,         # Always Free 2× VM.Standard.E2.1.Micro
    "ibm": 60,           # 2× VSI cx2.2x4
    "linode": 12,        # 2× Nanode 1 GB @ $6 each
}

# Additional storage cost per GB/month beyond managed storage base (50 GB)
STORAGE_COST_PER_GB: dict[str, float] = {
    "aws": 0.023,
    "azure": 0.018,
    "gcp": 0.020,
    "digitalocean": 0.020,
    "oracle": 0.0255,
    "ibm": 0.021,
    "linode": 0.020,
}

# ──────────────────────────────────────────────────────────────────────────────
# Recommended services per provider
# ──────────────────────────────────────────────────────────────────────────────
SERVICE_RECOMMENDATIONS: dict[str, dict[str, str]] = {
    "aws": {
        "database": "Amazon RDS / Aurora",
        "cache": "Amazon ElastiCache (Redis)",
        "queue": "Amazon SQS / SNS",
        "storage": "Amazon S3",
        "container": "Amazon EKS / ECS Fargate",
        "serverless": "AWS Lambda + API Gateway",
        "cdn": "Amazon CloudFront",
        "secrets": "AWS Secrets Manager",
        "monitoring": "Amazon CloudWatch + X-Ray",
        "ml": "Amazon SageMaker",
        "search": "Amazon OpenSearch",
        "email": "Amazon SES",
    },
    "azure": {
        "database": "Azure Database for PostgreSQL",
        "cache": "Azure Cache for Redis",
        "queue": "Azure Service Bus",
        "storage": "Azure Blob Storage",
        "container": "Azure Kubernetes Service (AKS)",
        "serverless": "Azure Functions + APIM",
        "cdn": "Azure CDN / Front Door",
        "secrets": "Azure Key Vault",
        "monitoring": "Azure Monitor + App Insights",
        "ml": "Azure Machine Learning",
        "search": "Azure AI Search",
        "email": "Azure Communication Services",
    },
    "gcp": {
        "database": "Cloud SQL / AlloyDB",
        "cache": "Memorystore (Redis)",
        "queue": "Cloud Pub/Sub",
        "storage": "Cloud Storage",
        "container": "Google Kubernetes Engine (GKE)",
        "serverless": "Cloud Run + Cloud Functions",
        "cdn": "Cloud CDN + Cloud Armor",
        "secrets": "Secret Manager",
        "monitoring": "Cloud Monitoring + Trace",
        "ml": "Vertex AI",
        "search": "Vertex AI Search",
        "email": "SendGrid via Marketplace",
    },
    "digitalocean": {
        "database": "Managed PostgreSQL / MySQL",
        "cache": "Managed Redis",
        "queue": "Managed Kafka",
        "storage": "Spaces Object Storage",
        "container": "Kubernetes (DOKS)",
        "serverless": "App Platform Functions",
        "cdn": "Spaces CDN",
        "secrets": "App Platform Env Secrets",
        "monitoring": "DO Monitoring + Grafana",
        "ml": "Not available natively",
        "search": "Elasticsearch (self-managed)",
        "email": "Mailgun / SendGrid",
    },
    "oracle": {
        "database": "Autonomous Database / MySQL HW",
        "cache": "OCI Cache (Redis)",
        "queue": "OCI Queue Service",
        "storage": "OCI Object Storage",
        "container": "Container Engine (OKE)",
        "serverless": "Oracle Functions",
        "cdn": "OCI CDN",
        "secrets": "OCI Vault",
        "monitoring": "OCI Monitoring / Logging",
        "ml": "OCI Data Science",
        "search": "OCI Search (OpenSearch)",
        "email": "OCI Email Delivery",
    },
    "ibm": {
        "database": "Db2 / PostgreSQL on Cloud",
        "cache": "Databases for Redis",
        "queue": "Event Streams (Kafka) / IBM MQ",
        "storage": "Cloud Object Storage",
        "container": "IBM Kubernetes Service (IKS)",
        "serverless": "IBM Cloud Functions / Code Engine",
        "cdn": "IBM Cloud CDN",
        "secrets": "IBM Secrets Manager",
        "monitoring": "IBM Instana / LogDNA",
        "ml": "watsonx / Watson Studio",
        "search": "Watson Discovery",
        "email": "IBM Cloud Email",
    },
    "linode": {
        "database": "Managed PostgreSQL / MySQL",
        "cache": "Redis (self-managed Linode)",
        "queue": "RabbitMQ / Kafka (self-managed)",
        "storage": "Linode Object Storage",
        "container": "Linode Kubernetes Engine (LKE)",
        "serverless": "Not available natively",
        "cdn": "Akamai CDN",
        "secrets": "Self-managed (HashiCorp Vault)",
        "monitoring": "Linode Cloud Manager + Grafana",
        "ml": "Not available natively",
        "search": "Elasticsearch (self-managed)",
        "email": "Mailgun / SendGrid",
    },
}


def _sla_to_float(sla_str: str) -> float:
    try:
        return float(str(sla_str).replace("%", "").strip())
    except Exception:
        return 99.9


def _score_provider(provider_key: str, nfr: NFRInput) -> NFRProviderScore:
    p = PROVIDER_PROFILES[provider_key]
    required_sla = _sla_to_float(nfr.availability_sla)

    # 1. Reliability / SLA score
    if p["sla_max_pct"] >= required_sla:
        reliability_score = 100.0
    elif p["sla_max_pct"] >= required_sla - 0.01:
        reliability_score = 55.0
    else:
        reliability_score = 20.0

    # 2. Compliance score
    if nfr.compliance:
        met = [c for c in nfr.compliance if c in p["compliance"]]
        compliance_score = (len(met) / len(nfr.compliance)) * 100.0
    else:
        compliance_score = 100.0

    # 3. Cost fit score — lower cost_factor = higher score
    max_factor = max(v["cost_factor"] for v in PROVIDER_PROFILES.values())
    cost_score = ((max_factor - p["cost_factor"]) / max_factor) * 100.0
    rough_monthly = p["cost_factor"] * 200.0
    if nfr.monthly_budget_usd > 0 and rough_monthly > nfr.monthly_budget_usd:
        penalty = min(40, (rough_monthly - nfr.monthly_budget_usd) / nfr.monthly_budget_usd * 30)
        cost_score = max(0, cost_score - penalty)

    # 4. Scalability fit
    scalability_score = 100.0
    if nfr.scaling_pattern == "serverless" and not p["serverless"]:
        scalability_score -= 40
    if nfr.multi_region and not p["multi_region_native"]:
        scalability_score -= 20
    if nfr.expected_growth == "hypergrowth" and not p["enterprise_grade"]:
        scalability_score -= 30
    if nfr.container_strategy == "kubernetes" and not p["kubernetes_managed"]:
        scalability_score -= 20
    scalability_score = max(0.0, scalability_score)

    # 5. Team expertise fit
    if nfr.team_expertise in p["expertise_fit"]:
        expertise_score = 100.0
    elif nfr.team_expertise == "startup" and "mid" in p["expertise_fit"]:
        expertise_score = 60.0
    else:
        expertise_score = 30.0

    # 6. Region coverage
    required_r = max(1, len(nfr.regions))
    if p["region_count"] >= required_r * 2:
        region_score = 100.0
    elif p["region_count"] >= required_r:
        region_score = 75.0
    else:
        region_score = 40.0

    # Weighted total — compliance-heavy when compliance is specified
    if nfr.compliance:
        w = {"r": 0.20, "c": 0.30, "co": 0.20, "s": 0.15, "e": 0.10, "rg": 0.05}
    else:
        w = {"r": 0.25, "c": 0.05, "co": 0.30, "s": 0.20, "e": 0.12, "rg": 0.08}

    total = (
        reliability_score * w["r"]
        + compliance_score * w["c"]
        + cost_score       * w["co"]
        + scalability_score * w["s"]
        + expertise_score  * w["e"]
        + region_score     * w["rg"]
    )

    # Strengths / weaknesses
    strengths, weaknesses = [], []
    if reliability_score == 100:
        strengths.append(f"Meets {nfr.availability_sla}% availability SLA")
    else:
        weaknesses.append(f"Max SLA {p['sla_max_pct']}% — may fall short of {nfr.availability_sla}%")

    if nfr.compliance:
        met_list = [c for c in nfr.compliance if c in p["compliance"]]
        missing  = [c for c in nfr.compliance if c not in p["compliance"]]
        if met_list:
            strengths.append(f"Compliance covered: {', '.join(met_list)}")
        if missing:
            weaknesses.append(f"Compliance gaps: {', '.join(missing)}")

    if p["cost_factor"] < 0.6:
        strengths.append("Very cost-effective — lowest price tier")
    elif p["cost_factor"] > 1.2:
        weaknesses.append("Higher pricing compared to alternatives")

    if nfr.team_expertise in p["expertise_fit"]:
        strengths.append(f"Excellent fit for {nfr.team_expertise} teams")
    else:
        weaknesses.append(f"Steeper learning curve for {nfr.team_expertise} teams")

    if p["ml_capable"] and nfr.project_type == "ml":
        strengths.append("Native ML/AI platform available")
    if p["multi_region_native"] and nfr.multi_region:
        strengths.append("Native multi-region support")
    if p["free_tier"]:
        strengths.append("Free tier available for prototyping")
    if not p["enterprise_grade"] and nfr.expected_growth in ["high", "hypergrowth"]:
        weaknesses.append("May face limits under high-growth workloads")

    # Recommended services
    recs = SERVICE_RECOMMENDATIONS.get(provider_key, {})
    if nfr.service_types:
        svc_recs = {s: recs.get(s, "See provider docs") for s in nfr.service_types}
    else:
        svc_recs = dict(list(recs.items())[:6])

    # ── Estimated monthly cost from actual catalog prices ──────────────────
    svcs = set(nfr.service_types)
    # If none selected, infer sensible defaults from project_type
    if not svcs:
        _defaults: dict[str, set[str]] = {
            "web_api":        {"database", "cache"},
            "microservices":  {"database", "cache", "queue"},
            "data_pipeline":  {"database", "queue", "storage"},
            "ml":             {"database", "storage", "ml"},
            "iot":            {"queue", "storage", "database"},
            "mobile_backend": {"database", "cache", "storage"},
        }
        svcs = _defaults.get(nfr.project_type, {"database"})

    # Sum actual service catalog costs
    service_total: float = sum(
        ACTUAL_SERVICE_COSTS.get(s, {}).get(provider_key, 0.0) for s in svcs
    )

    # Add compute — K8s cluster if container in services or strategy is k8s,
    # otherwise base VMs; avoid double-counting if "container" already in svcs
    if "container" not in svcs:
        if nfr.container_strategy == "kubernetes":
            service_total += COMPUTE_COSTS.get(provider_key, 100.0)
        else:
            service_total += BASE_COMPUTE_COSTS.get(provider_key, 50.0)

    # Extra storage beyond the 50 GB covered by the "storage" service type
    storage_base_gb = 50.0 if "storage" in svcs else 0.0
    extra_gb = max(0.0, nfr.data_storage_gb - storage_base_gb)
    service_total += extra_gb * STORAGE_COST_PER_GB.get(provider_key, 0.023)

    # Scale with traffic load
    if nfr.concurrent_users > 10_000:
        service_total *= 1.5
    elif nfr.concurrent_users > 5_000:
        service_total *= 1.25
    elif nfr.concurrent_users > 1_000:
        service_total *= 1.1

    if nfr.throughput_rps > 1_000:
        service_total *= 1.3
    elif nfr.throughput_rps > 500:
        service_total *= 1.15

    # Topology multipliers
    if nfr.multi_region:
        service_total *= 2.0   # active-active cross-region roughly doubles cost
    if nfr.disaster_recovery:
        service_total *= 1.3   # warm standby adds ~30 %

    estimated_cost = round(service_total, 0)

    return NFRProviderScore(
        provider=provider_key,
        label=p["label"],
        score=round(total, 1),
        reliability_fit=round(reliability_score, 1),
        compliance_fit=round(compliance_score, 1),
        cost_fit=round(cost_score, 1),
        scalability_fit=round(scalability_score, 1),
        strengths=strengths,
        weaknesses=weaknesses,
        recommended_services=svc_recs,
        estimated_monthly_cost=estimated_cost,
    )


def analyze_nfr(nfr: NFRInput) -> NFRAnalysisResult:
    scores = sorted(
        [_score_provider(k, nfr) for k in PROVIDER_PROFILES],
        key=lambda s: s.score,
        reverse=True,
    )
    top = scores[0]

    # Compliance notes
    compliance_notes: list[str] = []
    if nfr.compliance:
        for cert in nfr.compliance:
            providers_with = [k for k, v in PROVIDER_PROFILES.items() if cert in v["compliance"]]
            compliance_notes.append(f"{cert}: supported by {', '.join(p.capitalize() for p in providers_with)}")

    # Architecture notes
    arch_notes: list[str] = []
    if nfr.multi_region:
        arch_notes.append("Multi-region: use global load balancer + active-active replication")
    if nfr.disaster_recovery:
        arch_notes.append("DR required: cross-region backups + automated failover routing (RTO/RPO targets)")
    if nfr.scaling_pattern == "serverless":
        arch_notes.append("Serverless pattern: FaaS + managed services → zero infra management overhead")
    if nfr.container_strategy == "kubernetes":
        arch_notes.append("Kubernetes: managed K8s (EKS/AKS/GKE/LKE) with HPA + cluster autoscaler")
    if _sla_to_float(nfr.availability_sla) >= 99.99:
        arch_notes.append("High SLA: multi-AZ deployments + health checks + automated failover required")
    if nfr.latency_p99_ms < 100:
        arch_notes.append("Sub-100ms p99: CDN edge caching + connection pooling + read replicas")
    if nfr.data_storage_gb > 1000:
        arch_notes.append("Large data: tiered storage (hot/warm/cold) + object lifecycle policies")
    if nfr.project_type == "ml":
        arch_notes.append("ML workload: GPU-backed instances + managed training pipelines + feature store")

    # Cost breakdown for top provider — use actual service costs
    top_key = top.provider
    top_svcs = set(nfr.service_types)
    if not top_svcs:
        _defs: dict[str, set[str]] = {
            "web_api":        {"database", "cache"},
            "microservices":  {"database", "cache", "queue"},
            "data_pipeline":  {"database", "queue", "storage"},
            "ml":             {"database", "storage", "ml"},
            "iot":            {"queue", "storage", "database"},
            "mobile_backend": {"database", "cache", "storage"},
        }
        top_svcs = _defs.get(nfr.project_type, {"database"})

    cost_breakdown: dict[str, float] = {}
    for svc in sorted(top_svcs):
        cost = ACTUAL_SERVICE_COSTS.get(svc, {}).get(top_key, 0.0)
        if cost > 0:
            cost_breakdown[svc] = cost

    # Compute entry
    if "container" not in top_svcs:
        if nfr.container_strategy == "kubernetes":
            cost_breakdown["compute (k8s)"] = COMPUTE_COSTS.get(top_key, 100.0)
        else:
            cost_breakdown["compute (vms)"] = BASE_COMPUTE_COSTS.get(top_key, 50.0)

    # Storage overage
    storage_base = 50.0 if "storage" in top_svcs else 0.0
    extra = max(0.0, nfr.data_storage_gb - storage_base)
    if extra > 0:
        cost_breakdown["storage (extra)"] = round(extra * STORAGE_COST_PER_GB.get(top_key, 0.023), 2)

    # Round all entries
    cost_breakdown = {k: round(v, 0) for k, v in cost_breakdown.items()}

    reasoning = (
        f"Scored {len(PROVIDER_PROFILES)} providers across availability, compliance, cost, "
        f"scalability, expertise fit, and region coverage. "
        f"{top.label} leads with {top.score}/100. "
    )
    if nfr.compliance:
        reasoning += f"Compliance requirements ({', '.join(nfr.compliance)}) significantly narrowed the field. "
    if nfr.monthly_budget_usd < 300:
        reasoning += f"Budget of ${nfr.monthly_budget_usd}/mo favours lower-cost providers. "

    return NFRAnalysisResult(
        ai_powered=False,
        reasoning=reasoning,
        recommended_provider=top.provider,
        recommended_provider_label=top.label,
        scores=scores,
        architecture_notes=arch_notes,
        compliance_notes=compliance_notes,
        cost_breakdown=cost_breakdown,
    )
