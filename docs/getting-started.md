# Getting Started

---

## Zero to golden paths (one command)

If you just want to see all the pipelines running in your browser:

```bash
# Prerequisites: Docker + Python 3.9+ + fly CLI (see below)

git clone https://github.com/nondualworks/concourse-golden-paths
cd concourse-golden-paths/dev

make bootstrap
```

`make bootstrap` does everything in order:

1. Starts local Concourse via Docker Compose
2. Waits until Concourse is ready (polls the API — no guessing)
3. Logs `fly` in as `admin`
4. Installs Python dependencies (`jinja2`, `pyyaml`)
5. Auto-creates `dev/credentials.yml` from the stub example
6. Renders, validates, and sets all 8 pipelines

Then open **[http://localhost:8080](http://localhost:8080)** (admin / admin).

> **Pipeline graphs are visible immediately with stub credentials.**
> Jobs won't actually run until you update `dev/credentials.yml` with a real
> git repo, registry, etc. That's expected — the graphs ARE the golden paths view.

> **WSL + native Docker:** before running bootstrap, do:
> ```bash
> cp .env.example .env
> # edit .env and set:  BAGGAGECLAIM_DRIVER=naive
> ```
> WSL + Docker Desktop for Windows needs no changes.

---

## Part 1: Local Concourse via Docker

If you prefer to set things up step by step, or want to understand what bootstrap does:

### Prerequisites

| Tool | Mac | WSL / Linux |
|------|-----|-------------|
| Docker | [Docker Desktop for Mac](https://docs.docker.com/desktop/install/mac-install/) | [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/) (recommended) or [Docker Engine in WSL](https://docs.docker.com/engine/install/ubuntu/) |
| fly CLI | `brew install --cask fly` | Download from `http://localhost:8080/api/v1/cli?arch=amd64&platform=linux` once Concourse is running, or from the [Concourse releases page](https://github.com/concourse/concourse/releases) |
| Python 3.9+ | `brew install python` | `sudo apt install python3 python3-pip` |

### Mac

```bash
cd dev

# 1. Start Concourse (Postgres + web + worker)
make concourse-up

# 2. Wait until the web process is accepting requests
make concourse-ready

# 3. Log fly in
make fly-login

# 4. Verify the worker is connected
fly -t local workers
```

### WSL

#### WSL2 + Docker Desktop for Windows (recommended)

Docker Desktop exposes the Docker daemon to WSL2 automatically. The setup is identical to Mac:

```bash
cd dev
make concourse-up
make concourse-ready
make fly-login
fly -t local workers
```

#### WSL2 + native Docker installed inside the distro

The Linux kernel in WSL2 does not support the `overlay` filesystem driver that Concourse's worker uses by default. Set the `naive` driver before starting:

```bash
cd dev
cp .env.example .env
# open .env and uncomment:  BAGGAGECLAIM_DRIVER=naive

make concourse-up
make concourse-ready
make fly-login
fly -t local workers
```

> **WSL1 is not supported.** Concourse's worker requires container primitives only available in WSL2.

### Verify it's running

Open [http://localhost:8080](http://localhost:8080) — you should see the Concourse login page.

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

## Part 2: Configure, render, and deploy pipelines

> **Prerequisite:** complete Part 1 and run `make fly-login` before this section.

### Step 1: Install Python dependencies

```bash
# From the repo root
pip3 install -r requirements.txt
```

### Step 2: Configure your credentials

```bash
cp dev/credentials.yml.example dev/credentials.yml
# Edit dev/credentials.yml — or keep the stubs for a local demo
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

# Notifications (all full variants)
slack_webhook: "https://hooks.slack.com/services/..."
slack_channel: "#platform-ci"
service_name: "your-app"
```

> `dev/credentials.yml` is gitignored. Never commit it.

### Step 3: Choose a tech profile and variant

| Profile | When to use |
|---------|------------|
| `java-gradle` | JVM app built with Gradle |
| `go` | Go module |
| `node` | Node.js app with npm |
| `static-site` | SSG → S3 + optional CloudFront |

Each profile has two variants:

- **minimal** — fast CI loop: test → build → push
- **full** — compliance pipeline: SAST + SCA + container scan + quality gate

Start with **minimal** first. Adopt **full** when you need compliance gates.

### Step 4: Render the pipeline

```bash
# From the repo root
python3 render.py <profile> <variant>

# Examples
python3 render.py java-gradle minimal
python3 render.py go full
python3 render.py static-site minimal
```

Output is written to `examples/<profile>-<variant>.yml`.

To override template variables without editing `defaults.yml`:

```bash
python3 render.py java-gradle minimal --vars my-overrides.yml
```

### Step 5: Validate the pipeline

```bash
fly -t local validate-pipeline -c examples/java-gradle-minimal.yml
# → looks good
```

### Step 6: Set the pipeline

```bash
# Recommended — renders, validates, sets, and unpauses in one step
cd dev
make pipeline PATH_NAME=java-gradle VARIANT=minimal
```

Open [http://localhost:8080](http://localhost:8080) and verify the pipeline graph looks correct.

### Step 7: Iterate with the file watcher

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
# Bootstrap (fresh clone)
make bootstrap                              # full setup in one command

# Local Concourse
make concourse-up                           # start Docker Compose stack
make concourse-ready                        # wait until Concourse is up
make concourse-down                         # stop (data preserved)
make concourse-logs                         # tail logs
make fly-login                              # log fly into local Concourse

# Pipelines
make pipeline PATH_NAME=go VARIANT=full     # render + validate + set one pipeline
make validate-all                           # validate every template
make set-all                                # set all 8 pipelines
make clean                                  # destroy all golden path pipelines
```

---

## Next steps

- Read [customizing.md](customizing.md) to adapt a template for your org
- Read [scanner-integration.md](scanner-integration.md) to understand the three-tier scanning strategy
- Browse `paths/<profile>/README.md` for per-profile variable references
