from pydantic import BaseModel, ConfigDict, field_validator, model_validator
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
    image_tag: str = "latest"          # e.g. "15", "7.2", "alpine"
    service_type: str
    category: str
    description: str
    is_custom_app: bool
    ports: List[str]
    has_volumes: bool
    has_sensitive_env: bool
    resource_limits: Optional[Dict[str, str]] = None   # {"cpu": "0.5", "memory": "512m"}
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

    # ── Validators ──────────────────────────────────────────────────────────

    @field_validator("availability_sla")
    @classmethod
    def validate_availability_sla(cls, v: str) -> str:
        allowed = {"99", "99.9", "99.99", "99.999"}
        if v not in allowed:
            raise ValueError(f"availability_sla must be one of {sorted(allowed)}")
        return v

    @field_validator("latency_p99_ms")
    @classmethod
    def validate_latency(cls, v: int) -> int:
        if v < 1 or v > 60_000:
            raise ValueError("latency_p99_ms must be between 1 and 60000 ms")
        return v

    @field_validator("throughput_rps")
    @classmethod
    def validate_throughput(cls, v: int) -> int:
        if v < 1 or v > 1_000_000:
            raise ValueError("throughput_rps must be between 1 and 1,000,000")
        return v

    @field_validator("concurrent_users")
    @classmethod
    def validate_concurrent_users(cls, v: int) -> int:
        if v < 1 or v > 100_000_000:
            raise ValueError("concurrent_users must be between 1 and 100,000,000")
        return v

    @field_validator("data_storage_gb")
    @classmethod
    def validate_storage(cls, v: int) -> int:
        if v < 1 or v > 10_000_000:
            raise ValueError("data_storage_gb must be between 1 and 10,000,000 GB")
        return v

    @field_validator("data_growth_monthly_pct")
    @classmethod
    def validate_growth_pct(cls, v: float) -> float:
        if v < 0 or v > 1_000:
            raise ValueError("data_growth_monthly_pct must be between 0 and 1000")
        return v

    @field_validator("monthly_budget_usd")
    @classmethod
    def validate_budget(cls, v: float) -> float:
        if v < 0 or v > 10_000_000:
            raise ValueError("monthly_budget_usd must be between 0 and 10,000,000")
        return v

    @field_validator("team_size")
    @classmethod
    def validate_team_size(cls, v: int) -> int:
        if v < 1 or v > 100_000:
            raise ValueError("team_size must be between 1 and 100,000")
        return v

    @field_validator("team_expertise")
    @classmethod
    def validate_team_expertise(cls, v: str) -> str:
        allowed = {"startup", "mid", "enterprise"}
        if v not in allowed:
            raise ValueError(f"team_expertise must be one of {sorted(allowed)}")
        return v

    @field_validator("scaling_pattern")
    @classmethod
    def validate_scaling_pattern(cls, v: str) -> str:
        allowed = {"horizontal", "vertical", "serverless", "auto", "hybrid"}
        if v not in allowed:
            raise ValueError(f"scaling_pattern must be one of {sorted(allowed)}")
        return v

    @field_validator("expected_growth")
    @classmethod
    def validate_expected_growth(cls, v: str) -> str:
        allowed = {"low", "moderate", "high", "hypergrowth"}
        if v not in allowed:
            raise ValueError(f"expected_growth must be one of {sorted(allowed)}")
        return v

    @field_validator("compliance")
    @classmethod
    def validate_compliance(cls, v: List[str]) -> List[str]:
        allowed = {"HIPAA", "GDPR", "SOC2", "PCI-DSS", "FedRAMP", "ISO27001", "HITRUST", "CCPA"}
        invalid = [c for c in v if c not in allowed]
        if invalid:
            raise ValueError(f"Unknown compliance standards: {invalid}. Allowed: {sorted(allowed)}")
        return v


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


# ── ADR Generator Models ──────────────────────────────────────────────────────

class ADROption(BaseModel):
    name: str
    pros: List[str]
    cons: List[str]
    score: Optional[float] = None


class ADRInput(BaseModel):
    title: str
    context: str
    options: List[str]
    constraints: List[str] = []
    team_size: int = 5
    budget_usd: float = 1000.0


class ADRResult(BaseModel):
    title: str
    date: str
    status: str
    context: str
    decision: str
    rationale: str
    options: List[ADROption]
    consequences_positive: List[str]
    consequences_negative: List[str]
    markdown: str


# ── Cost Estimator Models ─────────────────────────────────────────────────────

class MonthlyProjection(BaseModel):
    month: int
    costs: Dict[str, float]


class CostEstimatorInput(BaseModel):
    service_types: List[str]
    throughput_rps: int = 100
    data_storage_gb: int = 50
    concurrent_users: int = 1000
    monthly_growth_pct: float = 10.0
    months: int = 12
    providers: List[str] = []


class CostEstimatorResult(BaseModel):
    baseline_monthly: Dict[str, float]
    projections: List[MonthlyProjection]
    cheapest_provider: str
    break_even_notes: List[str]
    recommendations: List[str]


# ── Migration Readiness Models ────────────────────────────────────────────────

class ServiceMigrationItem(BaseModel):
    name: str
    service_type: str
    effort: str
    risk: str
    notes: str
    portability_score: int


class MigrationReadinessInput(BaseModel):
    compose_yaml: str
    target_provider: str = "aws"
    strategy: str = "re-platform"


