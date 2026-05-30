from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.models.schemas import AnalysisResult, NFRInput, NFRAnalysisResult, ScriptRequest, ScriptGenerationResult
from app.services.analyzer import analyze_docker_compose
from app.services.nfr_analyzer import analyze_nfr
from app.services.script_generator import generate_scripts

app = FastAPI(
    title="Cloud Service Analyser",
    description="Upload a docker-compose.yml to compare managed cloud services and costs across AWS, Azure, and GCP.",
    version="1.0.0",
)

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
async def analyze(file: UploadFile = File(...)):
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
async def analyze_nfr_endpoint(nfr: NFRInput):
    """Score all cloud providers against NFR requirements and return ranked recommendations."""
    try:
        return analyze_nfr(nfr)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/scripts/generate", response_model=ScriptGenerationResult, tags=["Scripts"])
async def generate_scripts_endpoint(req: ScriptRequest):
    """Generate Terraform, CI/CD, and Kubernetes scripts for the selected provider."""
    try:
        return generate_scripts(req)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
