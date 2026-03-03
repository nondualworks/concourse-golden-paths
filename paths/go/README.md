# go

Concourse pipeline templates for Go applications.

---

## When to use

- Your app is a Go module (go.mod present)
- You push a container image to a Docker-compatible registry
- Your team uses golangci-lint + govulncheck for compliance (full variant)

---

## Variants

### minimal

```
unit-test  →  build-and-push
```

| Step | Tool | What happens |
|------|------|-------------|
| `unit-test` | `golang:1.22-alpine` | `go test -race ./...` |
| `go-build` | `golang:1.22-alpine` | `CGO_ENABLED=0 go build -o app .` |
| `build-image` | `concourse/oci-build-task` | Builds OCI image from Dockerfile |
| `push` | `registry-image` resource | Pushes image to registry |

### full

```
unit-test  ──►  lint ──────┐
           └──►  sca-scan ─┴──►  build-scan-push  ──►  scan-gate
```

| Job | Tool | What happens |
|-----|------|-------------|
| `unit-test` | `golang:1.22-alpine` | `go test -race ./...` |
| `lint` | `golangci/golangci-lint` | Static analysis with golangci-lint |
| `sca-scan` | `govulncheck` | Checks Go module deps for known CVEs |
| `go-build` | `golang:1.22-alpine` | Compile binary (CGO_ENABLED=0) |
| `build-image` | `concourse/oci-build-task` | Builds OCI image |
| `container-scan` | Trivy | Scans local image.tar, fails on CRITICAL/HIGH |
| `push` | `registry-image` resource | Pushed only if Trivy passed |
| `scan-gate` | alpine + curlimages/curl | Compliance summary + Slack notification |

---

## Template variables (`defaults.yml`)

| Variable | Default | Description |
|----------|---------|-------------|
| `go_version` | `1.22` | Go version for build and test images |
| `test_command` | `go test -race ./...` | Unit test command |
| `build_command` | `go build -o app .` | Binary build command |
| `dockerfile_context` | `.` | Dockerfile directory, relative to repo root |
| `lint_flags` | `--timeout=5m` | Extra flags passed to golangci-lint |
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
python3 render.py go minimal
python3 render.py go full
cd dev && make pipeline PATH_NAME=go VARIANT=minimal
cd dev && make pipeline PATH_NAME=go VARIANT=full
```
