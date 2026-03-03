# Customizing Templates

This guide explains how to adapt the golden path templates for your organisation without forking the repo.

---

## The two layers of customization

```
┌─────────────────────────────────────────────────────┐
│  Jinja2 variables  (defaults.yml / --vars file)     │  ← safe to change per team
│  Rendered once at python3 render.py time            │
├─────────────────────────────────────────────────────┤
│  Concourse variables  ((var) in YAML)               │  ← set per deployment
│  Resolved at fly set-pipeline time via -l creds.yml │
└─────────────────────────────────────────────────────┘
```

Use **Jinja2 variables** for things that change per tech profile or per team (language version, build command, scan threshold).

Use **Concourse variables** for things that change per deployment or are secret (git URI, registry credentials, Sonar token).

---

## Option 1: Override defaults with --vars

The simplest way to customise a template without editing it.

Create a YAML file with only the values you want to override:

```yaml
# my-team-overrides.yml
java_version: "17"
gradle_version: "7.6"
build_command: "./gradlew shadowJar"
jar_glob: "build/libs/*-all.jar"
trivy_severity: "CRITICAL"
```

Render with your overrides:

```bash
python3 render.py java-gradle full --vars my-team-overrides.yml
```

Your file is merged on top of `defaults.yml` — only the keys you specify are changed.

---

## Option 2: Edit defaults.yml directly

If you own a specific tech profile in the repo, edit `paths/<profile>/defaults.yml` to change the defaults for everyone who uses that profile.

This is the right approach when the change should be the new standard (e.g. upgrading the Go version for all Go teams).

---

## Option 3: Fork a template

Copy the `paths/<profile>/` directory and rename it for your team:

```bash
cp -r paths/java-gradle paths/java-gradle-spring3
```

Edit the `.yml.j2` files directly to add team-specific steps (e.g. a custom deploy job, an approval gate, a different registry).

Register the new profile in `dev/Makefile` by adding it to `ALL_PATHS`.

---

## Common customisations

### Change the language/runtime version

```yaml
# defaults.yml or --vars file
java_version: "17"
go_version: "1.21"
node_version: "20"
```

The version is interpolated into the image tag, e.g. `gradle:7.6-jdk17`, `golang:1.21-alpine`.

### Change the build command

```yaml
# defaults.yml or --vars file

# Gradle
build_command: "./gradlew shadowJar"
jar_glob: "build/libs/*-all.jar"

# Go — cross-compile for linux/arm64
build_command: "GOARCH=arm64 go build -o app ."

# Node — different script
build_command: "npm run build:prod"
```

### Change the Dockerfile location

```yaml
dockerfile_context: "docker/app"   # relative to repo root
```

`concourse/oci-build-task` will look for a `Dockerfile` in `source-code/docker/app/`.

### Use a private base image

The `image_resource` in each task can be changed to pull from a private registry. Edit the task's `image_resource` block in the `.yml.j2` file:

```yaml
image_resource:
  type: registry-image
  source:
    repository: registry.example.com/internal/gradle
    tag: "8.5-jdk21"
    username: ((registry_username))
    password: ((registry_password))
```

### Add a custom deploy step

Add a new task at the end of the `build-and-push` (or `build-scan-push`) job in the `.yml.j2`:

```yaml
      - task: deploy-to-k8s
        config:
          platform: linux
          image_resource:
            type: registry-image
            source:
              repository: bitnami/kubectl
              tag: latest
          inputs:
            - name: source-code
          params:
            KUBECONFIG_DATA: ((kubeconfig))
          run:
            path: sh
            args:
              - -c
              - |
                echo "$KUBECONFIG_DATA" > /tmp/kubeconfig
                kubectl --kubeconfig /tmp/kubeconfig set image \
                  deployment/my-app app=((registry))/((registry_repo)):latest
```

### Add an approval gate (manual trigger)

Concourse supports manual triggers via `put` on a dummy resource or using the `concourse/time-resource`. A simpler pattern is a job with no trigger that must be manually started in the UI:

```yaml
  - name: approve-promote
    plan:
      - get: app-image
        passed: [scan-gate]
        # No trigger: true — must be started manually in the UI

      - task: confirm-promotion
        config:
          platform: linux
          image_resource:
            type: registry-image
            source: { repository: alpine, tag: latest }
          run:
            path: echo
            args: ["Promotion approved."]
```

### Use a different Slack message format

The `notify-success` task posts a plain-text message to Slack. Replace the `curl` payload with an Attachments or Block Kit JSON body:

```bash
curl -sf -X POST "$SLACK_WEBHOOK" \
  -H 'Content-type: application/json' \
  -d '{
    "blocks": [
      {
        "type": "section",
        "text": {
          "type": "mrkdwn",
          "text": ":white_check_mark: *'"${SERVICE_NAME}"'* — all gates passed"
        }
      }
    ]
  }'
```

### Static site: Hugo or Jekyll

Override the SSG image and build command:

```yaml
# hugo-overrides.yml
ssg_image: "klakegg/hugo"
ssg_tag: "ext-alpine"
install_command: "true"
build_command: "hugo --minify"
build_output_dir: "public"
```

```bash
python3 render.py static-site minimal --vars hugo-overrides.yml
```

---

## Adding a new tech profile

1. Create the directory and files:
   ```bash
   mkdir paths/python
   touch paths/python/defaults.yml
   touch paths/python/pipeline-minimal.yml.j2
   touch paths/python/pipeline-full.yml.j2
   touch paths/python/README.md
   ```

2. Follow the same structure as an existing profile. Key conventions:
   - Resources: `source-code` (git) and `app-image` (registry-image) for containerised apps
   - Use `{{ variable }}` for Jinja2 template variables
   - Use `((variable))` for Concourse runtime variables
   - Full variant: fan-out SAST + SCA after unit-test, container scan before push, gate/notify last

3. Add `python` to `ALL_PATHS` in `dev/Makefile`

4. Render and validate:
   ```bash
   python3 render.py python minimal
   fly -t local validate-pipeline -c examples/python-minimal.yml
   ```

---

## Keeping credentials separate per environment

Use multiple credentials files and pass them together at set-pipeline time:

```bash
fly -t prod set-pipeline \
  -p java-gradle-minimal \
  -c examples/java-gradle-minimal.yml \
  -l dev/credentials.yml \
  -l prod-overrides.yml
```

Concourse merges the files; later files take precedence. This lets you keep base stubs in `dev/credentials.yml` and environment-specific values in separate files that are managed by your secrets manager.
