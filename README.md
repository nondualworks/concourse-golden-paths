# Concourse Golden Paths

Reusable Concourse CI pipeline templates for platform engineering teams.
Templates are [Jinja2](https://jinja.palletsprojects.com/) files that render
to valid Concourse pipeline YAML.

Each tech profile ships two variants:

| Variant | What it does |
|---------|-------------|
| **minimal** | git-clone → test → build → docker-push |
| **full** | minimal + SonarQube SAST, SCA scan, container scan (Trivy), compliance gate |

---

## Tech profiles

| Profile | Directory | Language / runtime |
|---------|-----------|-------------------|
| Java / Gradle | `paths/java-gradle/` | JDK 21, Gradle 8 |
| Go | `paths/go/` | Go 1.22+ |
| Node | `paths/node/` | Node 22, npm |
| Static site | `paths/static-site/` | SSG → S3 / Cloudflare Pages |

---

## Quick start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) (for local Concourse)
- Python 3.9+ with `pip3 install -r requirements.txt`
- `fly` CLI — `brew install --cask fly` (Mac) or download from your Concourse instance

### 1. Start local Concourse

```bash
cd dev
make concourse-up      # starts Postgres + Concourse on localhost:8080
make fly-login         # log fly in (admin / admin)
```

> **WSL users:** if the worker fails to start, copy `dev/.env.example` to `dev/.env` and set `BAGGAGECLAIM_DRIVER=naive` before running `concourse-up`.

### 2. Configure credentials

```bash
cp dev/credentials.yml.example dev/credentials.yml
# edit dev/credentials.yml with your git URI, registry, etc.
```

### 3. Render and set a pipeline

```bash
# From repo root
pip3 install -r requirements.txt

python3 render.py java-gradle minimal
# → writes examples/java-gradle-minimal.yml

cd dev
make pipeline PATH_NAME=java-gradle VARIANT=minimal
```

Open [http://localhost:8080](http://localhost:8080) to see the pipeline.

See [docs/getting-started.md](docs/getting-started.md) for the full walkthrough.

---

## Repository layout

```
.
├── render.py                    # Jinja2 renderer
├── requirements.txt
├── paths/
│   ├── java-gradle/
│   │   ├── defaults.yml         # template variables
│   │   ├── pipeline-minimal.yml.j2
│   │   ├── pipeline-full.yml.j2
│   │   └── README.md
│   ├── go/
│   ├── node/
│   └── static-site/
├── examples/                    # rendered output (gitignored by default)
├── dev/
│   ├── docker-compose.yml       # local Concourse (Postgres + web + worker)
│   ├── .env.example             # baggageclaim driver override for WSL
│   ├── Makefile                 # automation targets
│   ├── credentials.yml.example  # credential stubs template
│   └── credentials.yml          # your local values (gitignored — never commit)
└── docs/
    ├── getting-started.md
    ├── scanner-integration.md
    └── customizing.md
```

---

## Templating conventions

- `{{ variable }}` — Jinja2 variable, resolved at render time from `defaults.yml`
- `((variable))` — Concourse variable, resolved at pipeline set time via `-l credentials.yml`

Use Jinja2 variables for things that differ per tech profile (Java version, build
command). Use Concourse variables for things that differ per deployment (registry
URL, secrets, git URIs).

---

## Makefile targets (from `dev/`)

| Target | Description |
|--------|-------------|
| `make concourse-up` | Start local Concourse via Docker Compose |
| `make concourse-down` | Stop local Concourse (data preserved) |
| `make fly-login` | Log fly into local Concourse |
| `make pipeline PATH_NAME=… VARIANT=…` | Render + validate + set one pipeline |
| `make watch PATH_NAME=… VARIANT=…` | Re-render on file change (requires fswatch) |
| `make validate-all` | Render and validate every template |
| `make set-all` | Set all pipelines in local Concourse |
| `make clean` | Destroy all golden path pipelines |

---

## License

Apache 2.0 — see [LICENSE](LICENSE).
