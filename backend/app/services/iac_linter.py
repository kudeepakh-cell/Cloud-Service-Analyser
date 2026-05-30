from __future__ import annotations
import re
from typing import List, Optional
from app.models.schemas import IaCLinterInput, IaCLinterResult, IaCIssue

_SECRET_PATTERNS = re.compile(
    r'(?:password|passwd|secret|api[_\-]?key|access[_\-]?key|private[_\-]?key|token|credential)\s*=\s*"[^$\{][^"]{4,}"',
    re.IGNORECASE,
)
_WILDCARD_IAM = re.compile(r'"?\*"?\s*(?:#.*)?$', re.MULTILINE)
_WILDCARD_ACTION = re.compile(r'actions\s*=\s*\[?"?\*"?\]?', re.IGNORECASE)
_WILDCARD_RESOURCE = re.compile(r'resources\s*=\s*\[?"?\*"?\]?', re.IGNORECASE)
_HTTP_RULE = re.compile(r'protocol\s*=\s*"http"', re.IGNORECASE)
_MISSING_TAGS = re.compile(r'resource\s+"[^"]+"\s+"[^"]+"\s*\{(?![^}]*tags)', re.DOTALL)
_DEPRECATED_RESOURCES: dict = {
    "aws_s3_bucket_acl":               "Use aws_s3_bucket_ownership_controls and aws_s3_bucket_public_access_block instead.",
    "aws_iam_policy_attachment":       "Prefer aws_iam_role_policy_attachment to avoid conflicts.",
    "azurerm_app_service":             "Replaced by azurerm_linux_web_app / azurerm_windows_web_app.",
    "google_container_cluster":        "Use private_cluster_config for production clusters.",
    "aws_db_instance":                 "Ensure deletion_protection = true for production databases.",
    "azurerm_sql_server":              "Prefer azurerm_mssql_server (newer API).",
    "aws_elasticache_cluster":         "Use aws_elasticache_replication_group for HA.",
}
_PUBLIC_IP = re.compile(r'associate_public_ip_address\s*=\s*true', re.IGNORECASE)
_NO_MFA_DELETE = re.compile(r'mfa_delete\s*=\s*"Disabled"', re.IGNORECASE)
_OPEN_INGRESS = re.compile(r'cidr_blocks\s*=\s*\["0\.0\.0\.0/0"\]', re.IGNORECASE)


def _scan_line(line: str, lineno: int, resource: str, issues: List[IaCIssue]) -> None:
    if _SECRET_PATTERNS.search(line):
        issues.append(IaCIssue(
            severity="critical", rule_id="SEC-001", resource=resource, line=lineno,
            issue="Hardcoded secret/credential value detected.",
            fix="Use a variable or reference a secrets manager: var.db_password or data.aws_secretsmanager_secret_version.x.secret_string",
        ))

    if _WILDCARD_ACTION.search(line):
        issues.append(IaCIssue(
            severity="high", rule_id="IAM-001", resource=resource, line=lineno,
            issue="Wildcard '*' in IAM actions — overly permissive policy.",
            fix="List only the specific actions required (principle of least privilege).",
        ))

    if _WILDCARD_RESOURCE.search(line) and "actions" not in line.lower():
        issues.append(IaCIssue(
            severity="high", rule_id="IAM-002", resource=resource, line=lineno,
            issue="Wildcard '*' in IAM resources — grants access to all resources.",
            fix="Restrict to specific ARNs or resource patterns.",
        ))

    if _HTTP_RULE.search(line):
        issues.append(IaCIssue(
            severity="medium", rule_id="NET-001", resource=resource, line=lineno,
            issue="Unencrypted HTTP protocol in use.",
            fix="Use HTTPS/TLS. Set protocol = \"HTTPS\" and configure SSL certificates.",
        ))

    if _PUBLIC_IP.search(line):
        issues.append(IaCIssue(
            severity="medium", rule_id="NET-002", resource=resource, line=lineno,
            issue="Instance assigned a public IP address.",
            fix="Use a private subnet with a NAT gateway for outbound access instead.",
        ))

    if _OPEN_INGRESS.search(line):
        issues.append(IaCIssue(
            severity="high", rule_id="NET-003", resource=resource, line=lineno,
            issue="Security group ingress open to 0.0.0.0/0.",
            fix="Restrict ingress to known CIDR ranges or security group references.",
        ))

    if _NO_MFA_DELETE.search(line):
        issues.append(IaCIssue(
            severity="medium", rule_id="S3-001", resource=resource, line=lineno,
            issue="MFA delete disabled on S3 bucket versioning.",
            fix="Set mfa_delete = \"Enabled\" for sensitive S3 buckets.",
        ))


