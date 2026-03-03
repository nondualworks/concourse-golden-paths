# java-gradle

Concourse pipeline templates for Java applications built with Gradle.

---

## When to use

- Your app is a Spring Boot (or any JVM) project built with Gradle
- You push a container image to a Docker-compatible registry
- Your team uses SonarQube, Grype, and Trivy for compliance (full variant)

---

## Variants

### minimal

Two-job pipeline — fast feedback loop.

```
unit-test  →  build-and-push
```

| Step | Tool | What happens |
|------|------|-------------|
| `unit-test` | `gradle:8.5-jdk21` | `./gradlew test` |
| `gradle-build` | `gradle:8.5-jdk21` | `./gradlew bootJar` |
| `build-image` | `concourse/oci-build-task` | Builds OCI image from Dockerfile |
| `push` | `registry-image` resource | Pushes image to registry |

### full

Four-job compliance pipeline with parallel SAST + SCA gates.

```
unit-test  ──►  sonar-scan ─┐
           └──►  sca-scan  ─┴──►  build-scan-push  ──►  scan-gate
```

| Job | Tool | What happens |
|-----|------|-------------|
| `unit-test` | `gradle:8.5-jdk21` | `./gradlew test` |
| `sonar-scan` | Gradle sonarqube plugin | SAST + quality gate submission |
| `sca-scan` | Grype | Dependency CVE scan, fails on HIGH+ |
| `gradle-build` | `gradle:8.5-jdk21` | `./gradlew bootJar` |
| `build-image` | `concourse/oci-build-task` | Builds OCI image |
| `container-scan` | Trivy | Scans local image.tar, fails on CRITICAL/HIGH |
| `push` | `registry-image` resource | Pushed only if Trivy passed |
| `scan-gate` | Python + Sonar API | Checks Sonar quality gate, notifies Slack |

---

## Prerequisites

### Both variants

- A `Dockerfile` in the repository root (or set `dockerfile_context` in defaults.yml)
- The JAR produced by `./gradlew bootJar` matches `build/libs/*.jar`

### Full variant only

- **SonarQube**: The `org.sonarqube` plugin must be applied in `build.gradle`:
  ```groovy
  plugins {
      id "org.sonarqube" version "4.4.1.3373"
  }
  ```
- **Grype**: No setup needed — it scans the project directory at pipeline run time
- **Trivy**: No setup needed — it scans the local image tarball
- **Slack**: A webhook URL configured as `((slack_webhook))`

---

## Template variables (`defaults.yml`)

| Variable | Default | Description |
|----------|---------|-------------|
| `java_version` | `21` | JDK version (used in Gradle image tag) |
| `gradle_version` | `8.5` | Gradle version (used in Gradle image tag) |
| `test_command` | `./gradlew test` | Command to run unit tests |
| `build_command` | `./gradlew bootJar` | Command to build the application JAR |
| `jar_glob` | `build/libs/*.jar` | Glob to locate the built JAR |
| `dockerfile_context` | `.` | Dockerfile directory, relative to repo root |
| `trivy_severity` | `CRITICAL,HIGH` | Trivy severity levels that fail the scan |
| `trivy_exit_code` | `1` | `1` = fail pipeline on findings, `0` = report only |
| `sca_fail_severity` | `high` | Grype minimum severity to fail sca-scan |

Override at render time:
```bash
python3 render.py java-gradle full --vars my-overrides.yml
```

---

## Concourse variables (credentials)

These are passed via `-l credentials.yml` at `fly set-pipeline` time.

| Variable | Used in | Description |
|----------|---------|-------------|
| `((git_uri))` | both | Git repository URI |
| `((git_branch))` | both | Branch to track |
| `((registry))` | both | Container registry hostname |
| `((registry_repo))` | both | Image repository path |
| `((registry_username))` | both | Registry push credentials |
| `((registry_password))` | both | Registry push credentials |
| `((sonar_host))` | full | SonarQube server URL |
| `((sonar_token))` | full | SonarQube authentication token |
| `((sonar_project_key))` | full | SonarQube project key |
| `((slack_webhook))` | full | Slack incoming webhook URL |
| `((slack_channel))` | full | Slack channel for notifications |
| `((service_name))` | full | Human-readable service name for Slack messages |

---

## Render and deploy

```bash
# Render
python3 render.py java-gradle minimal
python3 render.py java-gradle full

# Validate
fly -t local validate-pipeline -c examples/java-gradle-minimal.yml
fly -t local validate-pipeline -c examples/java-gradle-full.yml

# Set pipelines (from dev/)
make pipeline PATH_NAME=java-gradle VARIANT=minimal
make pipeline PATH_NAME=java-gradle VARIANT=full
```
