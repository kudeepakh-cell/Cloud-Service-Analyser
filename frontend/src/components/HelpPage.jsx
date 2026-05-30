import { useState } from 'react'

const SECTIONS = [
  {
    id: 'getting-started',
    icon: '🚀',
    title: 'Getting Started',
    content: (
      <div className="space-y-4">
        <p className="text-slate-600 dark:text-slate-300">
          Cloud Service Analyser is a local, zero-dependency toolkit for cloud architecture decisions.
          All processing happens on your machine — no data leaves your browser or local network.
        </p>
        <div className="bg-indigo-50 dark:bg-indigo-900/30 border border-indigo-200 dark:border-indigo-700 rounded-xl p-4">
          <p className="text-sm font-semibold text-indigo-700 dark:text-indigo-300 mb-2">Quick start</p>
          <ol className="list-decimal list-inside space-y-1 text-sm text-slate-600 dark:text-slate-300">
            <li>Pick a tool from the left sidebar under the relevant category.</li>
            <li>Fill in the form — every field has a placeholder or example to guide you.</li>
            <li>Click the action button (Analyze / Generate / Assess / etc.).</li>
            <li>Review the results — most tools show multiple tabs or sections.</li>
            <li>Copy or download any generated output (code, markdown, YAML) using the copy buttons.</li>
          </ol>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-2">
          {[
            { emoji: '🔍', label: 'Analysis', desc: '4 tools' },
            { emoji: '🧠', label: 'Advisor',  desc: '4 tools' },
            { emoji: '🔒', label: 'Security', desc: '2 tools' },
            { emoji: '🛠', label: 'Dev Tools', desc: '4 tools' },
          ].map(c => (
            <div key={c.label} className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-3 text-center">
              <div className="text-2xl mb-1">{c.emoji}</div>
              <p className="text-sm font-semibold text-slate-700 dark:text-slate-200">{c.label}</p>
              <p className="text-xs text-slate-400">{c.desc}</p>
            </div>
          ))}
        </div>
      </div>
    ),
  },
  {
    id: 'analysis',
    icon: '🔍',
    title: 'Analysis Tools',
    content: (
      <div className="space-y-6">
        {[
          {
            name: '🔍 Compose Analyzer',
            steps: [
              'Click "Compose Analyzer" in the sidebar.',
              'Drag-and-drop or click to upload your docker-compose.yml file.',
              'Optionally select which cloud providers to compare (AWS, Azure, GCP, DigitalOcean, Oracle, IBM, Linode).',
              'Click Analyze — results appear in 5 tabs: Overview, By Service, Cost Summary, Missing Services, All Services.',
              'The Consolidated Table shows every service × every provider with the cheapest option highlighted.',
            ],
            tip: 'Use the pre-built provider presets (Big 3, Budget, Enterprise) to quickly narrow down your comparison.',
          },
          {
            name: '🚀 Migration Readiness',
            steps: [
              'Paste your docker-compose.yml content into the text area.',
              'Choose your target cloud provider.',
              'Select a migration strategy: Lift & Shift, Re-platform, or Re-architect.',
              'Enter your team size and expertise level.',
              'Click Assess — you get a readiness score (0–100), per-service complexity ratings, and a phased migration plan.',
            ],
            tip: 'A score above 70 means your stack is well-suited for migration. Below 40 suggests significant refactoring is needed first.',
          },
          {
            name: '🌐 Portability Scorer',
            steps: [
              'Paste your docker-compose.yml content into the text area.',
              'Select one or more target providers using the toggle buttons.',
              'Click Score — each service gets a portability rating from 1 (locked-in) to 5 (fully portable).',
              'Review lock-in factors (red badges) and portable alternatives (green badges).',
              'Read the recommendations section for concrete next steps.',
            ],
            tip: 'Services scoring below 3 are worth prioritising in your migration plan — they carry the most risk.',
          },
          {
            name: '🛡 Vulnerability Scanner',
            steps: [
              'Enter container image names, one per line (e.g. postgres:15, nginx:1.24).',
              'Click Scan — results group CVEs by image, sorted from critical to low.',
              'Each CVE shows the ID, affected versions, severity, and a fix recommendation.',
              'Images with no known CVEs show a green "No known CVEs" badge.',
            ],
            tip: 'Always pin image tags (e.g. postgres:15.4 not postgres:latest) to avoid pulling vulnerable versions unknowingly.',
          },
        ].map(tool => (
          <div key={tool.name} className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-3">{tool.name}</h3>
            <ol className="list-decimal list-inside space-y-1 text-sm text-slate-600 dark:text-slate-300 mb-3">
              {tool.steps.map((s, i) => <li key={i}>{s}</li>)}
            </ol>
            <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-700 rounded-lg px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
              💡 <strong>Tip:</strong> {tool.tip}
            </div>
          </div>
        ))}
      </div>
    ),
  },
  {
    id: 'advisor',
    icon: '🧠',
    title: 'Advisor Tools',
    content: (
      <div className="space-y-6">
        {[
          {
            name: '🧠 NFR Advisor',
            steps: [
              'Open NFR Advisor from the sidebar.',
              'Work through the form sections: Availability & Performance, Compliance, Infrastructure, Team & Budget.',
              'Set your availability SLA (e.g. 99.9%), p99 latency target, throughput (RPS), and concurrent users.',
              'Tick the compliance frameworks your workload must meet (HIPAA, GDPR, SOC2, PCI-DSS, etc.).',
              'Click Analyse — you get a scored ranking of all 7 providers with cost breakdowns and architecture notes.',
              'Select a provider and click Generate Scripts to get Terraform, CI/CD pipelines, Kubernetes manifests, and setup scripts.',
            ],
            tip: 'The weighted score balances reliability, compliance, cost fit, scalability, team expertise, and region coverage — adjust inputs to see how the ranking shifts.',
          },
          {
            name: '💰 Cost Estimator',
            steps: [
              'Paste your docker-compose.yml content.',
              'Enter traffic parameters: requests per second, concurrent users, data volume (GB), and monthly growth rate (%).',
              'Select target providers using the chip buttons.',
              'Click Estimate — you get per-provider monthly cost cards, recommendations, and a 12-month projection table.',
            ],
            tip: 'Set a realistic monthly growth rate to see how costs scale over the year — even 10% monthly compounds significantly.',
          },
          {
            name: '📊 Observability Recommender',
            steps: [
              'Enter your monthly observability budget in USD.',
              'Set your team size and expertise level (beginner / intermediate / expert).',
              'Choose your cloud provider and enter your service names (comma-separated).',
              'Click Recommend — your best-fit stack is highlighted with a pros/cons breakdown.',
              'Expand "All Stacks" to compare alternatives.',
              'Copy the generated docker-compose snippet to add observability to your existing stack.',
            ],
            tip: 'Small teams with limited budgets should start with the self-hosted Prometheus + Grafana stack — it\'s free and highly capable.',
          },
          {
            name: '♻️ DR Planner',
            steps: [
              'Enter your service names (comma-separated).',
              'Set your RTO (Recovery Time Objective) in minutes — how long can you be down?',
              'Set your RPO (Recovery Point Objective) in minutes — how much data loss is acceptable?',
              'Enter your monthly DR budget and select your cloud provider.',
              'Click Plan — you get a recommended strategy with cost, complexity, and availability metrics.',
              'Review the chaos test commands and expand the generated runbook for operational procedures.',
            ],
            tip: 'RTO < 15 min typically requires Active-Active. RTO 15–60 min suits Warm Standby. Higher RTO can use Backup & Restore to save cost.',
          },
        ].map(tool => (
          <div key={tool.name} className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-3">{tool.name}</h3>
            <ol className="list-decimal list-inside space-y-1 text-sm text-slate-600 dark:text-slate-300 mb-3">
              {tool.steps.map((s, i) => <li key={i}>{s}</li>)}
            </ol>
            <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-700 rounded-lg px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
              💡 <strong>Tip:</strong> {tool.tip}
            </div>
          </div>
        ))}
      </div>
    ),
  },
  {
    id: 'security',
    icon: '🔒',
    title: 'Security Tools',
    content: (
      <div className="space-y-6">
        {[
          {
            name: '🔒 Security Checker',
            steps: [
              'Paste your docker-compose.yml content into the text area.',
              'Click Check — the tool scans for misconfigurations and produces a security score (0–100).',
              'Review compliance gaps — each gap is mapped to frameworks: SOC2, GDPR, HIPAA, PCI-DSS, ISO27001.',
              'Read each finding: severity badge, affected service, description, and remediation steps.',
              'Copy the hardened docker-compose.yml from the bottom panel — it has the issues fixed for you.',
            ],
            tip: 'A score below 50 means critical issues are present. Fix critical and high findings before deploying to production.',
          },
          {
            name: '📋 IaC Linter',
            steps: [
              'Select your IaC type: Terraform, CloudFormation, or Bicep.',
              'Paste your infrastructure code into the text area.',
              'Click Lint — you get a score, severity breakdown, and an issues list.',
              'Each issue shows: rule ID, affected resource, line number, description, and suggested fix.',
              'Read the recommendations panel for high-level guidance.',
            ],
            tip: 'Prioritise wildcard IAM permissions and hardcoded credentials first — they are the most exploited misconfigurations in cloud breaches.',
          },
        ].map(tool => (
          <div key={tool.name} className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-3">{tool.name}</h3>
            <ol className="list-decimal list-inside space-y-1 text-sm text-slate-600 dark:text-slate-300 mb-3">
              {tool.steps.map((s, i) => <li key={i}>{s}</li>)}
            </ol>
            <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-700 rounded-lg px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
              💡 <strong>Tip:</strong> {tool.tip}
            </div>
          </div>
        ))}
      </div>
    ),
  },
  {
    id: 'devtools',
    icon: '🛠',
    title: 'Dev Tools',
    content: (
      <div className="space-y-6">
        {[
          {
            name: '📝 ADR Generator',
            steps: [
              'Enter the decision title (e.g. "Choose a message broker").',
              'Describe the context — what problem are you solving and what constraints exist?',
              'Add your options as a JSON array: [{"name":"RabbitMQ"},{"name":"Kafka"},{"name":"SQS"}].',
              'List your constraints (comma-separated): e.g. "low latency, managed service, GDPR compliance".',
              'Enter the names of the decision makers.',
              'Click Generate — each option is scored 1–10, a winner is selected, and a full ADR is produced in Markdown.',
              'Copy the Markdown ADR and commit it to your docs/adr/ directory.',
            ],
            tip: 'ADRs are most valuable when written at decision time. Use this tool to capture real trade-offs rather than justifying decisions made after the fact.',
          },
          {
            name: '✅ API Validator',
            steps: [
              'Paste your OpenAPI / Swagger spec (YAML or JSON) into the text area.',
              'Optionally tick "Check for breaking changes" and paste your previous spec version.',
              'Click Validate — you get a validity badge, score, and list of violations.',
              'Each violation shows: rule, location in the spec, description, and a suggested fix.',
              'Breaking changes (removed endpoints, changed response schemas) are highlighted separately.',
            ],
            tip: 'Run this on every PR that touches your API spec. Breaking changes in a public API require a major version bump.',
          },
          {
            name: '👥 Team Topology Mapper',
            steps: [
              'Enter your service names (comma-separated).',
              'Optionally enter team names if you already have a structure.',
              'Select your organisation type (startup / scale-up / enterprise).',
              'Enter your total engineering team size.',
              'Click Map — services are assigned to domains and team types (stream-aligned, platform, enabling, complicated-subsystem).',
              'Switch between tabs: Ownership Map, RACI Table, CODEOWNERS file, and Recommendations.',
              'Copy the CODEOWNERS content directly into your repository\'s root or .github/ directory.',
            ],
            tip: 'Aim for most services to land in "stream-aligned" teams. Too many "complicated-subsystem" teams is a signal your architecture is too complex.',
          },
          {
            name: '📚 Runbook Generator',
            steps: [
              'Enter your project name.',
              'Select your CI/CD tool (GitHub Actions, GitLab CI, Jenkins, CircleCI, Azure DevOps, Bitbucket).',
              'Select your Git workflow (GitHub Flow, Gitflow, Trunk-Based Development).',
              'Optionally enter service names and paste your docker-compose.yml for richer output.',
              'Click Generate — 5 runbooks are produced: Onboarding Guide, Deploy Runbook, Rollback Runbook, Scaling Runbook, and Incident Runbook.',
              'Switch between tabs and copy each runbook as Markdown.',
            ],
            tip: 'Add the generated runbooks to a /docs/runbooks directory in your repo and link them from your README. New team members will thank you.',
          },
        ].map(tool => (
          <div key={tool.name} className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-3">{tool.name}</h3>
            <ol className="list-decimal list-inside space-y-1 text-sm text-slate-600 dark:text-slate-300 mb-3">
              {tool.steps.map((s, i) => <li key={i}>{s}</li>)}
            </ol>
            <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-700 rounded-lg px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
              💡 <strong>Tip:</strong> {tool.tip}
            </div>
          </div>
        ))}
      </div>
    ),
  },
  {
    id: 'faq',
    icon: '❓',
    title: 'FAQ',
    content: (
      <div className="space-y-4">
        {[
          {
            q: 'Does this send my data to any external service?',
            a: 'No. All analysis runs entirely on your local machine. The frontend calls the backend API running in the same Docker Compose stack. Nothing is sent to external servers.',
          },
          {
            q: 'Do I need a cloud account to use the tools?',
            a: 'No. All pricing data and analysis are rule-based using curated local datasets. You do not need AWS, Azure, or GCP credentials.',
          },
          {
            q: 'How accurate are the cost estimates?',
            a: 'Costs are approximate estimates based on public pricing pages at time of writing. Always verify final numbers with your cloud provider\'s official pricing calculator before committing to a budget.',
          },
          {
            q: 'Can I use this with Kubernetes manifests instead of docker-compose.yml?',
            a: 'The Compose Analyzer, Migration Readiness, Portability Scorer, and Security Checker are all Compose-based. Kubernetes support is not currently included. The IaC Linter covers Terraform, CloudFormation, and Bicep.',
          },
          {
            q: 'How do I update the CVE database in the Vulnerability Scanner?',
            a: 'The vulnerability data is stored in backend/app/services/vuln_scanner.py. Edit the _KNOWN_VULNS dictionary to add or update entries and rebuild the Docker image.',
          },
          {
            q: 'The app shows a blank page or API errors — what do I do?',
            a: 'Ensure both containers are running: docker-compose ps. Check backend logs: docker-compose logs backend. The frontend proxies /api/* to the backend — if the backend container is unhealthy, all tool calls will fail.',
          },
          {
            q: 'Can I run the backend and frontend separately without Docker?',
            a: 'Yes. Run the backend with: cd backend && uvicorn main:app --reload --port 8000. Run the frontend with: cd frontend && npm run dev. The Vite dev server proxies /api/* to localhost:8000 automatically.',
          },
        ].map(({ q, a }) => (
          <div key={q} className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-4">
            <p className="font-semibold text-slate-800 dark:text-slate-100 text-sm mb-1">{q}</p>
            <p className="text-sm text-slate-600 dark:text-slate-300">{a}</p>
          </div>
        ))}
      </div>
    ),
  },
]

export default function HelpPage() {
  const [active, setActive] = useState('getting-started')
  const section = SECTIONS.find(s => s.id === active)

  return (
    <div className="max-w-5xl mx-auto">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100">Help & Tutorial</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Step-by-step guides for every tool in Cloud Service Analyser.
        </p>
      </div>

      <div className="flex gap-6">
        {/* Section nav */}
        <div className="w-44 shrink-0 space-y-1">
          {SECTIONS.map(s => (
            <button
              key={s.id}
              onClick={() => setActive(s.id)}
              className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors flex items-center gap-2 ${
                active === s.id
                  ? 'bg-indigo-600 text-white font-medium'
                  : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700'
              }`}
            >
              <span>{s.icon}</span>
              <span>{s.title}</span>
            </button>
          ))}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="bg-slate-50 dark:bg-slate-900/50 rounded-2xl border border-slate-200 dark:border-slate-700 p-6">
            <h2 className="text-lg font-bold text-slate-800 dark:text-slate-100 mb-4 flex items-center gap-2">
              <span>{section.icon}</span>
              <span>{section.title}</span>
            </h2>
            {section.content}
          </div>
        </div>
      </div>
    </div>
  )
}
