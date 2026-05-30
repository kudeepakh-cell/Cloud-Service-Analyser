from __future__ import annotations
import re
import yaml
from typing import Dict, List
from app.models.schemas import RunbookInput, RunbookResult

_CI_STEPS: Dict[str, List[str]] = {
    "github-actions": [
        "1. Push changes to a feature branch.",
        "2. Create a Pull Request — CI pipeline runs automatically.",
        "3. GitHub Actions runs: lint → unit tests → build Docker images → scan with Trivy.",
        "4. Merge to `main` triggers: build → push images to registry → deploy to staging.",
        "5. Manual approval gate before deploying to production.",
        "6. Monitor deployment: watch health checks and rollout status.",
        "7. Create a GitHub Release tag for the version.",
    ],
    "gitlab-ci": [
        "1. Push to a feature branch — GitLab CI pipeline starts.",
        "2. Pipeline stages: lint → test → build → package → staging deploy.",
        "3. Use GitLab Environments for staging and production gates.",
        "4. Merge to `main` after pipeline passes and review approved.",
        "5. Production deploy is triggered manually via GitLab Environments UI.",
        "6. Tag the release: `git tag v1.x.x && git push --tags`.",
    ],
    "jenkins": [
        "1. Push to a branch — Jenkins webhook triggers the pipeline.",
        "2. Jenkinsfile stages: checkout → build → test → docker build → push.",
        "3. Deploy to staging via `docker stack deploy` or `kubectl apply`.",
        "4. Manual approval stage gates production deployment.",
        "5. Use Jenkins Blue Ocean for pipeline visibility.",
        "6. Archive artifacts and publish test reports.",
    ],
    "circleci": [
        "1. Push to a branch — CircleCI orbs trigger the workflow.",
        "2. Workflow: test → build → docker push → deploy.",
        "3. Use CircleCI environments and approvals for production gate.",
        "4. Cache dependencies with `restore_cache` / `save_cache` steps for speed.",
    ],
    "azure-devops": [
        "1. Push to branch — Azure Pipeline triggers automatically.",
        "2. Pipeline tasks: restore → build → test → publish artifacts → deploy.",
        "3. Azure Release Pipelines handle staging and production gates.",
        "4. Use pre-deployment approvals in Azure Environments.",
        "5. Tag the release in Azure DevOps or Git after production deploy.",
    ],
    "generic": [
        "1. Push code to version control.",
        "2. Run CI pipeline: build → test → package.",
        "3. Deploy to staging and run smoke tests.",
        "4. Obtain approval and deploy to production.",
        "5. Monitor and tag the release.",
    ],
}

_GIT_ROLLBACK: Dict[str, List[str]] = {
    "git-flow": [
        "1. Identify the last stable release tag: `git tag -l --sort=-v:refname | head -5`.",
        "2. Create a hotfix branch from the stable tag: `git checkout -b hotfix/rollback <STABLE_TAG>`.",
        "3. Deploy from the hotfix branch using your CI/CD pipeline.",
        "4. Once stable, merge hotfix back to `develop` and `main`.",
    ],
    "trunk-based": [
        "1. Identify the last known-good commit: `git log --oneline --graph -10`.",
        "2. Revert the bad merge commit: `git revert <BAD_COMMIT_SHA> --no-edit`.",
        "3. Push the revert commit — CI will rebuild and deploy automatically.",
        "4. For Docker: pull and re-deploy the previous image tag from your registry.",
        "   ```bash",
        "   docker pull registry.example.com/app:v1.2.2   # previous version",
        "   docker service update --image registry.example.com/app:v1.2.2 app_service",
        "   ```",
    ],
    "generic": [
        "1. Identify the previous good release tag or commit SHA.",
        "2. Roll back Docker services to the previous image tag.",
        "3. If database migrations were applied, run the down migration.",
        "4. Update load balancer to point to the rolled-back service.",
        "5. Verify health checks pass after rollback.",
    ],
}


def _detect_services(compose_text: str) -> List[str]:
    try:
        data = yaml.safe_load(compose_text)
        services = data.get("services", {})
        return list(services.keys())
    except Exception:
        return []


