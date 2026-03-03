# static-site

Concourse pipeline templates for static sites deployed to S3 (with optional CloudFront CDN).

No container image is produced. The SSG build output is synced directly to an S3 bucket.

---

## When to use

- Your site is built with a Node-based SSG (Next.js static export, Astro, Gatsby, etc.)
- You deploy static assets to S3
- Optionally, you serve assets through a CloudFront distribution
- For Hugo/Jekyll: override `ssg_image`, `ssg_tag`, and `build_command` in defaults.yml

---

## Variants

### minimal

```
build-and-deploy
```

| Step | Tool | What happens |
|------|------|-------------|
| `ssg-build` | `node:22-alpine` | `npm ci && npm run build` → `dist/` |
| `s3-deploy` | `amazon/aws-cli` | `aws s3 sync` + optional CloudFront invalidation |

### full

```
sast-scan ─┐
sca-scan  ─┴──►  build-and-deploy  ──►  notify
```

| Job | Tool | What happens |
|-----|------|-------------|
| `sast-scan` | Semgrep | SAST with auto ruleset, triggers on every push |
| `sca-scan` | `npm audit` | Fails on HIGH+ dependency CVEs |
| `ssg-build` | `node:22-alpine` | Build static assets |
| `s3-deploy` | `amazon/aws-cli` | Sync to S3 + CloudFront invalidation |
| `notify` | curlimages/curl | Compliance summary + Slack notification |

---

## Template variables (`defaults.yml`)

| Variable | Default | Description |
|----------|---------|-------------|
| `ssg_image` | `node` | Container image for the SSG build |
| `ssg_tag` | `22-alpine` | Image tag for the SSG build |
| `install_command` | `npm ci` | Dependency install command |
| `build_command` | `npm run build` | SSG build command |
| `build_output_dir` | `dist` | Directory with built assets (relative to repo root) |
| `npm_audit_level` | `high` | Minimum severity to fail npm audit |
| `sca_fail_severity` | `high` | Minimum CVE severity to fail sca-scan |

### Hugo example overrides

```yaml
ssg_image: "klakegg/hugo"
ssg_tag: "ext-alpine"
install_command: "true"   # no-op — Hugo has no npm deps
build_command: "hugo --minify"
build_output_dir: "public"
```

---

## Concourse variables (credentials)

| Variable | Used in | Description |
|----------|---------|-------------|
| `((git_uri))` | both | Git repository URI |
| `((git_branch))` | both | Branch to track |
| `((aws_access_key_id))` | both | AWS credentials for S3 |
| `((aws_secret_access_key))` | both | AWS credentials for S3 |
| `((aws_region))` | both | AWS region (e.g. `us-east-1`) |
| `((s3_bucket))` | both | S3 bucket name |
| `((cloudfront_distribution_id))` | both | CloudFront distribution ID (leave empty to skip) |
| `((slack_webhook))` | full | Slack incoming webhook URL |
| `((slack_channel))` | full | Slack channel for notifications |
| `((service_name))` | full | Human-readable site name |

---

## Render and deploy

```bash
python3 render.py static-site minimal
python3 render.py static-site full
cd dev && make pipeline PATH_NAME=static-site VARIANT=minimal
cd dev && make pipeline PATH_NAME=static-site VARIANT=full
```
