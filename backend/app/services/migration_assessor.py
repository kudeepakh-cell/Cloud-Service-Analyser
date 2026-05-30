from __future__ import annotations
import yaml
from typing import Any, Dict, List
from app.models.schemas import MigrationReadinessInput, MigrationReadinessResult, ServiceMigrationItem
from app.services.analyzer import _detect_service_type
from app.services.portability_scorer import _PORTABILITY_CATALOG

_STATEFUL_TYPES = {"postgres", "mysql", "mongodb", "mssql", "cassandra", "influxdb", "minio", "redis", "elasticsearch"}

_EFFORT_BY_TYPE: Dict[str, Dict[str, str]] = {
    "postgres":      {"effort": "Low",    "risk": "Low",    "notes": "Many managed equivalents (RDS, Cloud SQL). Schema migration tools available."},
    "mysql":         {"effort": "Low",    "risk": "Low",    "notes": "Well-supported managed equivalents across all providers."},
    "mongodb":       {"effort": "Medium", "risk": "Medium", "notes": "API differences between self-hosted MongoDB and DocumentDB/Atlas require testing."},
    "redis":         {"effort": "Low",    "risk": "Low",    "notes": "ElastiCache, Azure Cache for Redis are drop-in compatible."},
    "kafka":         {"effort": "Medium", "risk": "Medium", "notes": "Managed Kafka (MSK, Event Hubs) has API differences in management plane."},
    "rabbitmq":      {"effort": "Low",    "risk": "Low",    "notes": "Amazon MQ, Azure Service Bus offer AMQP-compatible endpoints."},
    "nginx":         {"effort": "Low",    "risk": "Low",    "notes": "Replace with managed load balancer or keep container in orchestrator."},
    "traefik":       {"effort": "Low",    "risk": "Low",    "notes": "Keep as-is in Kubernetes or replace with cloud ALB."},
    "elasticsearch": {"effort": "Medium", "risk": "Medium", "notes": "AWS OpenSearch is a fork with API differences; test all queries."},
    "prometheus":    {"effort": "Low",    "risk": "Low",    "notes": "Keep self-hosted or migrate to managed (Grafana Cloud, Azure Monitor)."},
    "grafana":       {"effort": "Low",    "risk": "Low",    "notes": "Keep self-hosted or use Grafana Cloud with existing dashboards."},
    "vault":         {"effort": "High",   "risk": "High",   "notes": "HCP Vault or cloud secrets managers require application-layer changes."},
    "keycloak":      {"effort": "Medium", "risk": "High",   "notes": "Migration to managed IdP (Cognito, Entra ID) requires OIDC/SAML reconfiguration."},
    "influxdb":      {"effort": "Medium", "risk": "Medium", "notes": "InfluxDB Cloud or TimescaleDB migration requires query language changes."},
    "minio":         {"effort": "Low",    "risk": "Low",    "notes": "S3-compatible; swap endpoint URL and credentials only."},
    "application":   {"effort": "Medium", "risk": "Medium", "notes": "Container deployment strategy and CI/CD pipeline need updating."},
}

