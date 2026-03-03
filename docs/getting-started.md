# Getting Started

This guide walks you through rendering your first pipeline and deploying it to Concourse.

---

## Prerequisites

### Tools

| Tool | Purpose | Install |
|------|---------|---------|
| Python 3.9+ | Runs the renderer | `brew install python` |
| jinja2, pyyaml | Renderer dependencies | `pip3 install -r requirements.txt` |
| fly | Concourse CLI | Download from your Concourse instance or `brew install --cask fly` |

```bash
# From the repo root
pip3 install -r requirements.txt
fly --version
```

### A running Concourse instance

The examples below assume a local Concourse reachable at `http://localhost:8080` with fly target `local`.

```bash
# Log in (one-time setup)
fly -t local login -c http://localhost:8080 -u admin -p admin

# Verify the connection
fly -t local workers
```

---

## Step 1: Choose a tech profile and variant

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

## Step 2: Configure your credentials

Copy the example credentials file and fill in your values:

```bash
cp dev/credentials.yml.example dev/credentials.yml   # if this is your first time
# or just edit dev/credentials.yml directly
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

## Step 3: Render the pipeline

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

To write to a custom output path:

```bash
python3 render.py java-gradle minimal --output /tmp/my-pipeline.yml
```

---

## Step 4: Validate the pipeline

```bash
fly -t local validate-pipeline -c examples/java-gradle-minimal.yml
# → looks good
```

This checks the YAML structure against Concourse's schema without making any network calls.

---

## Step 5: Set the pipeline

```bash
# Using the Makefile (recommended — renders, validates, sets, and unpauses in one step)
cd dev
make pipeline PATH_NAME=java-gradle VARIANT=minimal

# Or manually
fly -t local set-pipeline \
  -p java-gradle-minimal \
  -c examples/java-gradle-minimal.yml \
  -l dev/credentials.yml \
  --non-interactive

fly -t local unpause-pipeline -p java-gradle-minimal
```

Open `http://localhost:8080` and verify the pipeline graph looks correct.

---

## Step 6: Iterate with the file watcher

While developing a template, use the file watcher to re-render and re-validate on every save:

```bash
# Requires fswatch: brew install fswatch
cd dev
make watch PATH_NAME=java-gradle VARIANT=minimal
```

Edit your `.yml.j2` or `defaults.yml` file, save, and the watcher re-renders and validates automatically. Run `make pipeline` manually to push changes to Concourse.

---

## Useful Makefile targets

Run these from the `dev/` directory.

```bash
# Set one pipeline
make pipeline PATH_NAME=go VARIANT=full

# Validate all templates (does not set pipelines)
make validate-all

# Set every pipeline in local Concourse
make set-all

# Destroy all golden path pipelines
make clean
```

---

## Next steps

- Read [customizing.md](customizing.md) to adapt a template for your org
- Read [scanner-integration.md](scanner-integration.md) to understand the three-tier scanning strategy
- Browse `paths/<profile>/README.md` for per-profile variable references
