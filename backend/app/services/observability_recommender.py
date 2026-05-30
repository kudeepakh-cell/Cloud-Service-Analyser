from __future__ import annotations
from typing import Dict, List
from app.models.schemas import ObservabilityInput, ObservabilityResult, ObsStack, ObsTool

# Catalog of observability tool options
_TOOLS: Dict[str, ObsTool] = {
    # ── Self-hosted ──
    "prometheus": ObsTool(
        name="Prometheus", category="metrics", type="self-hosted", monthly_cost_usd=0.0,
        pros=["Industry standard", "Rich query language (PromQL)", "Huge ecosystem"],
        cons=["Storage is ephemeral by default", "Requires separate long-term storage for scale"],
    ),
    "grafana": ObsTool(
        name="Grafana", category="dashboards", type="self-hosted", monthly_cost_usd=0.0,
        pros=["Best-in-class dashboards", "Multi-datasource support", "Alerting built-in"],
        cons=["Alert management can be complex", "Storage and scaling needed for large teams"],
    ),
    "loki": ObsTool(
        name="Grafana Loki", category="logs", type="self-hosted", monthly_cost_usd=0.0,
        pros=["Label-based indexing — low storage cost", "Native Grafana integration"],
        cons=["Full-text search less powerful than Elasticsearch", "Requires object storage for scale"],
    ),
    "tempo": ObsTool(
        name="Grafana Tempo", category="traces", type="self-hosted", monthly_cost_usd=0.0,
        pros=["Native Grafana integration", "Supports OTLP, Jaeger, Zipkin"],
        cons=["Requires object storage (S3/GCS) for production use"],
    ),
    "alertmanager": ObsTool(
        name="Alertmanager", category="alerting", type="self-hosted", monthly_cost_usd=0.0,
        pros=["Tight Prometheus integration", "Silencing and inhibition rules"],
        cons=["Config can be verbose", "No built-in on-call scheduling"],
    ),
    "otel_collector": ObsTool(
        name="OpenTelemetry Collector", category="traces", type="self-hosted", monthly_cost_usd=0.0,
        pros=["Vendor-neutral — works with any backend", "Single pipeline for metrics/logs/traces"],
        cons=["Config complexity", "Requires deployment and maintenance"],
    ),
    # ── Managed ──
    "datadog": ObsTool(
        name="Datadog", category="full-stack", type="managed", monthly_cost_usd=45.0,
        pros=["All-in-one: metrics, logs, traces, RUM, synthetics", "Excellent APM and dashboards"],
        cons=["Expensive at scale ($15-$45/host/month+)", "Data egress costs add up"],
    ),
    "newrelic": ObsTool(
        name="New Relic", category="full-stack", type="managed", monthly_cost_usd=35.0,
        pros=["100 GB/month free tier", "Good APM and error tracking"],
        cons=["Pricing per data ingest can be unpredictable", "Less flexible query language than Datadog"],
    ),
    "grafana_cloud": ObsTool(
        name="Grafana Cloud", category="full-stack", type="managed", monthly_cost_usd=0.0,
        pros=["50 GB logs + 10k metrics free", "Hosted Prometheus, Loki, Tempo, Grafana"],
        cons=["Costs scale with usage above free tier", "Some advanced features gated to Pro"],
    ),
    "cloudwatch": ObsTool(
        name="AWS CloudWatch", category="full-stack", type="managed", monthly_cost_usd=20.0,
        pros=["Native AWS integration — zero setup for EC2/Lambda", "Tight IAM integration"],
        cons=["AWS-only", "Dashboard UX inferior to Grafana", "Log querying expensive at scale"],
    ),
    "azure_monitor": ObsTool(
        name="Azure Monitor + App Insights", category="full-stack", type="managed", monthly_cost_usd=20.0,
        pros=["Deep Azure integration", "Application Insights is excellent for .NET/Node apps"],
        cons=["Azure-only", "Complex pricing model"],
    ),
    "gcp_ops": ObsTool(
        name="GCP Cloud Operations (Stackdriver)", category="full-stack", type="managed", monthly_cost_usd=15.0,
        pros=["Native GCP integration", "Good log analysis with BigQuery"],
        cons=["GCP-only", "Trace and profiler UX is limited"],
    ),
    "sentry": ObsTool(
        name="Sentry", category="errors", type="managed", monthly_cost_usd=26.0,
        pros=["Best-in-class error tracking and session replay", "Developer-friendly UX"],
        cons=["Focused on errors only — not a full observability platform"],
    ),
    "pagerduty": ObsTool(
        name="PagerDuty", category="alerting", type="managed", monthly_cost_usd=21.0,
        pros=["On-call scheduling, escalation policies", "Integrates with all major monitoring tools"],
        cons=["Expensive per user", "Overkill for small teams"],
    ),
    "opsgenie": ObsTool(
        name="Opsgenie", category="alerting", type="managed", monthly_cost_usd=9.0,
        pros=["Affordable on-call management", "Good Jira and Atlassian integration"],
        cons=["Less powerful incident workflows than PagerDuty"],
    ),
}

