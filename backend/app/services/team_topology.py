from __future__ import annotations
from typing import Dict, List
from app.models.schemas import TeamTopologyInput, TeamTopologyResult, TeamOwnership

# Domain classification by service name keywords
_DOMAIN_MAP: Dict[str, Dict] = {
    "auth":     {"domain": "Identity & Access", "type": "platform",           "clarity": "High"},
    "user":     {"domain": "Identity & Access", "type": "stream-aligned",     "clarity": "High"},
    "account":  {"domain": "Identity & Access", "type": "stream-aligned",     "clarity": "High"},
    "payment":  {"domain": "Payments",          "type": "complicated-subsystem", "clarity": "High"},
    "billing":  {"domain": "Payments",          "type": "complicated-subsystem", "clarity": "High"},
    "order":    {"domain": "Commerce",          "type": "stream-aligned",     "clarity": "High"},
    "product":  {"domain": "Catalogue",         "type": "stream-aligned",     "clarity": "High"},
    "catalog":  {"domain": "Catalogue",         "type": "stream-aligned",     "clarity": "High"},
    "inventory":{"domain": "Catalogue",         "type": "stream-aligned",     "clarity": "High"},
    "search":   {"domain": "Discovery",         "type": "complicated-subsystem", "clarity": "Medium"},
    "recommend":{"domain": "Discovery",         "type": "complicated-subsystem", "clarity": "Medium"},
    "notif":    {"domain": "Notifications",     "type": "enabling",           "clarity": "High"},
    "email":    {"domain": "Notifications",     "type": "enabling",           "clarity": "High"},
    "sms":      {"domain": "Notifications",     "type": "enabling",           "clarity": "High"},
    "db":       {"domain": "Data Platform",     "type": "platform",           "clarity": "Medium"},
    "postgres": {"domain": "Data Platform",     "type": "platform",           "clarity": "High"},
    "mysql":    {"domain": "Data Platform",     "type": "platform",           "clarity": "High"},
    "mongo":    {"domain": "Data Platform",     "type": "platform",           "clarity": "High"},
    "redis":    {"domain": "Data Platform",     "type": "platform",           "clarity": "High"},
    "kafka":    {"domain": "Event Streaming",   "type": "platform",           "clarity": "High"},
    "rabbit":   {"domain": "Event Streaming",   "type": "platform",           "clarity": "High"},
    "queue":    {"domain": "Event Streaming",   "type": "platform",           "clarity": "High"},
    "nginx":    {"domain": "Infrastructure",    "type": "platform",           "clarity": "High"},
    "traefik":  {"domain": "Infrastructure",    "type": "platform",           "clarity": "High"},
    "grafana":  {"domain": "Observability",     "type": "enabling",           "clarity": "High"},
    "prometh":  {"domain": "Observability",     "type": "enabling",           "clarity": "High"},
    "elastic":  {"domain": "Observability",     "type": "enabling",           "clarity": "Medium"},
    "vault":    {"domain": "Security Platform", "type": "platform",           "clarity": "High"},
    "keycloak": {"domain": "Security Platform", "type": "platform",           "clarity": "High"},
    "api":      {"domain": "API Gateway",       "type": "platform",           "clarity": "Medium"},
    "gateway":  {"domain": "API Gateway",       "type": "platform",           "clarity": "High"},
    "report":   {"domain": "Analytics",         "type": "stream-aligned",     "clarity": "Medium"},
    "analytic": {"domain": "Analytics",         "type": "complicated-subsystem", "clarity": "Medium"},
    "ml":       {"domain": "ML Platform",       "type": "complicated-subsystem", "clarity": "Medium"},
    "model":    {"domain": "ML Platform",       "type": "complicated-subsystem", "clarity": "Medium"},
    "cdn":      {"domain": "Infrastructure",    "type": "platform",           "clarity": "High"},
    "worker":   {"domain": "Background Jobs",   "type": "stream-aligned",     "clarity": "Medium"},
    "job":      {"domain": "Background Jobs",   "type": "stream-aligned",     "clarity": "Medium"},
    "scheduler":{"domain": "Background Jobs",   "type": "enabling",           "clarity": "High"},
    "storage":  {"domain": "Data Platform",     "type": "platform",           "clarity": "High"},
    "minio":    {"domain": "Data Platform",     "type": "platform",           "clarity": "High"},
    "frontend": {"domain": "Web Experience",    "type": "stream-aligned",     "clarity": "High"},
    "web":      {"domain": "Web Experience",    "type": "stream-aligned",     "clarity": "High"},
    "app":      {"domain": "Core Application",  "type": "stream-aligned",     "clarity": "Medium"},
    "backend":  {"domain": "Core Application",  "type": "stream-aligned",     "clarity": "Medium"},
}