def _detect_env_vars(compose_text: str) -> List[str]:
    """Extract environment variable names from compose YAML."""
    env_vars: List[str] = []
    try:
        data = yaml.safe_load(compose_text)
        for svc_name, svc_def in (data.get("services", {}) or {}).items():
            if not isinstance(svc_def, dict):
                continue
            env = svc_def.get("environment", {})
            if isinstance(env, dict):
                env_vars.extend(env.keys())
            elif isinstance(env, list):
                for item in env:
                    if isinstance(item, str) and "=" in item:
                        env_vars.append(item.split("=")[0])
                    elif isinstance(item, str):
                        env_vars.append(item)
    except Exception:
        pass
    # Also scan for ${VAR_NAME} patterns
    env_vars += re.findall(r'\$\{([^}:]+)(?::-[^}]*)?\}', compose_text)
    return list(dict.fromkeys(env_vars))  # deduplicate, preserve order


def _detect_ports(compose_text: str) -> Dict[str, List[str]]:
    ports: Dict[str, List[str]] = {}
    try:
        data = yaml.safe_load(compose_text)
        for svc_name, svc_def in (data.get("services", {}) or {}).items():
            if isinstance(svc_def, dict) and svc_def.get("ports"):
                ports[svc_name] = [str(p) for p in svc_def["ports"]]
    except Exception:
        pass
    return ports