class MigrationReadinessResult(BaseModel):
    readiness_score: int
    grade: str
    total_services: int
    services: List[ServiceMigrationItem]
    effort_summary: Dict[str, int]
    recommended_strategy: str
    phases: List[Dict[str, Any]]
    estimated_weeks: int


# ── Security Checker Models ───────────────────────────────────────────────────

class SecurityFinding(BaseModel):
    severity: str
    category: str
    service: str
    finding: str
    remediation: str
    cwe: Optional[str] = None


class ComplianceGap(BaseModel):
    framework: str
    control: str
    status: str
    detail: str


class SecurityCheckerInput(BaseModel):
    compose_yaml: str
    compliance_frameworks: List[str] = []


class SecurityCheckerResult(BaseModel):
    overall_score: int
    risk_level: str
    findings: List[SecurityFinding]
    compliance_gaps: List[ComplianceGap]
    hardened_compose: str
    summary: Dict[str, int]


# ── API Validator Models ──────────────────────────────────────────────────────

class APIViolation(BaseModel):
    severity: str
    rule: str
    location: str
    detail: str
    suggestion: str


class APIValidatorInput(BaseModel):
    spec_text: str
    spec_format: str = "openapi"
    check_breaking_changes: bool = False
    previous_spec_text: Optional[str] = None


class APIValidatorResult(BaseModel):
    is_valid: bool
    score: int
    violations: List[APIViolation]
    stats: Dict[str, Any]
    summary: str


# ── IaC Linter Models ─────────────────────────────────────────────────────────

class IaCIssue(BaseModel):
    severity: str
    rule_id: str
    resource: str
    line: Optional[int] = None
    issue: str
    fix: str


class IaCLinterInput(BaseModel):
    iac_text: str
    tool: str = "terraform"
    provider: str = "aws"


class IaCLinterResult(BaseModel):
    score: int
    issues: List[IaCIssue]
    summary: Dict[str, int]
    recommendations: List[str]


# ── Observability Recommender Models ─────────────────────────────────────────

class ObsTool(BaseModel):
    name: str
    category: str
    type: str
    monthly_cost_usd: float
    pros: List[str]
    cons: List[str]


class ObsStack(BaseModel):
    name: str
    tools: List[ObsTool]
    total_monthly_cost: float
    operational_overhead: str
    pros: List[str]
    cons: List[str]


class ObservabilityInput(BaseModel):
    service_types: List[str] = []
    provider: str = "aws"
    monthly_budget_usd: float = 200.0
    team_size: int = 5
    team_expertise: str = "mid"


class ObservabilityResult(BaseModel):
    recommended_stack: ObsStack
    all_stacks: List[ObsStack]
    compose_snippet: str


# ── Team Topology Models ──────────────────────────────────────────────────────

class TeamOwnership(BaseModel):
    service: str
    domain: str
    team_type: str
    suggested_team: str
    ownership_clarity: str


class TeamTopologyInput(BaseModel):
    services: List[str]
    team_names: List[str] = []
    team_size: int = 10
    org_type: str = "startup"


class TeamTopologyResult(BaseModel):
    ownership_map: List[TeamOwnership]
    raci_markdown: str
    codeowners_content: str
    topology_recommendations: List[str]
    unowned_services: List[str]


# ── DR Planner Models ─────────────────────────────────────────────────────────

class DRStrategy(BaseModel):
    name: str
    description: str
    rto_minutes: int
    rpo_minutes: int
    monthly_cost_usd: float
    complexity: str


class ChaosTest(BaseModel):
    name: str
    description: str
    tool: str
    command: str


class DRPlannerInput(BaseModel):
    services: List[str]
    provider: str = "aws"
    rto_minutes: int = 60
    rpo_minutes: int = 15
    monthly_budget_usd: float = 500.0


class DRPlannerResult(BaseModel):
    recommended_strategy: DRStrategy
    all_strategies: List[DRStrategy]
    runbook: str
    chaos_tests: List[ChaosTest]
    estimated_monthly_cost_usd: float


# ── Vulnerability Scanner Models ──────────────────────────────────────────────

class Vulnerability(BaseModel):
    cve_id: str
    service: str
    image: str
    severity: str
    cvss_score: float
    description: str
    fixed_in: Optional[str] = None
    remediation: str


class VulnScannerInput(BaseModel):
    compose_yaml: str


class VulnScannerResult(BaseModel):
    total_services: int
    vulnerabilities: List[Vulnerability]
    risk_score: int
    summary: Dict[str, int]
    recommendations: List[str]


# ── Runbook Generator Models ──────────────────────────────────────────────────

class RunbookInput(BaseModel):
    compose_yaml: str
    provider: str = "aws"
    ci_cd_tool: str = "github_actions"
    git_workflow: str = "github_flow"
    project_name: str = "my-project"


class RunbookResult(BaseModel):
    onboarding_guide: str
    deploy_runbook: str
    rollback_runbook: str
    scaling_runbook: str
    incident_runbook: str


# ── Portability Scorer Models ─────────────────────────────────────────────────

class PortabilityItem(BaseModel):
    service_name: str
    image: str
    service_type: str
    portability_score: int
    portability_label: str
    lock_in_factors: List[str]
    portable_alternatives: List[str]


class PortabilityScorerInput(BaseModel):
    compose_yaml: str


class PortabilityScorerResult(BaseModel):
    overall_score: float
    overall_label: str
    items: List[PortabilityItem]
    recommendations: List[str]
    migration_effort: str

