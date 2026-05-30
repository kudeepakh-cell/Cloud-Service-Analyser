from pydantic import BaseModel, ConfigDict
from typing import Dict, List, Optional, Any


class CostRange(BaseModel):
    min: float
    max: float
    typical: float


class CloudServiceInfo(BaseModel):
    name: str
    service_type: str
    min_tier: str = ""
    monthly_cost: CostRange
    features: List[str]


class DetectedService(BaseModel):
    docker_name: str
    docker_image: str
    service_type: str
    category: str
    description: str
    is_custom_app: bool
    ports: List[str]
    has_volumes: bool
    has_sensitive_env: bool
    cloud_mappings: Dict[str, CloudServiceInfo]


class MissingServiceCloudOption(BaseModel):
    name: str
    service_type: str
    monthly_cost: CostRange


class MissingService(BaseModel):
    service_name: str
    category: str
    reason: str
    priority: str
    cloud_options: Dict[str, MissingServiceCloudOption]


class CostSummary(BaseModel):
    model_config = ConfigDict(extra='allow')
    cheapest_provider: str


class AnalysisResult(BaseModel):
    filename: str
    compose_version: str
    total_services: int
    detected_services: List[DetectedService]
    missing_services: List[MissingService]
    cost_summary: CostSummary
    general_recommendations: List[str]


# ── NFR Models ───────────────────────────────────────────────────────────────

class NFRInput(BaseModel):
    # Performance & Reliability
    availability_sla: str = "99.9"          # "99", "99.9", "99.99", "99.999"
    latency_p99_ms: int = 500               # target p99 latency in ms
    throughput_rps: int = 100               # requests per second
    concurrent_users: int = 1000

    # Data
    data_storage_gb: int = 50
    data_growth_monthly_pct: float = 10.0   # % monthly growth

    # Compliance & Security
    compliance: List[str] = []              # ["HIPAA","GDPR","SOC2","PCI-DSS","FedRAMP","ISO27001"]
    data_residency_required: bool = False
    encryption_at_rest: bool = True
    encryption_in_transit: bool = True

    # Geography
    regions: List[str] = ["us-east"]
    multi_region: bool = False
    disaster_recovery: bool = False

    # Budget
    monthly_budget_usd: float = 500.0

    # Team & Project
    team_size: int = 5
    team_expertise: str = "mid"             # "startup","mid","enterprise"
    project_type: str = "web_api"           # "web_api","data_pipeline","ml","iot","mobile_backend","microservices"

    # Scalability
    scaling_pattern: str = "horizontal"    # "horizontal","vertical","serverless","auto"
    expected_growth: str = "moderate"       # "low","moderate","high","hypergrowth"

    # DevOps Preferences
    ci_cd_tool: str = "github_actions"      # "github_actions","gitlab_ci","jenkins","azure_devops","circleci"
    git_workflow: str = "github_flow"       # "gitflow","trunk","github_flow","release_branches"
    container_strategy: str = "kubernetes"  # "kubernetes","docker_compose","serverless","ecs","aca"
    iac_tool: str = "terraform"             # "terraform","pulumi","bicep","cloudformation","cdk"

    # Project Management
    project_management: str = "github_projects"   # "github_projects","jira","linear","azure_boards","notion"
    issue_tracking: bool = True
    sprint_planning: bool = True
    code_review_workflow: bool = True

    # Services needed (from compose analysis or manual)
    service_types: List[str] = []           # e.g. ["database","cache","queue","search"]

    # Preferred providers (empty = no preference, AI decides)
    preferred_providers: List[str] = []


class NFRProviderScore(BaseModel):
    provider: str
    label: str
    score: float                    # 0-100
    cost_fit: float                 # 0-100
    compliance_fit: float           # 0-100
    reliability_fit: float          # 0-100
    scalability_fit: float          # 0-100
    strengths: List[str]
    weaknesses: List[str]
    recommended_services: Dict[str, str]    # service_type -> service_name
    estimated_monthly_cost: float


class NFRAnalysisResult(BaseModel):
    ai_powered: bool
    reasoning: str
    recommended_provider: str
    recommended_provider_label: str
    scores: List[NFRProviderScore]
    architecture_notes: List[str]
    compliance_notes: List[str]
    cost_breakdown: Dict[str, float]


# ── Script Generation Models ─────────────────────────────────────────────────

class ScriptRequest(BaseModel):
    nfr: NFRInput
    selected_provider: str
    project_name: str = "my-project"
    services: List[str] = []               # service types to provision
    include_monitoring: bool = True
    include_security: bool = True
    include_backup: bool = True


class GeneratedScript(BaseModel):
    filename: str
    language: str                           # "hcl","yaml","bash","groovy","json","markdown"
    category: str                           # "terraform","ci_cd","kubernetes","ansible","docs"
    description: str
    content: str


class ScriptGenerationResult(BaseModel):
    project_name: str
    provider: str
    iac_tool: str
    ci_cd_tool: str
    scripts: List[GeneratedScript]
    setup_instructions: List[str]


# ── Service Catalog Models ───────────────────────────────────────────────────

class CatalogService(BaseModel):
    id: str
    name: str
    category: str
    subcategory: str
    description: str
    use_cases: List[str]
    providers: Dict[str, Any]              # provider -> { name, tier, cost_min, url }


class ServiceCatalogResult(BaseModel):
    total: int
    categories: List[str]
    services: List[CatalogService]

