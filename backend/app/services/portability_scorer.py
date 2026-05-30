from __future__ import annotations
import yaml
from typing import Any, Dict, List
from app.models.schemas import PortabilityScorerInput, PortabilityScorerResult, PortabilityItem
from app.services.analyzer import _detect_service_type, _normalise_image

# Portability scores per service type (1 = high lock-in, 5 = fully portable)
_PORTABILITY_CATALOG: Dict[str, Dict[str, Any]] = {
    "postgres": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["CockroachDB (distributed, fully compatible)", "Supabase (managed Postgres)"],
    },
    "mysql": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["MariaDB (drop-in replacement)", "PostgreSQL (migration required)"],
    },
    "mongodb": {
        "score": 4, "label": "Mostly Portable",
        "lock_in": ["DocumentDB on AWS uses a compatible but not identical API"],
        "alternatives": ["FerretDB (Postgres-backed MongoDB-compatible)", "CouchDB"],
    },
    "redis": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["KeyDB (Redis-compatible, multi-threaded)", "Valkey (community fork)"],
    },
    "kafka": {
        "score": 4, "label": "Mostly Portable",
        "lock_in": ["AWS MSK and Azure Event Hubs have proprietary management APIs"],
        "alternatives": ["Redpanda (Kafka-compatible, lower latency)", "NATS JetStream"],
    },
    "rabbitmq": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["NATS (simpler, high-performance)", "ActiveMQ Artemis"],
    },
    "nginx": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["Traefik (cloud-native, auto-config)", "Caddy (automatic TLS)"],
    },
    "traefik": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["nginx", "Caddy"],
    },
    "elasticsearch": {
        "score": 3, "label": "Neutral",
        "lock_in": ["AWS OpenSearch has diverged from upstream Elasticsearch", "Elastic Cloud uses proprietary extensions"],
        "alternatives": ["OpenSearch (Apache 2.0 fork)", "Meilisearch (lightweight)", "Typesense"],
    },
    "prometheus": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["VictoriaMetrics (drop-in, higher performance)", "Grafana Mimir"],
    },
    "grafana": {
        "score": 5, "label": "Fully Portable",
        "lock_in": [],
        "alternatives": ["Grafana Cloud (managed)", "Netdata"],
    },
    "minio": {
        "score": 4, "label": "Mostly Portable",
        "lock_in": ["S3 API-compatible but not 100% feature-parity with AWS S3"],
        "alternatives": ["AWS S3", "Azure Blob Storage (S3-compatible endpoint)"],
    },
    "vault": {
        "score": 3, "label": "Neutral",
        "lock_in": ["HCP Vault is managed but proprietary", "API is non-standard"],
        "alternatives": ["AWS Secrets Manager", "Azure Key Vault", "Doppler"],
    },
    "keycloak": {
        "score": 4, "label": "Mostly Portable",
        "lock_in": ["Realm-specific config is non-portable without export/import"],
        "alternatives": ["Auth0 (managed)", "Ory Kratos (open source)", "Zitadel"],
    },
    "application": {
        "score": 4, "label": "Mostly Portable",
        "lock_in": ["May use cloud-provider SDKs internally (audit required)"],
        "alternatives": ["Ensure no hardcoded cloud SDKs; use environment-based config"],
    },
    "influxdb": {
        "score": 3, "label": "Neutral",
        "lock_in": ["InfluxDB 2.x uses proprietary Flux query language", "InfluxDB Cloud is managed/locked"],
        "alternatives": ["VictoriaMetrics + Prometheus", "TimescaleDB (Postgres-based)"],
    },
}

_EFFORT_MAP = {5: "Minimal", 4: "Low", 3: "Medium", 2: "High", 1: "Very High"}
_SCORE_LABELS = {5: "Fully Portable", 4: "Mostly Portable", 3: "Neutral", 2: "Some Lock-in", 1: "High Lock-in"}


def score_portability(inp: PortabilityScorerInput) -> PortabilityScorerResult:
    try:
        data = yaml.safe_load(inp.compose_yaml)
    except Exception as e:
        raise ValueError(f"Invalid YAML: {e}")

    services: Dict[str, Any] = data.get("services", {}) if isinstance(data, dict) else {}
    items: List[PortabilityItem] = []

    for svc_name, svc_def in services.items():
        if not isinstance(svc_def, dict):
            continue
        image = svc_def.get("image", svc_name)
        svc_type = _detect_service_type(image)
        catalog = _PORTABILITY_CATALOG.get(svc_type, _PORTABILITY_CATALOG["application"])

        items.append(PortabilityItem(
            service_name=svc_name,
            image=image,
            service_type=svc_type,
            portability_score=catalog["score"],
            portability_label=catalog["label"],
            lock_in_factors=catalog["lock_in"],
            portable_alternatives=catalog["alternatives"],
        ))

    if not items:
        avg = 5.0
    else:
        avg = round(sum(i.portability_score for i in items) / len(items), 1)

    overall_label = _SCORE_LABELS.get(round(avg), "Neutral")

    # Effort estimate
    if avg >= 4.5:
        effort = "Minimal — this stack is highly cloud-agnostic."
    elif avg >= 3.5:
        effort = "Low — a few services will need mapping but no major rewrites."
    elif avg >= 2.5:
        effort = "Medium — some proprietary APIs need replacing before migrating."
    else:
        effort = "High — significant vendor lock-in; plan a phased migration strategy."

    # Recommendations
    recs: List[str] = []
    locked = [i for i in items if i.portability_score <= 2]
    neutral = [i for i in items if i.portability_score == 3]
    if locked:
        names = ", ".join(i.service_name for i in locked)
        recs.append(f"High-priority: Replace or abstract locked services ({names}) before migrating providers.")
    if neutral:
        names = ", ".join(i.service_name for i in neutral)
        recs.append(f"Review neutral services ({names}) — use abstraction layers where possible.")
    recs.append("Avoid hardcoding cloud-provider SDK calls in application code; use environment-based config.")
    recs.append("Use container images from Docker Hub or neutral registries rather than provider-specific registries.")
    if avg >= 4:
        recs.append("This stack has excellent portability — switching providers is low risk.")

    return PortabilityScorerResult(
        overall_score=avg,
        overall_label=overall_label,
        items=items,
        recommendations=recs,
        migration_effort=effort,
    )
