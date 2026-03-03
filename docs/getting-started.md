# Getting Started

This guide walks you through spinning up a local Concourse instance and deploying your first golden path pipeline.

---

## Part 1: Local Concourse via Docker

The repo ships a `docker-compose.yml` in `dev/` that runs a single-node Concourse (web + worker + Postgres) on `localhost:8080`.

### Prerequisites

| Tool | Mac | WSL / Linux |
|------|-----|-------------|
| Docker | [Docker Desktop for Mac](https://docs.docker.com/desktop/install/mac-install/) | [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/) (recommended) or [Docker Engine in WSL](https://docs.docker.com/engine/install/ubuntu/) |
| fly CLI | `brew install --cask fly` | Download from `http://localhost:8080/api/v1/cli?arch=amd64&platform=linux` once Concourse is running |

### Mac

```bash
cd dev

# Start Concourse (Postgres + web + worker)
make concourse-up

# Wait ~30 seconds for the worker to register, then log in
make fly-login

# Verify the worker is connected
fly -t local workers
```

### WSL

#### WSL2 + Docker Desktop for Windows (recommended)

Docker Desktop exposes the Docker socket to WSL2 automatically. The setup is identical to Mac:

```bash
cd dev
make concourse-up
make fly-login
fly -t local workers
```

#### WSL2 + native Docker installed inside the distro

The Linux kernel in WSL2 does not support the `overlay` filesystem driver that Concourse's worker uses by default. Switch to the `naive` driver first:

```bash
# In your WSL terminal
cd dev
cp .env.example .env
# Edit .env and uncomment:  BAGGAGECLAIM_DRIVER=naive

make concourse-up
make fly-login
fly -t local workers
```

> **WSL1 is not supported.** Concourse's worker requires container primitives available only in WSL2.

### Verify it's running

Open [http://localhost:8080](http://localhost:8080) in your browser — you should see the Concourse UI.

```
Username: admin
Password: admin
```

To stop Concourse (database is preserved):

```bash
make concourse-down
```

To wipe everything and start fresh:

```bash
docker compose down -v
```

---

## Part 2: Render and deploy a pipeline

### Additional prerequisites

| Tool | Purpose | Install |
|------|---------|---------|
| Python 3.9+ | Runs the renderer | `brew install python` / `sudo apt install python3` |
| jinja2, pyyaml | Renderer dependencies | `pip3 install -r requirements.txt` (from repo root) |

```bash
# From the repo root
pip3 install -r requirements.txt
```

### Step 1: Choose a tech profile and variant

| Profile | When to use |
|---------|------------|
| `java-gradle` | JVM app built with Gradle |
| `go` | Go module |
| `node` | Node.js app with npm |
| `static-site` | SSG → S3 + optional CloudFront |

Each profile has two variants:

- **minimal** — fast CI loop: test → build → push
- **full** — compliance pipeline with SAST, SCA, container scan, and a quality gate

Start with **minimal** to get a working pipeline quickly. Adopt **full** when you need compliance gates.

---

### Step 2: Configure your credentials

```bash
cp dev/credentials.yml.example dev/credentials.yml
# Edit dev/credentials.yml with your values
```

The minimum fields for any containerised profile (java-gradle, go, node):

```yaml
git_uri: "https://github.com/your-org/your-app.git"
git_branch: "main"
registry: "registry.example.com"
registry_repo: "your-org/your-app"
registry_username: "ci-bot"
registry_password: "your-token"
```

For `static-site`, replace registry fields with:

```yaml
aws_access_key_id: "AKIA..."
aws_secret_access_key: "..."
aws_region: "us-east-1"
s3_bucket: "your-bucket-name"
cloudfront_distribution_id: ""   # leave empty to skip CDN invalidation
```

Additional fields required by the **full** variant:

```yaml
# SonarQube (java-gradle/full only)
sonar_host: "http://sonarqube.example.com"
sonar_token: "your-token"
sonar_project_key: "org_app-name"

# Notifications
slack_webhook: "https://hooks.slack.com/services/..."
slack_channel: "#platform-ci"
service_name: "your-app"
```

> `dev/credentials.yml` is gitignored. Never commit it.

---

### Step 3: Render the pipeline

```bash
# From the repo root
python3 render.py <profile> <variant>

# Examples
python3 render.py java-gradle minimal
python3 render.py go full
python3 render.py static-site minimal
```

The rendered YAML is written to `examples/<profile>-<variant>.yml`.

To override template variables without editing `defaults.yml`:

```bash
python3 render.py java-gradle minimal --vars my-overrides.yml
```

---

### Step 4: Validate the pipeline

```bash
fly -t local validate-pipeline -c examples/java-gradle-minimal.yml
# → looks good
```

---

### Step 5: Set the pipeline

```bash
# Recommended — renders, validates, sets, and unpauses in one step
cd dev
make pipeline PATH_NAME=java-gradle VARIANT=minimal
```

Open [http://localhost:8080](http://localhost:8080) and verify the pipeline graph looks correct.

---

### Step 6: Iterate with the file watcher

```bash
# Requires fswatch (Mac: brew install fswatch, Linux: apt install fswatch)
cd dev
make watch PATH_NAME=java-gradle VARIANT=minimal
```

Edit a `.yml.j2` or `defaults.yml` file, save, and the watcher re-renders and validates automatically.

---

## Makefile reference

Run these from the `dev/` directory.

```bash
# Local Concourse
make concourse-up                               # start Docker Compose stack
make concourse-down                             # stop (data preserved)
make concourse-logs                             # tail logs
make fly-login                                  # log fly into local Concourse

# Pipelines
make pipeline PATH_NAME=go VARIANT=full         # render + validate + set one pipeline
make validate-all                               # validate every template
make set-all                                    # set all pipelines in local Concourse
make clean                                      # destroy all golden path pipelines
```

---

## Next steps

- Read [customizing.md](customizing.md) to adapt a template for your org
- Read [scanner-integration.md](scanner-integration.md) to understand the three-tier scanning strategy
- Browse `paths/<profile>/README.md` for per-profile variable references
