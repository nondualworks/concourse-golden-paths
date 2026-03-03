# Concourse Golden Paths

Reusable Concourse CI pipeline templates for platform engineering teams.
Templates are [Jinja2](https://jinja.palletsprojects.com/) files that render
to valid Concourse pipeline YAML.

Each tech profile ships two variants:

| Variant | What it does |
|---------|-------------|
| **minimal** | git-clone → test → build → docker-push |
| **full** | minimal + SAST, SCA scan, container scan (Trivy), compliance gate |

---

## Tech profiles

| Profile | Directory | Language / runtime |
|---------|-----------|-------------------|
| Java / Gradle | `paths/java-gradle/` | JDK 21, Gradle 8 |
| Go | `paths/go/` | Go 1.22+ |
| Node | `paths/node/` | Node 22, npm |
| Static site | `paths/static-site/` | SSG → S3 / CloudFront |

---

## Quick start

### Prerequisites

| Tool | Mac | WSL / Linux |
|------|-----|-------------|
| Docker | [Docker Desktop for Mac](https://docs.docker.com/desktop/install/mac-install/) | [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/) |
| Python 3.9+ | `brew install python` | `sudo apt install python3 python3-pip` |
| fly CLI | `brew install --cask fly` | see [getting-started.md](docs/getting-started.md) |
| direnv _(recommended)_ | `brew install direnv` | `sudo apt install direnv` |

The repo ships a `.envrc` that exports `FLY_TARGET`, `CONCOURSE_URL`, and `BAGGAGECLAIM_DRIVER` with sensible defaults.
Run `direnv allow` once after cloning and those variables are set automatically whenever you enter the directory.
Without direnv the repo works fine — you'll just need `-t local` on manual `fly` commands.

### One command (fresh clone)

```bash
git clone https://github.com/nondualworks/concourse-golden-paths
cd concourse-golden-paths/dev
make bootstrap
```

This starts local Concourse, waits for it to be ready, logs fly in, installs
Python deps, and sets all 8 pipelines. Then open:

**[http://localhost:8080](http://localhost:8080)** — login: `admin` / `admin`

> All pipeline graphs are immediately visible in the UI with stub credentials.
> Jobs won't actually run until you update `dev/credentials.yml` with a real
> git repo and registry — that's expected.

> **WSL + native Docker:** copy `dev/.env.example` → `dev/.env` and set
> `BAGGAGECLAIM_DRIVER=naive` before running bootstrap.
> WSL + Docker Desktop for Windows needs no changes.

### Manual steps

If you want to configure real credentials first:

```bash
cd dev

make concourse-up       # start Concourse via Docker Compose
make concourse-ready    # wait until web is accepting requests
make fly-login          # log fly in (admin / admin)

# From repo root:
pip3 install -r requirements.txt
cp dev/credentials.yml.example dev/credentials.yml
# edit dev/credentials.yml with your git URI, registry, etc.

cd dev
make set-all            # render + validate + set all 8 pipelines
```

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
├── examples/                    # rendered pipeline YAML
├── dev/
│   ├── docker-compose.yml       # local Concourse (Postgres + web + worker)
│   ├── .env.example             # baggageclaim driver override for WSL
│   ├── Makefile                 # all automation targets
│   ├── credentials.yml.example  # variable stubs template
│   └── credentials.yml          # your local values (gitignored — never commit)
└── docs/
    ├── getting-started.md
    ├── scanner-integration.md
    └── customizing.md
```

---

## Templating conventions

- `{{ variable }}` — Jinja2, resolved at render time from `defaults.yml`
- `((variable))` — Concourse, resolved at pipeline set time via `-l credentials.yml`

Use Jinja2 variables for things that differ per tech profile (language version,
build command). Use Concourse variables for deployment-specific values and secrets.

---

## Makefile targets (from `dev/`)

| Target | Description |
|--------|-------------|
| `make bootstrap` | **Full setup in one command** (fresh clone) |
| `make concourse-up` | Start local Concourse via Docker Compose |
| `make concourse-ready` | Wait until Concourse is accepting requests |
| `make concourse-down` | Stop Concourse (data preserved) |
| `make fly-login` | Log fly into local Concourse |
| `make pipeline PATH_NAME=… VARIANT=…` | Render + validate + set one pipeline |
| `make watch PATH_NAME=… VARIANT=…` | Re-render on file change (requires fswatch) |
| `make validate-all` | Render and validate every template |
| `make set-all` | Set all 8 pipelines in local Concourse |
| `make clean` | Destroy all golden path pipelines |

---

## License

Apache 2.0 — see [LICENSE](LICENSE).
