from __future__ import annotations
import re
import yaml
from typing import Any, Dict, List
from app.models.schemas import (
    SecurityCheckerInput, SecurityCheckerResult,
    SecurityFinding, ComplianceGap,
)

_SENSITIVE_PATTERNS = re.compile(
    r"(password|passwd|secret|api[_\-]?key|token|credential|private[_\-]?key|"
    r"auth|access[_\-]?key|cert|database[_\-]?url|db[_\-]?pass|aws_secret|private_key)",
    re.IGNORECASE,
)

_DANGEROUS_PORTS: Dict[str, str] = {
    "22":    "SSH — do not expose to 0.0.0.0; use a bastion or VPN",
    "23":    "Telnet — insecure plaintext protocol",
    "3389":  "RDP — restrict to VPN/private network",
    "3306":  "MySQL — database port should not be publicly reachable",
    "5432":  "PostgreSQL — database port should not be publicly reachable",
    "6379":  "Redis — cache port should not be publicly reachable",
    "27017": "MongoDB — database port should not be publicly reachable",
    "9200":  "Elasticsearch — should not be publicly reachable",
    "9300":  "Elasticsearch cluster — should not be publicly reachable",
    "2375":  "Docker daemon — CRITICAL: exposes full Docker API unauthenticated",
    "2376":  "Docker daemon TLS — restrict strictly to trusted hosts",
}

_COMPLIANCE_CONTROLS: Dict[str, List[tuple]] = {
    "SOC2":    [
        ("CC6.1",  "Logical access controls",     "no_plain_secrets"),
        ("CC6.7",  "Data in transit encrypted",    "tls_env"),
        ("CC7.1",  "Vulnerability management",     "no_latest_tags"),
        ("CC8.1",  "Change management",            "healthcheck"),
    ],
    "GDPR":    [
        ("Art.25", "Data protection by design",    "no_plain_secrets"),
        ("Art.32", "Security of processing",       "no_privileged"),
        ("Art.5",  "Data minimisation",            "no_exposed_db"),
    ],
    "HIPAA":   [
        ("164.312(a)", "Access control",           "no_plain_secrets"),
        ("164.312(e)", "Transmission security",    "tls_env"),
        ("164.312(b)", "Audit controls",           "healthcheck"),
        ("164.312(c)", "Integrity",                "no_privileged"),
    ],
    "PCI-DSS": [
        ("Req.2",  "No vendor defaults",           "no_plain_secrets"),
        ("Req.6",  "Maintain secure systems",      "no_latest_tags"),
        ("Req.7",  "Restrict access to data",      "no_privileged"),
        ("Req.1",  "Network access controls",      "no_exposed_db"),
    ],
    "ISO27001": [
        ("A.9.4",  "System access control",        "no_plain_secrets"),
        ("A.10.1", "Cryptographic controls",       "tls_env"),
        ("A.12.6", "Vulnerability management",     "no_latest_tags"),
        ("A.9.2",  "Least privilege",              "no_privileged"),
    ],
}

_DB_PORTS = {"3306", "5432", "6379", "27017", "9200", "9300", "1521", "5984", "7474"}


def _parse_env(service_def: Dict[str, Any]) -> Dict[str, str]:
    env = service_def.get("environment", {})
    if isinstance(env, list):
        result: Dict[str, str] = {}
        for item in env:
            if "=" in str(item):
                k, v = str(item).split("=", 1)
                result[k.strip()] = v.strip()
            else:
                result[str(item).strip()] = ""
        return result
    return {k: str(v) for k, v in (env or {}).items()}


