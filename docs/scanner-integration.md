# Scanner Integration

The **full** pipeline variants implement a three-tier scanning strategy that covers the three main classes of vulnerability: code quality/security issues in your source, known CVEs in your dependencies, and vulnerabilities in your built container image.

---

## The three tiers

```
Tier 1 — SAST          Tier 2 — SCA           Tier 3 — Container
────────────────────   ────────────────────   ────────────────────
Source code analysis   Dependency CVE check   Image layer scan

java-gradle: Sonar     java-gradle: Grype     All profiles: Trivy
go:          golangci  go:          govulncheck
node:        Semgrep   node:        npm audit
static-site: Semgrep   static-site: npm audit (no container)
```

Each tier runs at the right point in the pipeline so that expensive operations (building an image) only happen after cheaper scans (source analysis) have passed.

---

## Tier 1: SAST — Static Application Security Testing

SAST tools analyse source code without executing it. They find insecure patterns, misconfigurations, and code quality issues early, before any build.

### SonarQube (java-gradle)

SonarQube provides SAST for Java and integrates with a quality gate that can block promotion based on your org's policy (coverage thresholds, bug counts, security hotspots).

**Pipeline integration:**
- The `sonar-scan` job runs `./gradlew sonarqube` using the Gradle SonarQube plugin
- Analysis results are pushed to your SonarQube server
- The `scan-gate` job queries the quality gate status via the Sonar API and fails if the gate is not `OK`

**Prerequisites:**
```groovy
// build.gradle
plugins {
    id "org.sonarqube" version "4.4.1.3373"
}
```

**Credentials required:**
```yaml
sonar_host: "http://sonarqube.example.com"
sonar_token: "your-token"
sonar_project_key: "org_app-name"
```

### golangci-lint (go)

golangci-lint aggregates dozens of Go linters (staticcheck, gosec, errcheck, etc.) in a single fast run. It is the de-facto standard for Go SAST.

**Pipeline integration:**
- The `lint` job runs `golangci-lint run` in the `golangci/golangci-lint` container
- Configure linters via a `.golangci.yml` in your repo root

**Tuning:**
```yaml
# defaults.yml
lint_flags: "--timeout=5m --enable=gosec,errcheck"
```

### Semgrep (node, static-site)

Semgrep is a fast, open-source SAST tool with language-aware rules. The `--config=auto` flag selects the best community ruleset for the detected language automatically.

**Pipeline integration:**
- The `sast-scan` job runs `semgrep scan --config=auto --error`
- `--error` causes Semgrep to exit non-zero on any finding, failing the job

**Tuning — use a specific ruleset:**
Change `--config=auto` to a specific ruleset in the template:
```yaml
semgrep scan --config=p/owasp-top-ten --error source-code/
```

---

## Tier 2: SCA — Software Composition Analysis

SCA tools check your declared dependencies against databases of known CVEs (NVD, OSV, GitHub Advisory Database, etc.).

### Grype (java-gradle)

Grype (by Anchore) scans a project directory or a container image for dependency vulnerabilities. For Java/Gradle it detects dependencies from the project structure.

**Pipeline integration:**
- The `sca-scan` job runs `grype dir:source-code --fail-on <severity>`
- Exits non-zero if any finding meets or exceeds the configured severity threshold

**Tuning:**
```yaml
# defaults.yml
sca_fail_severity: "high"   # negligible | low | medium | high | critical
```

### govulncheck (go)

`govulncheck` is the official Go vulnerability scanner maintained by the Go team. It checks the exact code paths your application uses (not just the full module graph), producing fewer false positives than generic scanners.

**Pipeline integration:**
- The `sca-scan` job installs `govulncheck` at runtime and runs `govulncheck ./...`
- Exits non-zero on any vulnerability that affects reachable code

**Note:** `govulncheck` requires internet access at scan time to fetch the vuln DB. Pin a specific version for reproducibility:
```yaml
go install golang.org/x/vuln/cmd/govulncheck@v1.1.0
```

### npm audit (node, static-site)

`npm audit` queries the npm registry's advisory database for CVEs in your `package-lock.json` dependencies.

**Pipeline integration:**
- The `sca-scan` job runs `npm ci && npm audit --audit-level=<level>`
- Exits non-zero if any advisory at or above the threshold is found

**Tuning:**
```yaml
# defaults.yml
npm_audit_level: "high"   # low | moderate | high | critical
```

---

## Tier 3: Container Scan — Trivy

Trivy (by Aqua Security) scans the built OCI image for:
- OS package vulnerabilities (Alpine, Debian, RHEL, etc.)
- Application dependency vulnerabilities (same databases as Tier 2, but in the final image)
- Misconfigurations in the Dockerfile

**Why scan after build?** The image may include packages installed by the base image that are not visible in your source tree. Trivy catches vulnerabilities introduced by the base image layer.

**Pipeline integration:**
- The `container-scan` task runs inside `build-scan-push`, **before** the `put: app-image` step
- It scans the local `image/image.tar` output of the `build-image` task
- If findings match the severity filter, the task exits non-zero — blocking the push

```yaml
trivy image \
  --input image/image.tar \
  --severity CRITICAL,HIGH \
  --exit-code 1 \
  --format table
```

**Tuning:**
```yaml
# defaults.yml
trivy_severity: "CRITICAL,HIGH"   # comma-separated: UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL
trivy_exit_code: "1"              # set to 0 to report only (never fail)
```

**Ignoring known false positives:**
Add a `.trivyignore` file to your repo root:
```
# .trivyignore
CVE-2023-12345   # false positive — not reachable in this image
```

---

## Scan gate

The `scan-gate` (or `notify`) job is the final step in every full pipeline. Its purpose is to be an explicit, auditable record that all three tiers passed before an image (or site) is considered production-ready.

For `java-gradle`, the scan gate additionally queries the SonarQube quality gate API, blocking promotion if the project fails the quality policy. For other profiles it acts as a compliance summary and Slack notification.

---

## Turning off a scan tier

To skip a scan tier in development without changing the template, comment out the job body and remove the `passed` constraint from the next job, or set the exit code to `0` (report-only):

```yaml
# defaults.yml — disable Trivy gate (report only)
trivy_exit_code: "0"

# defaults.yml — lower SCA threshold in dev
sca_fail_severity: "critical"
```

For a permanent change per environment, use a separate `--vars` file:
```bash
python3 render.py go full --vars dev-overrides.yml
```
