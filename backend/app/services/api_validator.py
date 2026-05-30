from __future__ import annotations
import re
import yaml
from typing import Any, Dict, List, Optional
from app.models.schemas import APIValidatorInput, APIValidatorResult, APIViolation

_PATH_REGEX = re.compile(r"^/[a-z0-9_\-/{}]*$")
_VERSION_REGEX = re.compile(r"/v\d+")
_CAMEL_REGEX = re.compile(r"[A-Z]")

_HTTP_SUCCESS_CODES = {"200", "201", "202", "204", "206"}
_HTTP_ERROR_CODES = {"400", "401", "403", "404", "422", "429", "500", "503"}
_REQUIRED_ERROR_FIELDS = {"message", "error", "detail", "code"}


def _check_openapi(spec: Dict[str, Any], violations: List[APIViolation]) -> Dict[str, Any]:
    stats: Dict[str, Any] = {
        "paths": 0, "operations": 0, "schemas": 0,
        "versioned_paths": 0, "documented_operations": 0,
    }

    # Spec version present
    version = spec.get("openapi") or spec.get("swagger")
    if not version:
        violations.append(APIViolation(
            severity="critical", rule="SPEC-001",
            location="root", detail="Missing 'openapi' or 'swagger' version field.",
            suggestion="Add 'openapi: \"3.1.0\"' at the root of your spec.",
        ))

    # Info section
    info = spec.get("info", {})
    if not info:
        violations.append(APIViolation(
            severity="high", rule="INFO-001",
            location="info", detail="Missing 'info' section.",
            suggestion="Add an 'info' object with 'title', 'version', and 'description'.",
        ))
    else:
        for field in ("title", "version", "description"):
            if not info.get(field):
                violations.append(APIViolation(
                    severity="medium", rule=f"INFO-00{['title','version','description'].index(field)+2}",
                    location=f"info.{field}", detail=f"'info.{field}' is missing or empty.",
                    suggestion=f"Provide a meaningful 'info.{field}'.",
                ))

    # Paths
    paths = spec.get("paths", {})
    stats["paths"] = len(paths)

    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue

        # Path naming: lowercase, kebab-case
        clean_path = re.sub(r"\{[^}]+\}", "{param}", path)
        if not _PATH_REGEX.match(clean_path):
            violations.append(APIViolation(
                severity="low", rule="PATH-001",
                location=f"paths.{path}",
                detail=f"Path '{path}' does not follow lowercase kebab-case convention.",
                suggestion="Use lowercase letters, hyphens, and forward slashes only.",
            ))

        # API versioning in path
        if _VERSION_REGEX.search(path):
            stats["versioned_paths"] += 1

        for method, operation in path_item.items():
            if method not in ("get", "post", "put", "patch", "delete", "options", "head"):
                continue
            if not isinstance(operation, dict):
                continue
            stats["operations"] += 1
            op_loc = f"paths.{path}.{method}"

            # operationId
            if not operation.get("operationId"):
                violations.append(APIViolation(
                    severity="medium", rule="OP-001",
                    location=op_loc, detail="Missing 'operationId'.",
                    suggestion="Add a unique, descriptive operationId (e.g. 'getUserById').",
                ))

            # Summary/description
            if not operation.get("summary") and not operation.get("description"):
                violations.append(APIViolation(
                    severity="low", rule="OP-002",
                    location=op_loc, detail="No 'summary' or 'description' for this operation.",
                    suggestion="Add a short 'summary' to improve discoverability.",
                ))
            else:
                stats["documented_operations"] += 1

            # Tags
            if not operation.get("tags"):
                violations.append(APIViolation(
                    severity="low", rule="OP-003",
                    location=op_loc, detail="Missing 'tags' for grouping.",
                    suggestion="Add at least one tag to group related operations.",
                ))

            # Responses
            responses = operation.get("responses", {})
            if not responses:
                violations.append(APIViolation(
                    severity="high", rule="RESP-001",
                    location=op_loc, detail="No responses defined.",
                    suggestion="Define at least one success response (2xx) and one error response (4xx/5xx).",
                ))
            else:
                codes = set(str(k) for k in responses.keys())
                has_success = bool(codes & _HTTP_SUCCESS_CODES)
                has_error = bool(codes & _HTTP_ERROR_CODES)
                if not has_success:
                    violations.append(APIViolation(
                        severity="high", rule="RESP-002",
                        location=f"{op_loc}.responses",
                        detail="No success (2xx) response defined.",
                        suggestion="Add a 200, 201, or 204 response.",
                    ))
                if not has_error:
                    violations.append(APIViolation(
                        severity="medium", rule="RESP-003",
                        location=f"{op_loc}.responses",
                        detail="No error (4xx/5xx) response defined.",
                        suggestion="Add at least a 400 and 500 response with error schema.",
                    ))
                # Check error response schemas
                for code, resp_def in responses.items():
                    if str(code).startswith(("4", "5")) and isinstance(resp_def, dict):
                        content = resp_def.get("content", {})
                        if content:
                            for media_type, media_def in content.items():
                                schema = media_def.get("schema", {}) if isinstance(media_def, dict) else {}
                                props = schema.get("properties", {}) if isinstance(schema, dict) else {}
                                if props and not any(f in props for f in _REQUIRED_ERROR_FIELDS):
                                    violations.append(APIViolation(
                                        severity="low", rule="RESP-004",
                                        location=f"{op_loc}.responses.{code}",
                                        detail="Error response schema missing standard fields (message/error/code/detail).",
                                        suggestion="Add a 'message' and 'code' field to your error schema.",
                                    ))

            # Request body for mutating methods
            if method in ("post", "put", "patch"):
                if not operation.get("requestBody"):
                    violations.append(APIViolation(
                        severity="medium", rule="BODY-001",
                        location=op_loc, detail=f"No 'requestBody' defined for {method.upper()} operation.",
                        suggestion="Add a requestBody with schema definition.",
                    ))

            # Security
            if method in ("post", "put", "patch", "delete"):
                has_security = bool(operation.get("security") or spec.get("security"))
                if not has_security:
                    violations.append(APIViolation(
                        severity="medium", rule="SEC-001",
                        location=op_loc, detail="No security scheme applied to mutating operation.",
                        suggestion="Apply a security requirement (e.g. BearerAuth) or define global security.",
                    ))

    # Components / schemas
    components = spec.get("components", {})
    schemas = components.get("schemas", {})
    stats["schemas"] = len(schemas)

    # Check for versioning consistency
    if stats["paths"] > 0 and stats["versioned_paths"] == 0:
        violations.append(APIViolation(
            severity="medium", rule="VER-001",
            location="paths",
            detail="No API version prefix found in any path (e.g. /v1/).",
            suggestion="Prefix all paths with a version segment: /v1/users, /v1/orders.",
        ))

    return stats