def generate_runbook(inp: RunbookInput) -> RunbookResult:
    services = _detect_services(inp.compose_text) if inp.compose_text else inp.service_names
    env_vars = _detect_env_vars(inp.compose_text) if inp.compose_text else []
    ports = _detect_ports(inp.compose_text) if inp.compose_text else {}

    ci_steps = _CI_STEPS.get(inp.ci_cd_tool, _CI_STEPS["generic"])
    rollback_steps = _GIT_ROLLBACK.get(inp.git_workflow, _GIT_ROLLBACK["generic"])

    # ── Onboarding Guide ──────────────────────────────────────────────
    env_var_block = "\n".join(f"{v}=<CHANGE_ME>" for v in env_vars) if env_vars else "# No variables detected"
    port_lines = "\n".join(
        f"  - {svc}: {', '.join(ps)}" for svc, ps in ports.items()
    ) or "  (none exposed)"

    onboarding = f"""\
# Onboarding Guide — {inp.project_name}

## Prerequisites

- Docker Desktop (or Docker Engine + Docker Compose v2) installed
- Git client
- Access to the company secrets manager (ask team lead)

## Clone the Repository

```bash
git clone <REPO_URL>
cd <REPO_FOLDER>
```

## Configure Environment Variables

Copy and fill in the `.env` file:

```bash
cp .env.example .env
```

Required variables:

```env
{env_var_block}
```

## Start Services Locally

```bash
docker compose up -d
```

Services and their exposed ports:

{port_lines}

## Verify Everything is Running

```bash
docker compose ps
docker compose logs --tail=50
```

## Run Tests

```bash
docker compose exec <service> pytest          # Python / replace with your test command
docker compose exec <service> npm test        # Node.js
```

## Useful Commands

```bash
docker compose down          # Stop all services
docker compose down -v       # Stop and remove volumes (CAUTION: deletes data)
docker compose build         # Rebuild images after code changes
docker compose logs -f <svc> # Stream logs for a specific service
```
"""

    # ── Deploy Runbook ────────────────────────────────────────────────
    deploy = f"""\
# Deployment Runbook — {inp.project_name}

## CI/CD: {inp.ci_cd_tool}

### Pre-deployment Checklist

- [ ] All tests passing on the target branch
- [ ] Docker images built and scanned (no critical CVEs)
- [ ] Database migration scripts reviewed and tested on staging
- [ ] Rollback plan confirmed (see Rollback Runbook)
- [ ] Stakeholders notified (if production deployment)

### Deployment Steps

{chr(10).join(ci_steps)}

### Post-deployment Validation

```bash
# Check health endpoints
curl -f https://{inp.project_name.lower().replace(' ', '-')}.example.com/health

# Check service status
docker compose ps   # or: kubectl get pods -n production

# Tail logs for 2 minutes after deployment
docker compose logs -f --tail=100
```
"""

    # ── Rollback Runbook ──────────────────────────────────────────────
    rollback = f"""\
# Rollback Runbook — {inp.project_name}

## When to Rollback

- Error rate spikes above 5% post-deployment
- Health checks failing after 3 retries
- P1/P2 customer-impacting issues introduced by the release

## Git Workflow: {inp.git_workflow}

### Rollback Steps

{chr(10).join(rollback_steps)}

## Database Rollback

If database migrations were applied:

```bash
# Run down migration (ensure your migration tool supports this)
# Flyway:  flyway undo
# Liquibase: liquibase rollbackCount 1
# Alembic:   alembic downgrade -1
# Django:    python manage.py migrate <app> <prev_migration>
```

**WARNING**: Data-destructive migrations (column drops, table drops) cannot be automatically reversed.
Always take a snapshot before running such migrations in production.
"""

    # ── Scaling Runbook ───────────────────────────────────────────────
    scaling = f"""\
# Scaling Runbook — {inp.project_name}

## Horizontal Scaling (Docker Compose)

```bash
# Scale a service to N replicas (requires Swarm mode or --scale flag)
docker compose up -d --scale <service>=3

# Docker Swarm
docker service scale {inp.project_name.lower().replace(' ', '_')}_<service>=5
```

## Horizontal Scaling (Kubernetes)

```bash
kubectl scale deployment/<service> --replicas=5 -n production
kubectl autoscale deployment/<service> --min=2 --max=10 --cpu-percent=70
```

## Vertical Scaling

Update the `deploy.resources` in `docker-compose.yml`:

```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 2G
    reservations:
      cpus: '0.5'
      memory: 512M
```

## Scaling Signals — When to Scale

| Metric | Threshold | Action |
|---|---|---|
| CPU utilisation | >70% sustained | Add replicas |
| Memory usage | >80% | Add replicas or increase memory limit |
| Request latency p99 | >500ms | Add replicas + investigate slow queries |
| Error rate | >1% | Investigate before scaling |
| Queue depth | >1000 | Scale workers |
"""

    # ── Incident Runbook ──────────────────────────────────────────────
    services_list = "\n".join(f"- `{s}`" for s in services) if services else "- (no services detected)"
    incident = f"""\
# Incident Response Runbook — {inp.project_name}

## First Response (0-5 minutes)

1. **Join the incident channel**: `#incident-YYYY-MM-DD` in Slack/Teams
2. **Assign roles**: Incident Commander, Communications Lead, Technical Lead
3. **Assess scope** — which services are affected?

## Services in this System

{services_list}

## Diagnostic Commands

```bash
# Container status
docker compose ps

# Recent logs (all services)
docker compose logs --tail=100 --since=5m

# Resource usage
docker stats

# Network connectivity between containers
docker compose exec <service> curl -v http://<other_service>:<port>/health

# Database connectivity
docker compose exec <db_service> psql -U postgres -c "SELECT 1;"
```

## Common Issues & Resolutions

| Symptom | Likely Cause | First Step |
|---|---|---|
| Service keeps restarting | OOM kill or crash | `docker compose logs <svc>` — check last 50 lines |
| HTTP 502/503 | Upstream service down | Check upstream health: `docker compose ps` |
| Slow responses | DB slow query / high CPU | Check `docker stats`; run `EXPLAIN ANALYZE` on suspect queries |
| Auth failures | Token expiry / secret rotation | Verify env vars in `.env` match secrets manager |
| Data not persisting | Volume not mounted | Check `docker compose config` for volume definitions |

## Escalation Path

1. On-call engineer (immediate)
2. Service owner / team lead (if not resolved in 15 min)
3. Engineering manager (P1 only, 30 min+)
4. Vendor support (cloud provider outage confirmed)

## Post-Incident Actions

- [ ] Write post-mortem within 48 hours
- [ ] Add new alert for the signal that was missed
- [ ] Update this runbook with new findings
- [ ] Run a DR drill if infrastructure failure was involved
"""

    return RunbookResult(
        onboarding_guide=onboarding,
        deploy_runbook=deploy,
        rollback_runbook=rollback,
        scaling_runbook=scaling,
        incident_runbook=incident,
    )
