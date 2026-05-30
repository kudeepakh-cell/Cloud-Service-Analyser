from __future__ import annotations
import yaml
from typing import Any, Dict, List
from app.models.schemas import VulnScannerInput, VulnScannerResult, Vulnerability

# Static knowledge base of known vulnerable image tags.
# Format: image_base -> { tag_pattern (str) -> [CVE entries] }
# tag_pattern is a prefix/exact match against the image tag.
_KNOWN_VULNS: Dict[str, List[Dict[str, Any]]] = {
    "postgres": [
        {"tag_prefix": "9",  "cve": "CVE-2021-3393",  "cvss": 5.4, "severity": "medium",
         "desc": "Information leakage in PostgreSQL 9.x — partial index expressions expose restricted data.",
         "fixed_in": "12.6", "fix": "Upgrade to postgres:15 or later."},
        {"tag_prefix": "10", "cve": "CVE-2021-32027", "cvss": 8.8, "severity": "high",
         "desc": "Buffer overflow vulnerability in PostgreSQL 10.x row processing.",
         "fixed_in": "13.3", "fix": "Upgrade to postgres:15 or later."},
        {"tag_prefix": "11", "cve": "CVE-2022-1552",  "cvss": 8.8, "severity": "high",
         "desc": "Autovacuum, REINDEX and others execute arbitrary SQL in PostgreSQL 11.x.",
         "fixed_in": "14.3", "fix": "Upgrade to postgres:15 or later."},
        {"tag_prefix": "latest", "cve": "CVE-2024-UNPINNED", "cvss": 3.0, "severity": "low",
         "desc": "Using ':latest' tag — version is uncontrolled and may pull a vulnerable image silently.",
         "fixed_in": None, "fix": "Pin to a specific version tag, e.g. postgres:15.6-alpine."},
    ],
    "redis": [
        {"tag_prefix": "5",  "cve": "CVE-2021-32761", "cvss": 6.5, "severity": "medium",
         "desc": "Heap overflow in Redis 5.x via crafted XAUTOCLAIM command.",
         "fixed_in": "6.2.5", "fix": "Upgrade to redis:7 or later."},
        {"tag_prefix": "6.0", "cve": "CVE-2022-24736", "cvss": 7.5, "severity": "high",
         "desc": "Lua script denial of service in Redis 6.0.x.",
         "fixed_in": "6.2.7", "fix": "Upgrade to redis:7 or later."},
        {"tag_prefix": "latest", "cve": "CVE-2024-UNPINNED", "cvss": 3.0, "severity": "low",
         "desc": "Unpinned ':latest' Redis image — updates may silently introduce breaking or vulnerable versions.",
         "fixed_in": None, "fix": "Pin to redis:7.2-alpine."},
    ],
    "nginx": [
        {"tag_prefix": "1.16", "cve": "CVE-2021-23017", "cvss": 7.7, "severity": "high",
         "desc": "Off-by-one heap write in nginx 1.16 DNS resolver.",
         "fixed_in": "1.21.0", "fix": "Upgrade to nginx:1.25-alpine."},
        {"tag_prefix": "1.17", "cve": "CVE-2021-23017", "cvss": 7.7, "severity": "high",
         "desc": "Off-by-one heap write in nginx 1.17 DNS resolver.",
         "fixed_in": "1.21.0", "fix": "Upgrade to nginx:1.25-alpine."},
        {"tag_prefix": "latest", "cve": "CVE-2024-UNPINNED", "cvss": 3.0, "severity": "low",
         "desc": "Unpinned ':latest' nginx tag.",
         "fixed_in": None, "fix": "Pin to nginx:1.25-alpine."},
    ],
    "mongo": [
        {"tag_prefix": "3",  "cve": "CVE-2021-20327", "cvss": 6.5, "severity": "medium",
         "desc": "Incorrect authorization in MongoDB 3.x LDAP authentication.",
         "fixed_in": "4.4.4", "fix": "Upgrade to mongo:7 or later."},
        {"tag_prefix": "4.0", "cve": "CVE-2022-24283", "cvss": 7.5, "severity": "high",
         "desc": "Improper access control in MongoDB 4.0.x.",
         "fixed_in": "5.0.6", "fix": "Upgrade to mongo:7 or later."},
    ],
    "mysql": [
        {"tag_prefix": "5.6", "cve": "CVE-2021-2166", "cvss": 6.5, "severity": "medium",
         "desc": "Server DML vulnerability in MySQL 5.6 allowing privilege escalation.",
         "fixed_in": "8.0.25", "fix": "Upgrade to mysql:8.0 or later."},
        {"tag_prefix": "5.7", "cve": "CVE-2022-21589", "cvss": 4.9, "severity": "medium",
         "desc": "Server Security: Privileges vulnerability in MySQL 5.7.",
         "fixed_in": "8.0.31", "fix": "Upgrade to mysql:8.3."},
    ],
    "node": [
        {"tag_prefix": "14", "cve": "CVE-2023-30585", "cvss": 7.5, "severity": "high",
         "desc": "Private key extraction vulnerability in Node.js 14.x.",
         "fixed_in": "18.0.0", "fix": "Upgrade to node:20-alpine."},
        {"tag_prefix": "16", "cve": "CVE-2023-32004", "cvss": 8.8, "severity": "high",
         "desc": "Permissions bypass in Node.js 16.x experimental permissions model.",
         "fixed_in": "20.0.0", "fix": "Upgrade to node:20-alpine."},
    ],
    "python": [
        {"tag_prefix": "3.6", "cve": "CVE-2021-3177", "cvss": 9.8, "severity": "critical",
         "desc": "Buffer overflow in Python 3.6 ctypes PyCArg_repr — remote code execution risk.",
         "fixed_in": "3.9.2", "fix": "Upgrade to python:3.12-slim."},
        {"tag_prefix": "3.7", "cve": "CVE-2021-3177", "cvss": 9.8, "severity": "critical",
         "desc": "Buffer overflow in Python 3.7 ctypes.",
         "fixed_in": "3.9.2", "fix": "Upgrade to python:3.12-slim."},
    ],
    "elasticsearch": [
        {"tag_prefix": "6",  "cve": "CVE-2021-22137", "cvss": 5.3, "severity": "medium",
         "desc": "Information disclosure in Elasticsearch 6.x via _doc request.",
         "fixed_in": "7.13.1", "fix": "Upgrade to elasticsearch:8."},
        {"tag_prefix": "7.0", "cve": "CVE-2022-23715", "cvss": 7.5, "severity": "high",
         "desc": "Improper authentication bypass in Elasticsearch 7.0.x.",
         "fixed_in": "7.17.8", "fix": "Upgrade to elasticsearch:8."},
    ],
    "rabbitmq": [
        {"tag_prefix": "3.7", "cve": "CVE-2021-32718", "cvss": 6.1, "severity": "medium",
         "desc": "XSS vulnerability in RabbitMQ 3.7 management UI.",
         "fixed_in": "3.8.18", "fix": "Upgrade to rabbitmq:3.13-management-alpine."},
    ],
    "traefik": [
        {"tag_prefix": "1",  "cve": "CVE-2022-23638", "cvss": 7.5, "severity": "high",
         "desc": "Misrouting vulnerability in Traefik v1 affecting multi-tenant setups.",
         "fixed_in": "2.6.1", "fix": "Upgrade to traefik:v3."},
    ],
}


