from __future__ import annotations
from typing import Dict, List
from app.models.schemas import DRPlannerInput, DRPlannerResult, DRStrategy, ChaosTest

_STRATEGIES: List[Dict] = [
    {
        "name": "Active-Active Multi-Region",
        "description": "Traffic is served from multiple regions simultaneously. Failover is instant.",
        "rto": 0, "rpo": 0, "cost_factor": 3.0, "complexity": "Very High",
    },
    {
        "name": "Warm Standby",
        "description": "A scaled-down copy of the production environment runs in the DR region, ready to scale up on failover.",
        "rto": 15, "rpo": 5, "cost_factor": 1.5, "complexity": "High",
    },
    {
        "name": "Pilot Light",
        "description": "Core data services are replicated continuously; application tier is provisioned only on failover.",
        "rto": 60, "rpo": 15, "cost_factor": 0.3, "complexity": "Medium",
    },
    {
        "name": "Backup & Restore",
        "description": "Data is backed up regularly to cloud storage. Recovery involves restoring from the latest backup.",
        "rto": 240, "rpo": 60, "cost_factor": 0.05, "complexity": "Low",
    },
]

_CHAOS_TESTS_BY_PROVIDER: Dict[str, List[Dict]] = {
    "aws": [
        {"name": "AZ Failure Simulation", "desc": "Terminate all instances in one AZ to test multi-AZ failover.",
         "tool": "AWS FIS", "cmd": "aws fis start-experiment --experiment-template-id <AZ_FAILURE_TEMPLATE>"},
        {"name": "RDS Failover Test", "desc": "Force a Multi-AZ RDS failover to test application reconnection logic.",
         "tool": "AWS CLI", "cmd": "aws rds reboot-db-instance --db-instance-identifier <DB_ID> --force-failover"},
        {"name": "ECS Task Kill", "desc": "Stop all ECS tasks in a service to test auto-recovery.",
         "tool": "AWS CLI", "cmd": "aws ecs update-service --cluster <CLUSTER> --service <SERVICE> --desired-count 0"},
        {"name": "Network Latency Injection", "desc": "Inject 500ms latency on EC2 instances to test timeout handling.",
         "tool": "AWS FIS", "cmd": "aws fis start-experiment --experiment-template-id <NETWORK_LATENCY_TEMPLATE>"},
    ],
    "azure": [
        {"name": "VM Group Shutdown", "desc": "Deallocate a VM scale set to test auto-recovery.",
         "tool": "Azure CLI", "cmd": "az vmss deallocate --resource-group <RG> --name <VMSS>"},
        {"name": "AKS Node Pool Drain", "desc": "Cordon and drain an AKS node pool to test pod rescheduling.",
         "tool": "kubectl", "cmd": "kubectl drain <NODE_NAME> --ignore-daemonsets --delete-emptydir-data"},
        {"name": "Cosmos DB Failover", "desc": "Trigger a manual Azure Cosmos DB failover to test application resilience.",
         "tool": "Azure CLI", "cmd": "az cosmosdb failover-priority-change --resource-group <RG> --name <COSMOS_ACCOUNT> --failover-policies <JSON>"},
    ],
    "gcp": [
        {"name": "GKE Node Pool Disruption", "desc": "Delete a GKE node pool to test pod rescheduling.",
         "tool": "gcloud", "cmd": "gcloud container node-pools delete <NODE_POOL> --cluster <CLUSTER> --zone <ZONE>"},
        {"name": "Cloud SQL Failover", "desc": "Trigger a Cloud SQL High Availability failover.",
         "tool": "gcloud", "cmd": "gcloud sql instances failover <INSTANCE_NAME>"},
    ],
    "generic": [
        {"name": "Container Kill Test", "desc": "Kill random containers to test restart policies.",
         "tool": "Chaos Monkey / Docker", "cmd": "docker stop $(docker ps -q | shuf -n1)"},
        {"name": "Network Partition", "desc": "Block traffic between services to test circuit breakers.",
         "tool": "Pumba", "cmd": "pumba netem --duration 30s delay --time 1000 re2:app.*"},
        {"name": "CPU Stress Test", "desc": "Spike CPU to 100% to test auto-scaling and alerting.",
         "tool": "stress-ng", "cmd": "kubectl run stress --image=polinux/stress -- stress --cpu 4 --timeout 60s"},
        {"name": "Disk Fill Test", "desc": "Fill disk to test application behaviour under low disk space.",
         "tool": "fallocate", "cmd": "fallocate -l 10G /tmp/disk_fill_test && sleep 30 && rm /tmp/disk_fill_test"},
    ],
}