def check_security(inp: SecurityCheckerInput) -> SecurityCheckerResult:
    try:
        data = yaml.safe_load(inp.compose_yaml)
    except Exception as e:
        raise ValueError(f"Invalid YAML: {e}")

    services: Dict[str, Any] = data.get("services", {}) if isinstance(data, dict) else {}
    findings: List[SecurityFinding] = []
    violations: set = set()
    hardened: Dict[str, Any] = {}

    for svc_name, svc_def in services.items():
        if not isinstance(svc_def, dict):
            continue
        h = dict(svc_def)
        env_dict = _parse_env(svc_def)

        # 1. Plain-text secrets in environment
        for key, val in env_dict.items():
            if _SENSITIVE_PATTERNS.search(key) and val and not str(val).startswith("${"):
                findings.append(SecurityFinding(
                    severity="critical",
                    category="Secrets Management",
                    service=svc_name,
                    finding=f"Plain-text secret in environment variable '{key}'",
                    remediation=f"Replace with a reference: {key}=${{{key.upper()}}} and source from a .env file or secrets manager.",
                    cwe="CWE-256",
                ))
                violations.add("no_plain_secrets")
                if isinstance(h.get("environment"), dict):
                    h["environment"][key] = f"${{{key.upper()}}}"

        # 2. Privileged mode
        if svc_def.get("privileged", False):
            findings.append(SecurityFinding(
                severity="critical",
                category="Container Security",
                service=svc_name,
                finding="Container runs in privileged mode — grants full host kernel access",
                remediation="Remove 'privileged: true'. Grant only specific capabilities with cap_add if needed.",
                cwe="CWE-250",
            ))
            violations.add("no_privileged")
            h.pop("privileged", None)

        # 3. Running as root
        user = str(svc_def.get("user", ""))
        if user in ("root", "0", "0:0"):
            findings.append(SecurityFinding(
                severity="high",
                category="Least Privilege",
                service=svc_name,
                finding="Container explicitly runs as root user",
                remediation="Set 'user: 1000:1000' or define a non-root USER in your Dockerfile.",
                cwe="CWE-250",
            ))
            violations.add("no_privileged")
            h["user"] = "1000:1000"

        # 4. Dangerous ports exposed
        for port in svc_def.get("ports", []):
            parts = str(port).split(":")
            container_port = parts[-1].split("/")[0]
            host_binding = parts[0] if len(parts) > 1 else "0.0.0.0"
            if container_port in _DANGEROUS_PORTS:
                sev = "critical" if container_port == "2375" else "high"
                findings.append(SecurityFinding(
                    severity=sev,
                    category="Network Exposure",
                    service=svc_name,
                    finding=f"Port {container_port} ({_DANGEROUS_PORTS[container_port]}) exposed to host '{host_binding}'",
                    remediation=f"Remove port mapping or restrict to localhost: '127.0.0.1:{container_port}:{container_port}'.",
                    cwe="CWE-284",
                ))
            if container_port in _DB_PORTS:
                violations.add("no_exposed_db")

        # 5. Unpinned / latest image tag
        image = svc_def.get("image", "")
        if image and (":" not in image or image.endswith(":latest")):
            findings.append(SecurityFinding(
                severity="medium",
                category="Image Security",
                service=svc_name,
                finding=f"Unpinned or ':latest' image tag: '{image or 'none — uses build'}'",
                remediation="Pin to a specific version digest or tag, e.g. postgres:15.6-alpine.",
                cwe="CWE-1104",
            ))
            violations.add("no_latest_tags")

        # 6. Missing health check
        if "healthcheck" not in svc_def:
            findings.append(SecurityFinding(
                severity="low",
                category="Reliability",
                service=svc_name,
                finding="No healthcheck defined — orchestrators cannot detect unhealthy containers",
                remediation="Add a healthcheck block with a test, interval, timeout, and retries.",
                cwe=None,
            ))
            violations.add("healthcheck")
            h["healthcheck"] = {
                "test": ["CMD-SHELL", "wget -qO- http://localhost/ || exit 1"],
                "interval": "30s",
                "timeout": "10s",
                "retries": 3,
                "start_period": "10s",
            }

        # 7. TLS environment check
        has_tls = any(k in ("TLS_CERT", "SSL_CERT", "HTTPS_CERT", "TLS_ENABLED", "SSL_ENABLED") for k in env_dict)
        if not has_tls:
            violations.add("tls_env")

        hardened[svc_name] = h

    # Compliance gaps
    frameworks = inp.compliance_frameworks or list(_COMPLIANCE_CONTROLS.keys())
    compliance_gaps: List[ComplianceGap] = []
    for fw in frameworks:
        for ctrl_id, ctrl_name, check_key in _COMPLIANCE_CONTROLS.get(fw, []):
            if check_key in violations:
                compliance_gaps.append(ComplianceGap(
                    framework=fw,
                    control=f"{ctrl_id}: {ctrl_name}",
                    status="Fail",
                    detail=f"Control violated — see findings for details on '{check_key.replace('_', ' ')}'.",
                ))
            else:
                compliance_gaps.append(ComplianceGap(
                    framework=fw,
                    control=f"{ctrl_id}: {ctrl_name}",
                    status="Pass",
                    detail="No violations detected for this control.",
                ))

    # Score
    weights = {"critical": 25, "high": 15, "medium": 8, "low": 3}
    deduction = sum(weights.get(f.severity, 0) for f in findings)
    score = max(0, 100 - deduction)
    if score >= 80:
        risk = "Low"
    elif score >= 60:
        risk = "Medium"
    elif score >= 40:
        risk = "High"
    else:
        risk = "Critical"

    # Hardened compose output
    hardened_data = {**data, "services": hardened}
    try:
        hardened_compose = yaml.dump(hardened_data, default_flow_style=False, sort_keys=False)
    except Exception:
        hardened_compose = inp.compose_yaml

    summary = {s: sum(1 for f in findings if f.severity == s) for s in ("critical", "high", "medium", "low", "info")}

    return SecurityCheckerResult(
        overall_score=score,
        risk_level=risk,
        findings=findings,
        compliance_gaps=compliance_gaps,
        hardened_compose=hardened_compose,
        summary=summary,
    )
