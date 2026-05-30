from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import io
import zipfile
import uvicorn

from app.models.schemas import (
    AnalysisResult, NFRInput, NFRAnalysisResult, ScriptRequest, ScriptGenerationResult,
    ADRInput, ADRResult,
    CostEstimatorInput, CostEstimatorResult,
    MigrationReadinessInput, MigrationReadinessResult,
    SecurityCheckerInput, SecurityCheckerResult,
    APIValidatorInput, APIValidatorResult,
    IaCLinterInput, IaCLinterResult,
    ObservabilityInput, ObservabilityResult,
    TeamTopologyInput, TeamTopologyResult,
    DRPlannerInput, DRPlannerResult,
    VulnScannerInput, VulnScannerResult,
    RunbookInput, RunbookResult,
    PortabilityScorerInput, PortabilityScorerResult,
)
from app.services.analyzer import analyze_docker_compose
from app.services.nfr_analyzer import analyze_nfr
from app.services.script_generator import generate_scripts
from app.services.adr_generator import generate_adr
from app.services.cost_estimator import estimate_costs
from app.services.migration_assessor import assess_migration
from app.services.security_checker import check_security
from app.services.api_validator import validate_api
from app.services.iac_linter import lint_iac
from app.services.observability_recommender import recommend_observability
from app.services.team_topology import map_topology
from app.services.dr_planner import plan_dr
from app.services.vuln_scanner import scan_vulnerabilities
from app.services.runbook_generator import generate_runbook
from app.services.portability_scorer import score_portability

limiter = Limiter(key_func=get_remote_address, default_limits=["200/hour"])

app = FastAPI(
    title="Cloud Service Analyser",
    description="Upload a docker-compose.yml to compare managed cloud services and costs across AWS, Azure, and GCP.",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_FILE_SIZE = 1_000_000  # 1 MB


@app.get("/api/health", tags=["System"])
async def health():
    return {"status": "ok"}


@app.post("/api/analyze", response_model=AnalysisResult, tags=["Analysis"])
@limiter.limit("30/minute")
async def analyze(request: Request, file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith((".yml", ".yaml")):
        raise HTTPException(
            status_code=400,
            detail="Only .yml / .yaml files are accepted.",
        )

    raw = await file.read()

    if len(raw) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {MAX_FILE_SIZE // 1000} KB.",
        )

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded.")

    try:
        result = analyze_docker_compose(text, file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unexpected error while analysing the file.",
        )

    return result


@app.post("/api/nfr/analyze", response_model=NFRAnalysisResult, tags=["NFR"])
@limiter.limit("30/minute")
async def analyze_nfr_endpoint(request: Request, nfr: NFRInput):
    """Score all cloud providers against NFR requirements and return ranked recommendations."""
    try:
        return analyze_nfr(nfr)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/scripts/generate", response_model=ScriptGenerationResult, tags=["Scripts"])
@limiter.limit("15/minute")
async def generate_scripts_endpoint(request: Request, req: ScriptRequest):
    """Generate Terraform, CI/CD, and Kubernetes scripts for the selected provider."""
    try:
        return generate_scripts(req)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/scripts/zip", tags=["Scripts"])
@limiter.limit("15/minute")
async def download_scripts_zip(request: Request, req: ScriptRequest):
    """Generate all scripts and return them as a downloadable ZIP archive."""
    try:
        result = generate_scripts(req)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for script in result.scripts:
            filename = script.filename if hasattr(script, "filename") and script.filename else f"{script.name}"
            zf.writestr(filename, script.content)

    buf.seek(0)
    safe_name = req.project_name.replace(" ", "_")
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_scripts.zip"'},
    )


# ── New Tools ────────────────────────────────────────────────────────────────

@app.post("/api/adr/generate", response_model=ADRResult, tags=["Tools"])
@limiter.limit("30/minute")
async def adr_generate(request: Request, inp: ADRInput):
    """Generate a structured Architecture Decision Record."""
    try:
        return generate_adr(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/cost/estimate", response_model=CostEstimatorResult, tags=["Tools"])
@limiter.limit("30/minute")
async def cost_estimate(request: Request, inp: CostEstimatorInput):
    """12-month cost projection per cloud provider based on compose services."""
    try:
        return estimate_costs(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/migration/assess", response_model=MigrationReadinessResult, tags=["Tools"])
@limiter.limit("30/minute")
async def migration_assess(request: Request, inp: MigrationReadinessInput):
    """Assess cloud migration readiness and generate a phased migration plan."""
    try:
        return assess_migration(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/security/check", response_model=SecurityCheckerResult, tags=["Tools"])
@limiter.limit("30/minute")
async def security_check(request: Request, inp: SecurityCheckerInput):
    """Security posture check for Docker Compose configurations."""
    try:
        return check_security(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/api/validate", response_model=APIValidatorResult, tags=["Tools"])
@limiter.limit("30/minute")
async def api_validate(request: Request, inp: APIValidatorInput):
    """Validate an OpenAPI/Swagger spec against best practices."""
    try:
        return validate_api(inp)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/iac/lint", response_model=IaCLinterResult, tags=["Tools"])
@limiter.limit("30/minute")
async def iac_lint(request: Request, inp: IaCLinterInput):
    """Lint Terraform/IaC files for security and best practice violations."""
    try:
        return lint_iac(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/observability/recommend", response_model=ObservabilityResult, tags=["Tools"])
@limiter.limit("30/minute")
async def observability_recommend(request: Request, inp: ObservabilityInput):
    """Recommend an observability stack based on budget and team profile."""
    try:
        return recommend_observability(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/team/topology", response_model=TeamTopologyResult, tags=["Tools"])
@limiter.limit("30/minute")
async def team_topology(request: Request, inp: TeamTopologyInput):
    """Map services to team ownership and generate RACI and CODEOWNERS."""
    try:
        return map_topology(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/dr/plan", response_model=DRPlannerResult, tags=["Tools"])
@limiter.limit("30/minute")
async def dr_plan(request: Request, inp: DRPlannerInput):
    """Generate a Disaster Recovery plan with chaos test scenarios."""
    try:
        return plan_dr(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/vuln/scan", response_model=VulnScannerResult, tags=["Tools"])
@limiter.limit("30/minute")
async def vuln_scan(request: Request, inp: VulnScannerInput):
    """Scan Docker image versions for known CVEs."""
    try:
        return scan_vulnerabilities(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/runbook/generate", response_model=RunbookResult, tags=["Tools"])
@limiter.limit("30/minute")
async def runbook_generate(request: Request, inp: RunbookInput):
    """Generate onboarding, deploy, rollback, scaling, and incident runbooks."""
    try:
        return generate_runbook(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/portability/score", response_model=PortabilityScorerResult, tags=["Tools"])
@limiter.limit("30/minute")
async def portability_score(request: Request, inp: PortabilityScorerInput):
    """Score multi-cloud portability for services in a compose file."""
    try:
        return score_portability(inp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