_STACK_DEFINITIONS = {
    "self-hosted-prom": {
        "name": "Self-Hosted: Prometheus + Loki + Tempo + Grafana",
        "tool_ids": ["prometheus", "loki", "tempo", "grafana", "alertmanager", "otel_collector"],
        "overhead": "Medium",
        "pros": ["Zero tool licensing cost", "Full control and data sovereignty", "No data egress fees"],
        "cons": ["Requires ops expertise to maintain", "HA setup adds complexity"],
    },
    "grafana-cloud": {
        "name": "Managed: Grafana Cloud (Free Tier → Pay-as-you-go)",
        "tool_ids": ["grafana_cloud", "sentry"],
        "overhead": "Low",
        "pros": ["Free up to 50 GB logs + 10k metrics", "Hosted Prometheus, Loki, Tempo", "Same UI as self-hosted Grafana"],
        "cons": ["Cost grows with data volume", "Some features require Pro plan"],
    },
    "datadog": {
        "name": "Managed: Datadog (All-in-one)",
        "tool_ids": ["datadog"],
        "overhead": "Low",
        "pros": ["Single platform for everything", "Excellent APM and correlation", "Easy onboarding"],
        "cons": ["Most expensive option at scale", "Vendor lock-in"],
    },
    "newrelic": {
        "name": "Managed: New Relic (100 GB/month free)",
        "tool_ids": ["newrelic", "pagerduty"],
        "overhead": "Low",
        "pros": ["Generous free tier", "Full-stack visibility", "Good error tracking"],
        "cons": ["Data ingest pricing can be unpredictable above free tier"],
    },
    "cloud-native-aws": {
        "name": "Cloud-Native: AWS CloudWatch + X-Ray + Sentry",
        "tool_ids": ["cloudwatch", "sentry"],
        "overhead": "Low",
        "pros": ["Zero setup for AWS services", "Tight IAM and service integration"],
        "cons": ["AWS-only — hard to migrate", "Limited dashboarding vs Grafana"],
    },
}

_COMPOSE_SNIPPET = """\
# Observability stack: Prometheus + Grafana + Loki + Tempo
# Add this to your docker-compose.yml

  prometheus:
    image: prom/prometheus:v2.52.0
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"
    restart: unless-stopped

  grafana:
    image: grafana/grafana:11.0.0
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD:-changeme}
    volumes:
      - grafana_data:/var/lib/grafana
    ports:
      - "3000:3000"
    depends_on:
      - prometheus
    restart: unless-stopped

  loki:
    image: grafana/loki:3.0.0
    ports:
      - "3100:3100"
    restart: unless-stopped

  tempo:
    image: grafana/tempo:2.5.0
    ports:
      - "3200:3200"
      - "4317:4317"   # OTLP gRPC
    restart: unless-stopped

  otel-collector:
    image: otel/opentelemetry-collector-contrib:0.101.0
    volumes:
      - ./monitoring/otel-collector.yml:/etc/otelcol-contrib/config.yaml
    ports:
      - "4318:4318"   # OTLP HTTP
    restart: unless-stopped

volumes:
  grafana_data:
"""


def recommend_observability(inp: ObservabilityInput) -> ObservabilityResult:
    budget = inp.monthly_budget_usd
    team = inp.team_size
    expertise = inp.team_expertise

    # Build scored stacks
    all_stacks: List[ObsStack] = []
    for stack_id, stack_def in _STACK_DEFINITIONS.items():
        tool_list = [_TOOLS[t] for t in stack_def["tool_ids"] if t in _TOOLS]
        total_cost = sum(t.monthly_cost_usd for t in tool_list)
        # Add per-host cost for managed tools
        if stack_id == "datadog":
            total_cost = 45.0 * max(1, team // 2)
        elif stack_id in ("newrelic",):
            total_cost = max(0.0, (total_cost - 0) * 1)  # 100 GB free

        all_stacks.append(ObsStack(
            name=stack_def["name"],
            tools=tool_list,
            total_monthly_cost=round(total_cost, 2),
            operational_overhead=stack_def["overhead"],
            pros=stack_def["pros"],
            cons=stack_def["cons"],
        ))

    # Recommendation logic
    if budget == 0 or expertise == "startup":
        recommended = next(s for s in all_stacks if "Self-Hosted" in s.name)
    elif budget < 100:
        recommended = next(s for s in all_stacks if "Grafana Cloud" in s.name)
    elif budget < 300:
        if inp.provider == "aws":
            recommended = next((s for s in all_stacks if "CloudWatch" in s.name), all_stacks[0])
        else:
            recommended = next(s for s in all_stacks if "New Relic" in s.name)
    else:
        if expertise == "enterprise":
            recommended = next(s for s in all_stacks if "Datadog" in s.name)
        else:
            recommended = next(s for s in all_stacks if "Grafana Cloud" in s.name)

    # Adjust compose snippet if cloud-native chosen
    snippet = _COMPOSE_SNIPPET

    return ObservabilityResult(
        recommended_stack=recommended,
        all_stacks=all_stacks,
        compose_snippet=snippet,
    )
