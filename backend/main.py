from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import io
import zipfile
import uvicorn

from app.models.schemas import AnalysisResult, NFRInput, NFRAnalysisResult, ScriptRequest, ScriptGenerationResult
from app.services.analyzer import analyze_docker_compose
from app.services.nfr_analyzer import analyze_nfr
from app.services.script_generator import generate_scripts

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


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
