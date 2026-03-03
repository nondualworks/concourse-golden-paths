# node

Concourse pipeline templates for Node.js applications.

---

## When to use

- Your app is a Node.js project with a `package.json`
- You push a container image to a Docker-compatible registry
- Your team uses Semgrep + npm audit + Trivy for compliance (full variant)

---

## Variants

### minimal

```
unit-test  →  build-and-push
```

| Step | Tool | What happens |
|------|------|-------------|
| `unit-test` | `node:22-alpine` | `npm ci && npm test` |
| `npm-build` | `node:22-alpine` | `npm ci && npm run build` |
| `build-image` | `concourse/oci-build-task` | Builds OCI image from Dockerfile |
| `push` | `registry-image` resource | Pushes image to registry |

### full

```
unit-test  ──►  sast-scan ─┐
           └──►  sca-scan  ─┴──►  build-scan-push  ──►  scan-gate
```

| Job | Tool | What happens |
|-----|------|-------------|
| `unit-test` | `node:22-alpine` | `npm ci && npm test` |
| `sast-scan` | Semgrep | SAST with auto ruleset, fails on findings |
| `sca-scan` | `npm audit` | Fails on HIGH+ severity dependency CVEs |
| `npm-build` | `node:22-alpine` | `npm ci && npm run build` |
| `build-image` | `concourse/oci-build-task` | Builds OCI image |
| `container-scan` | Trivy | Scans local image.tar, fails on CRITICAL/HIGH |
| `push` | `registry-image` resource | Pushed only if Trivy passed |
| `scan-gate` | alpine + curlimages/curl | Compliance summary + Slack notification |

---

## Template variables (`defaults.yml`)

| Variable | Default | Description |
|----------|---------|-------------|
| `node_version` | `22` | Node version for build and test images |
| `install_command` | `npm ci` | Dependency install command |
| `test_command` | `npm test` | Unit test command |
| `build_command` | `npm run build` | Application build command |
| `dockerfile_context` | `.` | Dockerfile directory, relative to repo root |
| `npm_audit_level` | `high` | Minimum severity to fail npm audit |
| `trivy_severity` | `CRITICAL,HIGH` | Trivy severity levels that fail the scan |
| `trivy_exit_code` | `1` | `1` = fail pipeline on findings |
| `sca_fail_severity` | `high` | Minimum CVE severity to fail sca-scan |

---

## Concourse variables (credentials)

| Variable | Used in | Description |
|----------|---------|-------------|
| `((git_uri))` | both | Git repository URI |
| `((git_branch))` | both | Branch to track |
| `((registry))` | both | Container registry hostname |
| `((registry_repo))` | both | Image repository path |
| `((registry_username))` | both | Registry push credentials |
| `((registry_password))` | both | Registry push credentials |
| `((slack_webhook))` | full | Slack incoming webhook URL |
| `((slack_channel))` | full | Slack channel for notifications |
| `((service_name))` | full | Human-readable service name |

---

## Render and deploy

```bash
python3 render.py node minimal
python3 render.py node full
cd dev && make pipeline PATH_NAME=node VARIANT=minimal
cd dev && make pipeline PATH_NAME=node VARIANT=full
```