def _normalise_image(image: str) -> tuple[str, str]:
    """Return (base_name, tag) from a full image reference."""
    image = image.strip().lower()
    if "@" in image:
        base, _ = image.split("@", 1)
        return base.rsplit("/", 1)[-1], "digest"
    if ":" in image:
        base, tag = image.rsplit(":", 1)
        return base.rsplit("/", 1)[-1], tag
    return image.rsplit("/", 1)[-1], "latest"


def scan_vulnerabilities(inp: VulnScannerInput) -> VulnScannerResult:
    try:
        data = yaml.safe_load(inp.compose_yaml)
    except Exception as e:
        raise ValueError(f"Invalid YAML: {e}")

    services: Dict[str, Any] = data.get("services", {}) if isinstance(data, dict) else {}
    vulns: List[Vulnerability] = []

    for svc_name, svc_def in services.items():
        if not isinstance(svc_def, dict):
            continue
        image = svc_def.get("image", "")
        if not image:
            continue
        base_name, tag = _normalise_image(image)

        # Check against known vulnerable versions
        for known_base, entries in _KNOWN_VULNS.items():
            if known_base not in base_name:
                continue
            for entry in entries:
                prefix = entry["tag_prefix"]
                if tag == "latest" and prefix == "latest":
                    match = True
                elif tag.startswith(prefix):
                    match = True
                else:
                    match = False
                if match:
                    vulns.append(Vulnerability(
                        cve_id=entry["cve"],
                        service=svc_name,
                        image=image,
                        severity=entry["severity"],
                        cvss_score=entry["cvss"],
                        description=entry["desc"],
                        fixed_in=entry.get("fixed_in"),
                        remediation=entry["fix"],
                    ))
                    break  # one finding per service/base

        # General: unpinned latest
        if tag == "latest" and base_name not in _KNOWN_VULNS:
            vulns.append(Vulnerability(
                cve_id="UNPIN-001",
                service=svc_name,
                image=image,
                severity="low",
                cvss_score=2.0,
                description="Using ':latest' tag — image version is uncontrolled.",
                fixed_in=None,
                remediation=f"Pin to a specific version tag for '{base_name}'.",
            ))

    # Risk score
    weights = {"critical": 30, "high": 20, "medium": 10, "low": 3}
    deduction = sum(weights.get(v.severity, 0) for v in vulns)
    risk_score = max(0, 100 - deduction)

    summary = {s: sum(1 for v in vulns if v.severity == s) for s in ("critical", "high", "medium", "low")}

    # Recommendations
    recs: List[str] = []
    if summary.get("critical", 0) > 0:
        recs.append("CRITICAL: Address all critical CVEs immediately before deploying to production.")
    if summary.get("high", 0) > 0:
        recs.append("Pin all image tags to specific version digests to prevent silent upgrades.")
    if len(services) > 0:
        recs.append("Integrate a container image scanner (Trivy, Snyk, Grype) into your CI pipeline.")
    recs.append("Subscribe to security advisories for all base images you use.")
    if not vulns:
        recs.append("No known vulnerabilities detected. Continue to monitor as new CVEs are published.")

    return VulnScannerResult(
        total_services=len(services),
        vulnerabilities=sorted(vulns, key=lambda v: v.cvss_score, reverse=True),
        risk_score=risk_score,
        summary=summary,
        recommendations=recs,
    )
