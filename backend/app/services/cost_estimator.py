from __future__ import annotations
from typing import Dict, List
from app.models.schemas import CostEstimatorInput, CostEstimatorResult, MonthlyProjection
from app.services.nfr_analyzer import ACTUAL_SERVICE_COSTS

PROVIDERS_ALL = ["aws", "azure", "gcp", "digitalocean", "oracle", "ibm", "linode"]

# Scaling factors: cost multiplier per unit of load
_RPS_FACTOR = 0.002          # extra $USD per RPS above 100
_USER_FACTOR = 0.00005       # extra $USD per concurrent user above 1000
_DATA_FACTOR = 0.025         # extra $USD per GB above 50


def _baseline_for_provider(provider: str, service_types: List[str], rps: int, users: int, data_gb: int) -> float:
    base = 0.0
    for st in service_types:
        costs = ACTUAL_SERVICE_COSTS.get(st, ACTUAL_SERVICE_COSTS.get("application", {}))
        base += costs.get(provider, 50.0)

    # Traffic scaling
    rps_extra = max(0, rps - 100) * _RPS_FACTOR
    user_extra = max(0, users - 1000) * _USER_FACTOR
    data_extra = max(0, data_gb - 50) * _DATA_FACTOR
    return round(base + rps_extra + user_extra + data_extra, 2)


def estimate_costs(inp: CostEstimatorInput) -> CostEstimatorResult:
    providers = inp.providers if inp.providers else PROVIDERS_ALL
    providers = [p for p in providers if p in PROVIDERS_ALL]
    if not providers:
        providers = PROVIDERS_ALL

    service_types = inp.service_types or ["application"]

    # Baseline month 1
    baseline: Dict[str, float] = {
        p: _baseline_for_provider(p, service_types, inp.throughput_rps, inp.concurrent_users, inp.data_storage_gb)
        for p in providers
    }

    # Monthly projections with compound growth
    projections: List[MonthlyProjection] = []
    growth = 1 + (inp.monthly_growth_pct / 100.0)
    for month in range(1, inp.months + 1):
        factor = growth ** (month - 1)
        projections.append(MonthlyProjection(
            month=month,
            costs={p: round(baseline[p] * factor, 2) for p in providers},
        ))

    cheapest = min(baseline, key=lambda p: baseline[p])

    # Break-even notes
    notes: List[str] = []
    sorted_providers = sorted(baseline.items(), key=lambda x: x[1])
    if len(sorted_providers) >= 2:
        cheap_p, cheap_cost = sorted_providers[0]
        second_p, second_cost = sorted_providers[1]
        if second_cost > 0:
            pct_diff = round((second_cost - cheap_cost) / second_cost * 100, 1)
            notes.append(f"{cheap_p.upper()} is {pct_diff}% cheaper than {second_p.upper()} at baseline load.")

    if inp.monthly_growth_pct > 0 and len(projections) == inp.months:
        final_month = projections[-1]
        most_expensive_final = max(final_month.costs.items(), key=lambda x: x[1])
        cheapest_final = min(final_month.costs.items(), key=lambda x: x[1])
        notes.append(
            f"After {inp.months} months at {inp.monthly_growth_pct}% monthly growth, "
            f"{cheapest_final[0].upper()} remains cheapest at ${cheapest_final[1]:,.0f}/mo "
            f"vs {most_expensive_final[0].upper()} at ${most_expensive_final[1]:,.0f}/mo."
        )

    recs: List[str] = []
    if inp.monthly_growth_pct > 20:
        recs.append("High growth rate detected — consider reserved/committed-use pricing to reduce costs by 30-60%.")
    if inp.data_storage_gb > 500:
        recs.append("Large data volume: evaluate object storage tiering (S3 Intelligent-Tiering, Azure Lifecycle Management).")
    if inp.throughput_rps > 1000:
        recs.append("High RPS: a CDN layer (CloudFront, Fastly) can reduce origin costs significantly.")
    if "queue" not in service_types and "database" in service_types:
        recs.append("Consider adding a message queue to decouple write load from the database.")
    if not recs:
        recs.append("Workload profile looks well-balanced. Review reserved pricing after 3 months of stable usage.")

    return CostEstimatorResult(
        baseline_monthly=baseline,
        projections=projections,
        cheapest_provider=cheapest,
        break_even_notes=notes,
        recommendations=recs,
    )
