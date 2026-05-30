I built something over the last few weeks that I kept wishing existed every time I had to make a cloud architecture decision from scratch.

It's called **Cloud Service Analyser** and it's fully open source — runs on your laptop with a single command, no account needed.

---

Here's the honest backstory.

I've had the same conversation too many times. A new project kicks off, someone asks "which cloud should we use?" and suddenly you're 3 hours deep into pricing calculators, 8 browser tabs open, trying to compare apples to oranges across AWS, Azure, and GCP — while someone else in the room has already made up their mind anyway.

The frustrating part isn't that the information doesn't exist. It's that pulling it all together into something a team can actually look at and discuss takes way too long. And most of that work lives in someone's head or a spreadsheet that goes stale in a week.

So I just... built the thing.

---

**What it does:**

Drop in your `docker-compose.yml` and it maps every service — Postgres, Redis, Kafka, Elasticsearch, whatever you have — to its managed equivalent across **7 providers** (AWS, Azure, GCP, DigitalOcean, Oracle Cloud, IBM Cloud, Linode) with real pricing, not made-up estimates.

It also tells you what you're missing. No secrets manager? No monitoring? Flagged. With suggestions.

The second mode is what I'm more proud of honestly. You fill in your actual non-functional requirements — availability SLA, expected traffic, compliance needs (HIPAA, GDPR, SOC2 etc.), team size, monthly budget — and it scores all 7 providers against your specific situation. Not generic rankings. Your situation.

Then it spits out ready-to-use Terraform, CI/CD pipelines, Kubernetes manifests, and a setup script for whichever provider you pick.

---

**The numbers that surprised me when I ran it:**

For a typical microservices stack (Postgres + Redis + RabbitMQ + K8s):
- Linode: ~$161/mo
- DigitalOcean: ~$276/mo  
- GCP: ~$282/mo
- AWS: ~$290/mo

That gap matters a lot more at the start of a project than at the end.

---

The thing I keep saying is — the tradeoffs were always there. Architects with 10+ years of experience carry this knowledge in their heads. What this tool does is just make it available to everyone on the team, at the start of the conversation, not after two weeks of research.

One command to run it locally:

```
docker compose up --build
```

Then open `http://localhost` — that's it.

🔗 https://github.com/kudeepakh-cell/Cloud-Service-Analyser

If you've ever had to justify a cloud choice to a team or a client, I'd genuinely love to hear what you think. Still a lot more I want to add to this.

---

#CloudArchitecture #AWS #Azure #GCP #DevOps #OpenSource #Docker #Kubernetes #CloudCost #SoftwareArchitecture #FinOps #BuildInPublic

---
---

# ✦ Updated Post — v2 (All Features)

---

I shipped a big update to **Cloud Service Analyser** — the open-source tool that maps your `docker-compose.yml` to managed cloud services across 7 providers in seconds.

Here's everything that's new, and why each piece matters.

---

**🔍 What the tool already did:**

▸ Upload `docker-compose.yml` → instant mapping to managed equivalents on AWS, Azure, GCP, DigitalOcean, Oracle, IBM, and Linode
▸ Side-by-side cost comparison (min / typical / max) per provider
▸ Gap analysis — flags missing services: secrets manager, monitoring, CDN, WAF, load balancer
▸ NFR Advisor — 35-question wizard covering SLA, traffic, budget, compliance, team size
▸ Auto-generated Terraform, CI/CD pipelines, Kubernetes manifests, and setup scripts
▸ Consolidated view across all providers and services in one table

---

**✨ What's new in this update:**

**1 — Input validation on NFR data**
The backend now validates every NFR field before scoring. Availability SLA must be one of 99 / 99.9 / 99.99 / 99.999. Latency, throughput, concurrency, storage — all range-checked. Compliance certs validated against a known list. No more silent bad inputs producing nonsense recommendations.

**2 — Rate limiting**
All three API endpoints are now rate-limited (30 req/min for analysis, 15 req/min for script generation) using `slowapi`. Keeps the open deployment safe without auth complexity.

**3 — Service version awareness**
The analyser now reads the image tag from your compose file. `postgres:15`, `redis:7.2`, `elasticsearch:8.11` — the version badge shows up on each service card. Version pinning matters for managed service compatibility and this makes it visible.

> 📸 *[Screenshot: Service card showing postgres:15 with version badge and resource limits]*

**4 — Resource sizing hints**
If your compose file has `deploy.resources.limits` set, those CPU and memory limits are now extracted and shown on each service card. Useful when you're trying to right-size managed service tiers.

**5 — Dark mode**
Because every tool should have dark mode. Persisted to `localStorage`, toggled from the header. Built with Tailwind's `class` strategy so it's reliable and composable.

> 📸 *[Screenshot: Header with dark mode toggle, app in dark theme]*

**6 — Analysis history**
Your last 10 compose analyses are saved to `localStorage`. Click any entry to instantly restore the full result view — no re-upload needed. Useful when you're comparing multiple compose files in the same session.

> 📸 *[Screenshot: History panel showing past analyses with restore/remove buttons]*

**7 — NFR quick-start presets**
Added 4 one-click presets that pre-fill the entire NFR form:
- 🏥 HIPAA SaaS Startup — high compliance, moderate traffic, small team
- 🛒 High-Traffic E-Commerce — PCI-DSS, 50K concurrent users, auto-scaling
- 🤖 ML / AI Platform — GPU workloads, large storage, minimal compliance
- 🚀 Lean Startup MVP — serverless, sub-$200/mo budget, 3-person team

Pick a preset, tweak what doesn't fit, run analysis. Cuts setup time from 5 minutes to 30 seconds.

> 📸 *[Screenshot: NFR Advisor page showing 4 preset buttons above the wizard steps]*

**8 — Score breakdown tooltips**
Hover over any score bar in the provider comparison table and a tooltip explains *why* that provider scored that way on reliability, cost fit, compliance, or scalability. Not just a number — an actual explanation in plain English.

> 📸 *[Screenshot: Provider table with tooltip open on a reliability score bar]*

**9 — Download all scripts as ZIP**
Previously you could download scripts one file at a time. Now there's a single "⬇ Download ZIP" button that hits a `/api/scripts/zip` endpoint — the backend generates all files and streams them back as a zip archive. One click, all your Terraform + CI/CD + K8s files, ready to commit.

> 📸 *[Screenshot: ScriptViewer with "Download ZIP" button highlighted in the header bar]*

**10 — Export analysis as CSV**
Added an "⬇ Export CSV" button to the analysis results view. The CSV includes every detected service, its type, image, version tag, and min/typical cost per provider — 7 providers × 2 columns = 14 cost columns per service. Paste it into a spreadsheet, share it with finance, done.

> 📸 *[Screenshot: Analysis results header showing the green "Export CSV" button]*

---

**How to run it:**

```bash
git clone https://github.com/kudeepakh-cell/Cloud-Service-Analyser.git
cd Cloud-Service-Analyser
docker compose up --build
```

Open `http://localhost` — no config, no account, no API keys.

🔗 https://github.com/kudeepakh-cell/Cloud-Service-Analyser

---

If you work on cloud infrastructure, platform engineering, or you're the person who gets asked "which cloud should we use?" — this tool is for you. Star it, fork it, raise an issue, or just run it and tell me what's wrong.

---

#CloudArchitecture #OpenSource #DevOps #AWS #Azure #GCP #Kubernetes #Terraform #FinOps #BuildInPublic #SideProject #CloudCost #NFR #SoftwareEngineering #BackendDevelopment #ReactJS #FastAPI #Docker