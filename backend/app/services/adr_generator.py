from __future__ import annotations
from datetime import date
from typing import List, Tuple
from app.models.schemas import ADRInput, ADRResult, ADROption


def _score_option(option: str, constraints: List[str], budget: float, team_size: int) -> Tuple[float, List[str], List[str]]:
    """Score an option and return (score, pros, cons)."""
    opt = option.lower()
    pros: List[str] = []
    cons: List[str] = []
    score = 5.0

    # Managed / SaaS
    if any(k in opt for k in ("managed", "saas", "cloud", "hosted")):
        pros.append("Reduced operational overhead")
        pros.append("Built-in high availability and SLA guarantees")
        score += 1.5
        if budget < 500:
            cons.append("Higher recurring cost compared to self-hosted")
            score -= 0.5

    # Self-hosted / on-prem
    if any(k in opt for k in ("self-host", "on-prem", "self managed")):
        pros.append("Full control and customisation")
        pros.append("Potentially lower long-term cost at scale")
        if team_size < 5:
            cons.append("High operational burden for a small team")
            score -= 1.5
        else:
            score += 0.5

    # Open source
    if any(k in opt for k in ("open source", "oss", "open-source")):
        pros.append("No vendor lock-in")
        pros.append("Community-driven innovation and transparency")
        score += 0.5

    # Kubernetes
    if any(k in opt for k in ("kubernetes", "k8s", "eks", "aks", "gke")):
        pros.append("Industry-standard container orchestration")
        pros.append("Portable across all major cloud providers")
        if team_size < 3:
            cons.append("Operationally complex for a very small team")
            score -= 1.0
        else:
            score += 0.5

    # Serverless
    if any(k in opt for k in ("serverless", "lambda", "functions", "cloud run", "fargate")):
        pros.append("Zero server management")
        pros.append("Pay-per-use — cost scales to zero at idle")
        cons.append("Cold start latency may affect p99 response times")
        cons.append("Execution time and memory limits to consider")
        score += 0.8

    # Microservices
    if any(k in opt for k in ("microservice", "micro-service", "soa")):
        pros.append("Independent scaling and deployment per service")
        pros.append("Technology flexibility per bounded context")
        if team_size < 5:
            cons.append("Organisational complexity outweighs benefits for small teams")
            score -= 0.8

    # Monolith
    if any(k in opt for k in ("monolith", "monolithic", "single app")):
        pros.append("Simpler development, testing, and debugging")
        pros.append("Lower operational and deployment complexity")
        if team_size < 8:
            score += 0.5
        else:
            cons.append("Harder to scale or deploy individual components independently")
            score -= 0.5

    # GraphQL
    if "graphql" in opt:
        pros.append("Flexible queries reduce over-fetching and under-fetching")
        pros.append("Strong typing and self-documenting schema")
        cons.append("Higher backend complexity; N+1 query risk without DataLoader")
        score += 0.3

    # REST
    if any(k in opt for k in ("rest", "restful", "http api")):
        pros.append("Universally understood and well-tooled")
        pros.append("Stateless — easy to cache and scale horizontally")
        score += 0.5

    # Constraint matching
    for constraint in constraints:
        c_lower = constraint.lower()
        if any(k in c_lower for k in ("low cost", "budget", "cheap")) and any(k in opt for k in ("enterprise", "managed")):
            cons.append(f"May conflict with cost constraint: '{constraint}'")
            score -= 0.3
        if any(k in c_lower for k in ("high availability", "99.9", "99.99")) and "self-host" in opt and team_size < 5:
            cons.append("Achieving required HA self-hosted demands significant ops expertise")
            score -= 0.5
        elif any(k in c_lower for k in ("high availability", "99.9", "99.99")) and "managed" in opt:
            pros.append("HA with SLA guarantees satisfies availability constraint")
            score += 0.5

    score = max(1.0, min(10.0, round(score, 1)))
    if not pros:
        pros.append("Viable option for the stated requirements")
    if not cons:
        cons.append("No significant drawbacks identified for this context")
    return score, pros, cons


def generate_adr(inp: ADRInput) -> ADRResult:
    today = date.today().isoformat()

    scored: List[ADROption] = []
    for opt in inp.options:
        s, pros, cons = _score_option(opt, inp.constraints, inp.budget_usd, inp.team_size)
        scored.append(ADROption(name=opt, pros=pros, cons=cons, score=s))
    scored.sort(key=lambda x: x.score or 0, reverse=True)

    winner = scored[0]
    runners_up = scored[1:]

    rationale_lines = [f"**{winner.name}** was selected with a score of {winner.score}/10 because:"]
    for p in winner.pros:
        rationale_lines.append(f"- {p}")
    if inp.constraints:
        rationale_lines.append("\nThe following constraints drove this decision:")
        for c in inp.constraints:
            rationale_lines.append(f"- {c}")
    if runners_up:
        rationale_lines.append(f"\nThe runner-up option was **{runners_up[0].name}** (score: {runners_up[0].score}/10), which was not chosen because:")
        for c in runners_up[0].cons[:2]:
            rationale_lines.append(f"- {c}")

    consequences_positive = [
        f"{winner.name} becomes the team-standard approach for this category of decision.",
        "A written ADR provides an audit trail and reduces repeated debates.",
    ] + winner.pros[:2]

    consequences_negative = winner.cons + [
        "This ADR should be reviewed if team size, budget, or strategic constraints change.",
    ]

    # Markdown output
    lines = [
        f"# ADR: {inp.title}",
        "",
        f"**Date:** {today}  ",
        f"**Status:** Accepted  ",
        f"**Deciders:** Engineering team ({inp.team_size} members)  ",
        "",
        "## Context and Problem Statement",
        "",
        inp.context,
        "",
    ]
    if inp.constraints:
        lines += ["## Constraints", ""]
        for c in inp.constraints:
            lines.append(f"- {c}")
        lines.append("")

    lines += ["## Options Considered", ""]
    for opt in scored:
        lines.append(f"### {opt.name}  _(Score: {opt.score}/10)_")
        lines.append("")
        lines.append("**Pros:**")
        for p in opt.pros:
            lines.append(f"- {p}")
        lines.append("")
        lines.append("**Cons:**")
        for c in opt.cons:
            lines.append(f"- {c}")
        lines.append("")

    lines += [
        "## Decision Outcome",
        "",
        f"**Chosen option: {winner.name}**",
        "",
        "## Rationale",
        "",
        "\n".join(rationale_lines),
        "",
        "## Positive Consequences",
        "",
    ]
    for p in consequences_positive:
        lines.append(f"- {p}")
    lines += ["", "## Negative Consequences / Risks", ""]
    for n in consequences_negative:
        lines.append(f"- {n}")

    return ADRResult(
        title=inp.title,
        date=today,
        status="Accepted",
        context=inp.context,
        decision=winner.name,
        rationale="\n".join(rationale_lines),
        options=scored,
        consequences_positive=consequences_positive,
        consequences_negative=consequences_negative,
        markdown="\n".join(lines),
    )