_RUNBOOK_TEMPLATE = """\
# Disaster Recovery Runbook

## Prerequisites
- DR environment pre-provisioned and tested monthly
- Access to cloud provider console and CLI
- Secrets and credentials stored in secrets manager (not on local machines)
- Runbook reviewed and updated after each DR drill

---

## Detection & Declaration

1. **Monitor** alerts from observability stack (Grafana/CloudWatch/Datadog)
2. **Confirm** the incident is not a false positive (check 2+ monitoring signals)
3. **Declare DR event** — notify: on-call engineer → engineering lead → product manager
4. **Start incident channel** in Slack/Teams: `#incident-YYYY-MM-DD`

---

## Step 1 — Assess Impact (0-5 minutes)

- [ ] Identify affected regions and services
- [ ] Check status pages for provider outages: {provider_status_url}
- [ ] Review recent deployments (last 2 hours)
- [ ] Determine if this is a provider failure, application failure, or data corruption

---

## Step 2 — Activate DR (5-15 minutes)

### {strategy} Strategy

{strategy_steps}

---

## Step 3 — Validate Recovery

- [ ] Health checks passing on all services
- [ ] Error rate back to baseline (<0.1%)
- [ ] Response times within SLA
- [ ] Data integrity checks passed (run validation queries)
- [ ] Notify stakeholders that recovery is complete

---

## Step 4 — Post-Incident

1. **Keep DR environment running for 24h** before decommissioning
2. **Write post-mortem** within 48h: timeline, root cause, action items
3. **Update runbook** if any step was inaccurate
4. **Schedule DR drill** for next quarter

---

## Escalation

| Severity | Response Time | Escalation |
|---|---|---|
| P1 (total outage) | 15 min | CTO + on-call |
| P2 (partial degradation) | 30 min | Engineering lead |
| P3 (minor issue) | 2h | On-call engineer |

---

## Rollback

If the DR activation makes things worse:

```bash
# Restore DNS to original region
# Update load balancer health check thresholds
# Scale down DR environment
```
"""

_STRATEGY_STEPS = {
    "Active-Active Multi-Region": """\
- Traffic is already distributed — DR is automatic via health checks
- [ ] Verify load balancer is routing away from failed region
- [ ] Confirm DNS health checks are failing the affected region
- [ ] Scale up remaining regions if needed to handle full traffic""",
    "Warm Standby": """\
- [ ] Scale up standby environment to production capacity
  ```bash
  # AWS: scale ECS services / Auto Scaling Groups in DR region
  # Azure: scale VM scale sets in secondary region
  # GCP: scale GKE node pool in backup region
  ```
- [ ] Verify database replica is in sync (lag < 30 seconds)
- [ ] Update DNS to point to DR region (low TTL required)
- [ ] Monitor for 15 minutes before declaring stable""",
    "Pilot Light": """\
- [ ] Provision application tier in DR region (run IaC)
  ```bash
  terraform workspace select dr
  terraform apply -var="instance_count=<PROD_COUNT>"
  ```
- [ ] Promote read replica to primary in DR region
- [ ] Update application configuration to point to DR database
- [ ] Update DNS / load balancer to DR region
- [ ] Estimated time to recovery: 45-60 minutes""",
    "Backup & Restore": """\
- [ ] Identify latest clean backup (check backup log)
- [ ] Provision fresh infrastructure in target region
- [ ] Restore database from backup
  ```bash
  # AWS: aws rds restore-db-instance-from-db-snapshot
  # Azure: az sql db restore
  # GCP: gcloud sql instances restore-backup
  ```
- [ ] Update DNS to new environment
- [ ] Validate data consistency before opening to traffic
- [ ] Estimated time to recovery: 2-4 hours""",
}

_PROVIDER_STATUS_URLS = {
    "aws": "https://health.aws.amazon.com/health/status",
    "azure": "https://status.azure.com",
    "gcp": "https://status.cloud.google.com",
    "digitalocean": "https://status.digitalocean.com",
    "oracle": "https://ocistatus.oraclecloud.com",
    "ibm": "https://cloud.ibm.com/status",
    "linode": "https://status.linode.com",
}


def plan_dr(inp: DRPlannerInput) -> DRPlannerResult:
    # Estimate baseline production cost
    base_cost = len(inp.services) * 50.0  # rough per-service estimate

    # Build strategy options with costs
    all_strategies: List[DRStrategy] = []
    for s in _STRATEGIES:
        cost = round(base_cost * s["cost_factor"], 2)
        all_strategies.append(DRStrategy(
            name=s["name"],
            description=s["description"],
            rto_minutes=s["rto"],
            rpo_minutes=s["rpo"],
            monthly_cost_usd=cost,
            complexity=s["complexity"],
        ))

    # Find best strategy that meets RTO/RPO within budget
    recommended = None
    for strategy in all_strategies:
        if strategy.rto_minutes <= inp.rto_minutes and strategy.rpo_minutes <= inp.rpo_minutes:
            if strategy.monthly_cost_usd <= inp.monthly_budget_usd:
                recommended = strategy
                break

    # If none fit budget, pick the cheapest that meets RTO/RPO
    if recommended is None:
        candidates = [s for s in all_strategies if s.rto_minutes <= inp.rto_minutes and s.rpo_minutes <= inp.rpo_minutes]
        recommended = min(candidates, key=lambda s: s.monthly_cost_usd) if candidates else all_strategies[-1]

    # Chaos tests
    provider_tests = _CHAOS_TESTS_BY_PROVIDER.get(inp.provider, [])
    generic_tests = _CHAOS_TESTS_BY_PROVIDER["generic"]
    all_test_defs = (provider_tests + generic_tests)[:6]
    chaos_tests = [ChaosTest(name=t["name"], description=t["desc"], tool=t["tool"], command=t["cmd"]) for t in all_test_defs]

    # Build runbook
    strategy_steps = _STRATEGY_STEPS.get(recommended.name, "Follow provider documentation for failover procedures.")
    provider_url = _PROVIDER_STATUS_URLS.get(inp.provider, "https://status.example.com")
    runbook = _RUNBOOK_TEMPLATE.format(
        strategy=recommended.name,
        strategy_steps=strategy_steps,
        provider_status_url=provider_url,
    )

    return DRPlannerResult(
        recommended_strategy=recommended,
        all_strategies=all_strategies,
        runbook=runbook,
        chaos_tests=chaos_tests,
        estimated_monthly_cost_usd=recommended.monthly_cost_usd,
    )
