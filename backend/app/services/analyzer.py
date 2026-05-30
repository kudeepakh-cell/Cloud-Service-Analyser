import re
from typing import Any, Dict, List, Set, Tuple

from app.services.cloud_catalog import CLOUD_SERVICE_CATALOG, MISSING_SERVICES_CATALOG
from app.services.parser import parse_docker_compose
from app.models.schemas import (
    AnalysisResult,
    CloudServiceInfo,
    CostRange,
    CostSummary,
    DetectedService,
    MissingService,
    MissingServiceCloudOption,
)

# Environment variable names that indicate sensitive data
_SENSITIVE_PATTERNS = re.compile(
    r"(password|passwd|secret|api[_-]?key|token|credential|private[_-]?key|auth|access[_-]?key|cert)",
    re.IGNORECASE,
)

# Providers we report on
PROVIDERS = ["aws", "azure", "gcp", "digitalocean", "oracle", "ibm", "linode"]


def _normalise_image(image: str) -> str:
    """Strip tag and registry prefix to get a comparable image name."""
    image = image.lower().strip()
    image = image.split(":")[0]  # remove tag
    return image


def _extract_image_tag(image: str) -> str:
    """Return the tag portion of an image reference, defaulting to 'latest'."""
    image = image.strip()
    # Handle digest references (sha256:…)
    if "@" in image:
        return image.split("@", 1)[1]
    parts = image.split(":")
    if len(parts) >= 2:
        tag = parts[-1]
        # Ignore registry port numbers (e.g. localhost:5000/img)
        if "/" not in tag:
            return tag
    return "latest"


def _detect_service_type(image_name: str) -> str:
    """Return the catalog key that best matches the Docker image name."""
    normalised = _normalise_image(image_name)
    for service_key, info in CLOUD_SERVICE_CATALOG.items():
        if service_key == "application":
            continue
        keywords: List[str] = info.get("keywords", [])
        if any(kw in normalised for kw in keywords):
            return service_key
    return "application"


def _has_sensitive_env(service_def: Dict[str, Any]) -> bool:
    """Return True if the service definition contains suspicious env var names."""
    env = service_def.get("environment", {})
    env_list: List[str] = []
    if isinstance(env, dict):
        env_list = list(env.keys())
    elif isinstance(env, list):
        for item in env:
            if isinstance(item, str):
                env_list.append(item.split("=")[0])
    return any(_SENSITIVE_PATTERNS.search(name) for name in env_list)


def _extract_ports(service_def: Dict[str, Any]) -> List[str]:
    ports_raw = service_def.get("ports", [])
    result = []
    for p in ports_raw:
        result.append(str(p))
    return result


def _extract_resource_limits(service_def: Dict[str, Any]) -> Dict[str, str] | None:
    """Parse deploy.resources.limits for CPU and memory constraints."""
    try:
        limits = service_def.get("deploy", {}).get("resources", {}).get("limits", {})
        if not limits:
            return None
        result: Dict[str, str] = {}
        if "cpus" in limits:
            result["cpu"] = str(limits["cpus"])
        elif "cpu" in limits:
            result["cpu"] = str(limits["cpu"])
        if "memory" in limits:
            result["memory"] = str(limits["memory"])
        return result if result else None
    except Exception:
        return None


def _build_cloud_mappings(service_type: str) -> Dict[str, CloudServiceInfo]:
    catalog_entry = CLOUD_SERVICE_CATALOG.get(service_type, CLOUD_SERVICE_CATALOG["application"])
    mappings: Dict[str, CloudServiceInfo] = {}
    for provider in PROVIDERS:
        p = catalog_entry[provider]
        mappings[provider] = CloudServiceInfo(
            name=p["name"],
            service_type=p["service_type"],
            min_tier=p.get("min_tier", ""),
            monthly_cost=CostRange(**p["monthly_cost"]),
            features=p["features"],
        )
    return mappings


def _build_detected_service(
    docker_name: str, service_def: Dict[str, Any]
) -> DetectedService:
    image = service_def.get("image", docker_name)
    service_type = _detect_service_type(image)
    catalog_entry = CLOUD_SERVICE_CATALOG.get(service_type, CLOUD_SERVICE_CATALOG["application"])

    return DetectedService(
        docker_name=docker_name,
        docker_image=image,
        image_tag=_extract_image_tag(image),
        service_type=service_type,
        category=catalog_entry["category"],
        description=catalog_entry["description"],
        is_custom_app=(service_type == "application"),
        ports=_extract_ports(service_def),
        has_volumes=bool(service_def.get("volumes")),
        has_sensitive_env=_has_sensitive_env(service_def),
        resource_limits=_extract_resource_limits(service_def),
        cloud_mappings=_build_cloud_mappings(service_type),
    )