_PHASES: Dict[str, List[Dict[str, Any]]] = {
    "lift-and-shift": [
        {"phase": 1, "name": "Assessment & Planning", "weeks": 2,
         "tasks": ["Inventory all services and dependencies", "Map services to cloud equivalents", "Identify stateful services requiring data migration"]},
        {"phase": 2, "name": "Infrastructure Setup", "weeks": 2,
         "tasks": ["Provision VPC/networking on target provider", "Set up IAM roles and security groups", "Deploy container orchestration (ECS/AKS/GKE)"]},
        {"phase": 3, "name": "Containerise & Test", "weeks": 2,
         "tasks": ["Push Docker images to cloud registry", "Deploy stateless services first", "Run smoke tests and validate connectivity"]},
        {"phase": 4, "name": "Data Migration", "weeks": 2,
         "tasks": ["Set up managed database equivalents", "Run data migration with dual-write strategy", "Validate data consistency"]},
        {"phase": 5, "name": "Cutover", "weeks": 1,
         "tasks": ["DNS cutover with low TTL", "Monitor metrics and error rates", "Rollback plan on standby for 48h"]},
    ],
    "re-platform": [
        {"phase": 1, "name": "Assessment & Architecture Design", "weeks": 3,
         "tasks": ["Map all services to managed cloud equivalents", "Design target-state architecture", "Define data migration strategy"]},
        {"phase": 2, "name": "Foundation & Networking", "weeks": 2,
         "tasks": ["Provision cloud networking (VPC, subnets, NAT)", "Set up IAM, secrets management, logging baseline"]},
        {"phase": 3, "name": "Managed Services Provisioning", "weeks": 2,
         "tasks": ["Provision managed databases, caches, queues", "Configure backups and HA settings", "Run connection and latency tests"]},
        {"phase": 4, "name": "Application Layer Migration", "weeks": 3,
         "tasks": ["Update application config to point to managed services", "Deploy to managed container platform", "Integrate CI/CD pipeline"]},
        {"phase": 5, "name": "Data Migration & Validation", "weeks": 2,
         "tasks": ["Migrate data with zero-downtime strategy", "Validate integrity and run regression tests"]},
        {"phase": 6, "name": "Go-Live & Optimisation", "weeks": 1,
         "tasks": ["Cutover traffic", "Monitor and optimise costs", "Decommission old infrastructure"]},
    ],
    "re-architect": [
        {"phase": 1, "name": "Domain Analysis & Design", "weeks": 4,
         "tasks": ["Identify bounded contexts and domain boundaries", "Design microservice decomposition", "Define event-driven integration patterns"]},
        {"phase": 2, "name": "Platform Engineering", "weeks": 3,
         "tasks": ["Set up Kubernetes cluster with GitOps tooling", "Implement service mesh, observability, secrets management"]},
        {"phase": 3, "name": "Incremental Re-write", "weeks": 8,
         "tasks": ["Implement strangler-fig pattern for gradual migration", "Build and deploy new services alongside legacy", "Migrate traffic incrementally per domain"]},
        {"phase": 4, "name": "Data Decomposition", "weeks": 4,
         "tasks": ["Split monolithic database into per-service databases", "Implement event sourcing / CQRS where appropriate"]},
        {"phase": 5, "name": "Legacy Decommission", "weeks": 2,
         "tasks": ["Remove legacy components once traffic fully migrated", "Final cost and performance validation"]},
    ],
}


def assess_migration(inp: MigrationReadinessInput) -> MigrationReadinessResult:
    try:
        data = yaml.safe_load(inp.compose_yaml)
    except Exception as e:
        raise ValueError(f"Invalid YAML: {e}")

    services: Dict[str, Any] = data.get("services", {}) if isinstance(data, dict) else {}
    items: List[ServiceMigrationItem] = []

    for svc_name, svc_def in services.items():
        if not isinstance(svc_def, dict):
            continue
        image = svc_def.get("image", svc_name)
        svc_type = _detect_service_type(image)
        port_catalog = _PORTABILITY_CATALOG.get(svc_type, _PORTABILITY_CATALOG["application"])
        effort_info = _EFFORT_BY_TYPE.get(svc_type, _EFFORT_BY_TYPE["application"])
        items.append(ServiceMigrationItem(
            name=svc_name,
            service_type=svc_type,
            effort=effort_info["effort"],
            risk=effort_info["risk"],
            notes=effort_info["notes"],
            portability_score=port_catalog["score"],
        ))

    effort_counts: Dict[str, int] = {"Low": 0, "Medium": 0, "High": 0}
    for it in items:
        effort_counts[it.effort] = effort_counts.get(it.effort, 0) + 1

    # Readiness score: based on portability and effort distribution
    total = len(items)
    if total == 0:
        readiness_score = 100
    else:
        port_avg = sum(i.portability_score for i in items) / total
        effort_penalty = (effort_counts["High"] * 15 + effort_counts["Medium"] * 5) / max(total, 1)
        readiness_score = max(0, min(100, round((port_avg / 5) * 100 - effort_penalty)))

    if readiness_score >= 80:
        grade = "A"
    elif readiness_score >= 65:
        grade = "B"
    elif readiness_score >= 50:
        grade = "C"
    elif readiness_score >= 35:
        grade = "D"
    else:
        grade = "F"

    strategy = inp.strategy if inp.strategy in _PHASES else "re-platform"
    phases = _PHASES[strategy]
    estimated_weeks = sum(p["weeks"] for p in phases)

    # Adjust weeks for complexity
    high_effort = effort_counts.get("High", 0)
    estimated_weeks += high_effort * 2

    recommended = strategy
    if readiness_score < 40:
        recommended = "re-architect"
    elif readiness_score < 65:
        recommended = "re-platform"
    else:
        recommended = "lift-and-shift"

    return MigrationReadinessResult(
        readiness_score=readiness_score,
        grade=grade,
        total_services=total,
        services=items,
        effort_summary=effort_counts,
        recommended_strategy=recommended,
        phases=phases,
        estimated_weeks=estimated_weeks,
    )