_TYPE_DESCRIPTIONS = {
    "stream-aligned":        "Stream-aligned team: owns an end-to-end business capability and deploys independently.",
    "platform":              "Platform team: provides internal shared services/tools to reduce cognitive load for other teams.",
    "enabling":              "Enabling team: helps other teams adopt new technologies or practices (temporary, advisory role).",
    "complicated-subsystem": "Complicated-subsystem team: owns a domain requiring deep specialist knowledge (e.g. ML, payments).",
}


def _classify_service(name: str) -> Dict:
    name_lower = name.lower()
    for keyword, info in _DOMAIN_MAP.items():
        if keyword in name_lower:
            return info
    return {"domain": "Uncategorised", "type": "stream-aligned", "clarity": "Low"}


def _assign_team(domain: str, team_names: List[str], team_index: Dict[str, str]) -> str:
    if domain in team_index:
        return team_index[domain]
    if team_names:
        # Round-robin assign from provided team names
        idx = len(team_index) % len(team_names)
        team = team_names[idx]
        team_index[domain] = team
        return team
    # Auto-generate team name from domain
    team_name = f"Team {domain.split()[0]}"
    team_index[domain] = team_name
    return team_name


def map_topology(inp: TeamTopologyInput) -> TeamTopologyResult:
    team_index: Dict[str, str] = {}
    ownership_map: List[TeamOwnership] = []

    for svc in inp.services:
        info = _classify_service(svc)
        team = _assign_team(info["domain"], inp.team_names, team_index)
        ownership_map.append(TeamOwnership(
            service=svc,
            domain=info["domain"],
            team_type=info["type"],
            suggested_team=team,
            ownership_clarity=info["clarity"],
        ))

    unowned = [o.service for o in ownership_map if o.ownership_clarity == "Low"]

    # Group by domain for RACI
    domain_services: Dict[str, List[str]] = {}
    for o in ownership_map:
        domain_services.setdefault(o.domain, []).append(o.service)

    # RACI table
    raci_lines = [
        "# Responsibility Matrix (RACI)",
        "",
        "| Service | Domain | Owning Team | Type | R | A | C | I |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for o in ownership_map:
        raci_lines.append(
            f"| {o.service} | {o.domain} | {o.suggested_team} | {o.team_type} | ✅ | ✅ | — | — |"
        )
    raci_lines += [
        "",
        "**R** = Responsible  **A** = Accountable  **C** = Consulted  **I** = Informed",
    ]

    # CODEOWNERS
    codeowners_lines = ["# CODEOWNERS — generated by Cloud Service Analyser", ""]
    for o in ownership_map:
        safe_team = o.suggested_team.lower().replace(" ", "-")
        codeowners_lines.append(f"# {o.service} ({o.domain})")
        codeowners_lines.append(f"services/{o.service}/ @org/{safe_team}")
        codeowners_lines.append("")

    # Topology recommendations
    recs: List[str] = []
    type_counts: Dict[str, int] = {}
    for o in ownership_map:
        type_counts[o.team_type] = type_counts.get(o.team_type, 0) + 1

    platform_count = type_counts.get("platform", 0)
    stream_count = type_counts.get("stream-aligned", 0)
    if platform_count > stream_count:
        recs.append("You have more platform services than stream-aligned — ensure platform teams don't become bottlenecks.")
    if inp.org_type == "startup" and platform_count > 3:
        recs.append("For a startup, consider consolidating platform services into a single 'DevOps/Platform' team to reduce overhead.")
    if unowned:
        recs.append(f"Services with unclear ownership ({', '.join(unowned)}) — assign explicit owners to prevent operational gaps.")
    if type_counts.get("complicated-subsystem", 0) > 0:
        recs.append("Complicated-subsystem teams (ML, payments) should have dedicated ownership — avoid sharing across feature teams.")
    recs.append("Document team APIs (internal docs, ADRs) so teams can operate independently without tight coupling.")
    if stream_count > 0 and inp.team_size // max(stream_count, 1) < 3:
        recs.append("Team size may be too small per stream — target 3-9 members per stream-aligned team (Spotify/Amazon model).")

    return TeamTopologyResult(
        ownership_map=ownership_map,
        raci_markdown="\n".join(raci_lines),
        codeowners_content="\n".join(codeowners_lines),
        topology_recommendations=recs,
        unowned_services=unowned,
    )