def _collect_missing_services(
    detected: List[DetectedService],
) -> List[MissingService]:
    service_types: Set[str] = {s.service_type for s in detected}
    has_load_balancer = bool(service_types & {"nginx", "traefik", "haproxy", "caddy"})
    has_monitoring = bool(service_types & {"prometheus", "grafana"})
    has_logging = bool(service_types & {"fluentd", "logstash", "loki", "fluent-bit"})
    has_tracing = bool(service_types & {"jaeger", "zipkin"})
    has_secrets_mgr = bool(service_types & {"vault"})
    has_stateful = bool(
        service_types & {"postgres", "mysql", "mongodb", "mssql", "cassandra", "influxdb", "minio"}
    )
    has_sensitive_envs = any(s.has_sensitive_env for s in detected)
    has_web = bool(service_types & {"nginx", "traefik", "haproxy"})
    custom_app_count = sum(1 for s in detected if s.is_custom_app)

    checks: List[Tuple[bool, str]] = [
        (not has_load_balancer and len(detected) > 1, "load_balancer"),
        (not has_monitoring, "monitoring"),
        (not has_logging, "logging"),
        (has_sensitive_envs and not has_secrets_mgr, "secrets_manager"),
        ("container_registry", "container_registry"),  # always recommended
        (has_stateful, "backup"),
        (has_web or custom_app_count > 0, "cdn"),
        (custom_app_count >= 2, "api_gateway"),
        (has_web or custom_app_count > 0, "waf"),
    ]

    missing: List[MissingService] = []
    seen: Set[str] = set()
    for condition, key in checks:
        if key in seen:
            continue
        # The third check uses a string as condition (always True trick)
        should_add = condition if isinstance(condition, bool) else True
        if should_add and key in MISSING_SERVICES_CATALOG:
            seen.add(key)
            entry = MISSING_SERVICES_CATALOG[key]
            cloud_options: Dict[str, MissingServiceCloudOption] = {}
            for provider in PROVIDERS:
                opt = entry["cloud_options"][provider]
                cloud_options[provider] = MissingServiceCloudOption(
                    name=opt["name"],
                    service_type=opt["service_type"],
                    monthly_cost=CostRange(**opt["monthly_cost"]),
                )
            missing.append(
                MissingService(
                    service_name=entry["service_name"],
                    category=entry["category"],
                    reason=entry["reason"],
                    priority=entry["priority"],
                    cloud_options=cloud_options,
                )
            )
    return missing


def _compute_cost_summary(
    detected: List[DetectedService], missing: List[MissingService]
) -> CostSummary:
    totals: Dict[str, Dict[str, float]] = {
        p: {"min": 0.0, "max": 0.0, "typical": 0.0} for p in PROVIDERS
    }

    for svc in detected:
        for provider, info in svc.cloud_mappings.items():
            totals[provider]["min"] += info.monthly_cost.min
            totals[provider]["max"] += info.monthly_cost.max
            totals[provider]["typical"] += info.monthly_cost.typical

    # Add missing/recommended service costs (critical + high priority)
    for m in missing:
        if m.priority in {"Critical", "High"}:
            for provider, opt in m.cloud_options.items():
                totals[provider]["min"] += opt.monthly_cost.min
                totals[provider]["max"] += opt.monthly_cost.max
                totals[provider]["typical"] += opt.monthly_cost.typical

    cheapest = min(PROVIDERS, key=lambda p: totals[p]["min"])
    return CostSummary(
        **{p: CostRange(**{k: round(v, 2) for k, v in totals[p].items()}) for p in PROVIDERS},
        cheapest_provider=cheapest,
    )


def _generate_recommendations(
    detected: List[DetectedService], missing: List[MissingService]
) -> List[str]:
    recs: List[str] = []
    service_types = {s.service_type for s in detected}

    if any(s.has_sensitive_env for s in detected):
        recs.append(
            "Sensitive credentials found in environment variables. Migrate these to a managed Secrets Manager before deploying to the cloud."
        )
    if any(s.is_custom_app for s in detected):
        recs.append(
            "Custom application images should be pushed to a private Container Registry with vulnerability scanning enabled."
        )
    if "kafka" in service_types and "zookeeper" not in service_types:
        recs.append(
            "Kafka detected without ZooKeeper—ensure you are using KRaft mode or that ZooKeeper is provided by a sidecar."
        )
    if "elasticsearch" in service_types:
        recs.append(
            "Elasticsearch requires significant memory (≥ 2 GB heap). Size your cloud instances accordingly and enable index lifecycle management."
        )
    stateful = service_types & {"postgres", "mysql", "mongodb", "mssql", "cassandra", "influxdb"}
    if stateful:
        recs.append(
            f"Stateful services detected ({', '.join(sorted(stateful))}). Enable automated snapshots/backups and test your restore procedures."
        )
    if len(detected) > 5:
        recs.append(
            "Large number of services detected. Consider grouping them into separate deployable units (e.g., data tier, app tier) for easier scaling and cost optimisation."
        )
    critical_missing = [m.service_name for m in missing if m.priority == "Critical"]
    if critical_missing:
        recs.append(
            f"Critical gaps identified: {', '.join(critical_missing)}. These must be addressed before a production deployment."
        )
    return recs


def analyze_docker_compose(content: str, filename: str) -> AnalysisResult:
    parsed = parse_docker_compose(content)
    services_raw: Dict[str, Any] = parsed["services"]

    detected: List[DetectedService] = [
        _build_detected_service(name, svc_def or {})
        for name, svc_def in services_raw.items()
    ]

    missing = _collect_missing_services(detected)
    cost_summary = _compute_cost_summary(detected, missing)
    recommendations = _generate_recommendations(detected, missing)

    return AnalysisResult(
        filename=filename,
        compose_version=parsed["version"],
        total_services=len(detected),
        detected_services=detected,
        missing_services=missing,
        cost_summary=cost_summary,
        general_recommendations=recommendations,
    )