def lint_iac(inp: IaCLinterInput) -> IaCLinterResult:
    text = inp.iac_text
    lines = text.splitlines()
    issues: List[IaCIssue] = []

    # Resource context tracking (Terraform HCL style)
    current_resource = "unknown"
    resource_re = re.compile(r'resource\s+"([^"]+)"\s+"([^"]+)"')
    data_re = re.compile(r'data\s+"([^"]+)"\s+"([^"]+)"')

    for lineno, line in enumerate(lines, start=1):
        # Track current resource block
        m = resource_re.match(line.strip())
        if m:
            resource_type = m.group(1)
            resource_name = m.group(2)
            current_resource = f"{resource_type}.{resource_name}"
            # Check deprecated resources
            if resource_type in _DEPRECATED_RESOURCES:
                issues.append(IaCIssue(
                    severity="medium", rule_id="DEP-001",
                    resource=current_resource, line=lineno,
                    issue=f"Deprecated resource type '{resource_type}'.",
                    fix=_DEPRECATED_RESOURCES[resource_type],
                ))
        else:
            _scan_line(line, lineno, current_resource, issues)

    # File-level checks
    # Missing tags: look for resource blocks without tags
    resource_blocks = re.findall(r'resource\s+"([^"]+)"\s+"([^"]+)"\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}', text, re.DOTALL)
    for rtype, rname, rbody in resource_blocks:
        # Skip data-only or non-taggable resource types
        if any(skip in rtype for skip in ("null_resource", "random_", "template_", "local_")):
            continue
        if "tags" not in rbody and "labels" not in rbody:
            issues.append(IaCIssue(
                severity="low", rule_id="TAG-001",
                resource=f"{rtype}.{rname}", line=None,
                issue="No 'tags' or 'labels' block defined on this resource.",
                fix="Add a 'tags' block with at minimum: Environment, Project, ManagedBy = 'terraform'.",
            ))

    # Backend state check
    if "backend" not in text:
        issues.append(IaCIssue(
            severity="medium", rule_id="STATE-001",
            resource="terraform block", line=None,
            issue="No remote backend configured — state is stored locally.",
            fix="Configure a remote backend (S3+DynamoDB, Azure Blob, GCS) for team use and state locking.",
        ))

    # Variable validation
    if re.search(r'variable\s+"[^"]+"\s*\{', text) and "validation" not in text:
        issues.append(IaCIssue(
            severity="low", rule_id="VAR-001",
            resource="variables", line=None,
            issue="Variables defined without validation blocks.",
            fix="Add validation blocks to variables to catch misconfiguration early.",
        ))

    # Score
    sev_counts = {s: sum(1 for i in issues if i.severity == s) for s in ("critical", "high", "medium", "low")}
    deduction = sev_counts["critical"] * 30 + sev_counts["high"] * 20 + sev_counts["medium"] * 8 + sev_counts["low"] * 3
    score = max(0, 100 - deduction)

    recs: List[str] = []
    if sev_counts.get("critical", 0) > 0:
        recs.append("Remove all hardcoded secrets immediately — rotate any that may have been committed to version control.")
    if sev_counts.get("high", 0) > 0:
        recs.append("Resolve IAM wildcard permissions and open security groups before deploying.")
    recs.append("Run 'terraform fmt' and 'terraform validate' as a pre-commit hook.")
    recs.append("Integrate tfsec or Checkov into your CI pipeline for automated scanning.")
    if "provider" not in text:
        recs.append("Ensure a provider block with version constraints is defined.")

    return IaCLinterResult(
        score=score,
        issues=issues,
        summary=sev_counts,
        recommendations=recs,
    )
