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

```bash
pip install -r requirements.txt   # jinja2, pyyaml
brew install flyctl               # or download from Concourse releases
```

### Render a pipeline

```bash
python3 render.py java-gradle minimal
# → writes examples/java-gradle-minimal.yml
```

### Validate with fly

```bash
fly -t local validate-pipeline -c examples/java-gradle-minimal.yml
```

### Set pipeline in local Concourse

```bash
cp dev/credentials.yml.example dev/credentials.yml  # first time only
# edit dev/credentials.yml with your values

cd dev
make pipeline PATH_NAME=java-gradle VARIANT=minimal
```

Then open [http://localhost:8080](http://localhost:8080) to see the pipeline.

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
│   ├── Makefile                 # automation targets
│   └── credentials.yml          # local stubs (gitignored — never commit)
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
| `make pipeline PATH_NAME=… VARIANT=…` | Render + validate + set one pipeline |
| `make watch PATH_NAME=… VARIANT=…` | Re-render on file change (requires fswatch) |
| `make validate-all` | Render and validate every template |
| `make set-all` | Set all pipelines in local Concourse |
| `make clean` | Destroy all golden path pipelines |

---

## License

Apache 2.0 — see [LICENSE](LICENSE).