def _check_breaking_changes(old_spec: Dict, new_spec: Dict, violations: List[APIViolation]) -> None:
    old_paths = old_spec.get("paths", {})
    new_paths = new_spec.get("paths", {})

    # Removed paths
    for path in old_paths:
        if path not in new_paths:
            violations.append(APIViolation(
                severity="critical", rule="BC-001",
                location=f"paths.{path}",
                detail=f"Path '{path}' was removed — breaking change for existing consumers.",
                suggestion="Use API versioning (v2) to add a new version rather than removing paths.",
            ))
        else:
            old_ops = {m for m in old_paths[path] if m in ("get","post","put","patch","delete")}
            new_ops = {m for m in new_paths.get(path, {}) if m in ("get","post","put","patch","delete")}
            for method in old_ops - new_ops:
                violations.append(APIViolation(
                    severity="critical", rule="BC-002",
                    location=f"paths.{path}.{method}",
                    detail=f"HTTP method {method.upper()} was removed from '{path}'.",
                    suggestion="Deprecate first; only remove after consumer migration.",
                ))


def validate_api(inp: APIValidatorInput) -> APIValidatorResult:
    try:
        spec = yaml.safe_load(inp.spec_text)
    except Exception:
        try:
            import json
            spec = json.loads(inp.spec_text)
        except Exception as e:
            raise ValueError(f"Spec is not valid YAML or JSON: {e}")

    if not isinstance(spec, dict):
        raise ValueError("Spec must be a YAML/JSON object.")

    violations: List[APIViolation] = []
    stats = _check_openapi(spec, violations)

    if inp.check_breaking_changes and inp.previous_spec_text:
        try:
            old_spec = yaml.safe_load(inp.previous_spec_text) or {}
        except Exception:
            old_spec = {}
        _check_breaking_changes(old_spec, spec, violations)

    sev_counts = {s: sum(1 for v in violations if v.severity == s) for s in ("critical", "high", "medium", "low")}
    deduction = sev_counts["critical"] * 30 + sev_counts["high"] * 15 + sev_counts["medium"] * 7 + sev_counts["low"] * 3
    score = max(0, 100 - deduction)
    is_valid = sev_counts["critical"] == 0 and sev_counts["high"] == 0

    if score >= 85:
        summary = "Excellent — this API spec follows best practices."
    elif score >= 65:
        summary = "Good — a few improvements will make this spec production-ready."
    elif score >= 40:
        summary = "Needs work — address the high and critical issues before publishing."
    else:
        summary = "Poor — significant spec quality issues detected. Review all violations."

    return APIValidatorResult(
        is_valid=is_valid,
        score=score,
        violations=violations,
        stats={**stats, **sev_counts},
        summary=summary,
    )
