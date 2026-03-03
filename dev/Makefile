# dev/Makefile — automation for the Concourse golden paths iteration loop
#
# QUICK START (fresh clone):
#   make bootstrap                                     — full setup in one command
#
# COMMON TARGETS:
#   make pipeline PATH_NAME=java-gradle VARIANT=minimal
#   make watch    PATH_NAME=java-gradle VARIANT=minimal
#   make validate-all
#   make set-all
#   make clean

REPO_ROOT  := $(shell cd .. && pwd)
# ?= lets environment variables (e.g. from .envrc) override the defaults
FLY_TARGET ?= local
CREDS_FILE ?= $(REPO_ROOT)/dev/credentials.yml
EXAMPLES   := $(REPO_ROOT)/examples

# Override on the command line: make pipeline PATH_NAME=go VARIANT=full
PATH_NAME  ?= java-gradle
VARIANT    ?= minimal

PIPELINE_NAME := $(PATH_NAME)-$(VARIANT)
PIPELINE_FILE := $(EXAMPLES)/$(PIPELINE_NAME).yml

ALL_PATHS    := java-gradle go node static-site
ALL_VARIANTS := minimal full

.PHONY: bootstrap concourse-up concourse-down concourse-ready concourse-logs fly-login \
        pipeline render validate set-pipeline unpause watch \
        validate-all set-all clean _check-creds help

# ── Bootstrap ─────────────────────────────────────────────────────────────────
## Zero-to-golden-paths in one command (designed for fresh clones)
## WSL + native Docker: cp .env.example .env and set BAGGAGECLAIM_DRIVER=naive first
bootstrap:
	@echo "==> Bootstrap: starting local Concourse..."
	$(MAKE) concourse-up
	$(MAKE) concourse-ready
	$(MAKE) fly-login
	@echo "==> Installing Python dependencies"
	cd $(REPO_ROOT) && pip3 install -r requirements.txt -q
	@if [ ! -f $(CREDS_FILE) ]; then \
		echo "==> credentials.yml not found — copying from example (stub values)"; \
		cp $(REPO_ROOT)/dev/credentials.yml.example $(CREDS_FILE); \
	fi
	$(MAKE) set-all
	@echo ""
	@echo "=========================================================="
	@echo "  All golden path pipelines are live!"
	@echo ""
	@echo "  Open:  http://localhost:8080"
	@echo "  Login: admin / admin"
	@echo ""
	@echo "  8 pipelines set with stub credentials."
	@echo "  Pipeline graphs are visible in the UI."
	@echo "  Jobs won't run until dev/credentials.yml"
	@echo "  is updated with real git/registry values."
	@echo "=========================================================="

# ── Local Concourse ───────────────────────────────────────────────────────────
## Start local Concourse via Docker Compose
concourse-up:
	@echo "==> Starting local Concourse"
	docker compose up -d
	@echo "    Run 'make concourse-ready' to wait for startup."

## Poll until Concourse web is accepting requests (up to 2 minutes)
concourse-ready:
	@echo "==> Waiting for Concourse at http://localhost:8080 ..."
	@for i in $$(seq 1 40); do \
		if curl -sf http://localhost:8080/api/v1/info > /dev/null 2>&1; then \
			echo "  Concourse is ready."; \
			exit 0; \
		fi; \
		printf "  still starting... ($$i/40)\r"; \
		sleep 3; \
	done; \
	echo ""; \
	echo "ERROR: Concourse did not become ready after 2 minutes."; \
	echo "       Check logs: make concourse-logs"; \
	exit 1

## Stop local Concourse (database volume is preserved)
concourse-down:
	@echo "==> Stopping local Concourse"
	docker compose down

## Tail Concourse logs
concourse-logs:
	docker compose logs -f concourse

## Log fly into the local Concourse instance (run after concourse-ready)
fly-login:
	fly -t $(FLY_TARGET) login \
		-c http://localhost:8080 \
		-u admin \
		-p admin \
		-n main

# ── Pipelines ─────────────────────────────────────────────────────────────────
## Render, validate, and set a single pipeline
pipeline: render validate set-pipeline unpause

render:
	@echo "==> Rendering $(PIPELINE_NAME)"
	cd $(REPO_ROOT) && python3 render.py $(PATH_NAME) $(VARIANT)

validate:
	@echo "==> Validating $(PIPELINE_FILE)"
	fly -t $(FLY_TARGET) validate-pipeline -c $(PIPELINE_FILE)

set-pipeline: _check-creds
	@echo "==> Setting pipeline $(PIPELINE_NAME)"
	fly -t $(FLY_TARGET) set-pipeline \
		-p $(PIPELINE_NAME) \
		-c $(PIPELINE_FILE) \
		-l $(CREDS_FILE) \
		--non-interactive

unpause:
	@echo "==> Unpausing pipeline $(PIPELINE_NAME)"
	fly -t $(FLY_TARGET) unpause-pipeline -p $(PIPELINE_NAME)

## Watch for changes and re-render + validate automatically (requires fswatch)
watch:
	@command -v fswatch >/dev/null 2>&1 || { echo "ERROR: fswatch not found. Install: brew install fswatch"; exit 1; }
	@echo "==> Watching $(REPO_ROOT)/paths/$(PATH_NAME)/ for changes..."
	fswatch -o $(REPO_ROOT)/paths/$(PATH_NAME)/ | xargs -n1 -I{} $(MAKE) render validate PATH_NAME=$(PATH_NAME) VARIANT=$(VARIANT)

## Render and validate every template (does not set pipelines)
validate-all:
	@echo "==> Validating all templates"
	@failed=0; \
	for p in $(ALL_PATHS); do \
		for v in $(ALL_VARIANTS); do \
			tmpl="$(REPO_ROOT)/paths/$$p/pipeline-$$v.yml.j2"; \
			if [ -f "$$tmpl" ]; then \
				echo "--- $$p/$$v"; \
				$(MAKE) --no-print-directory render validate PATH_NAME=$$p VARIANT=$$v || failed=$$((failed+1)); \
			fi; \
		done; \
	done; \
	if [ $$failed -gt 0 ]; then echo "FAILED: $$failed template(s) did not validate"; exit 1; fi; \
	echo "All templates validated OK"

## Render, validate, and set every pipeline in local Concourse
set-all: _check-creds
	@echo "==> Setting all pipelines"
	@for p in $(ALL_PATHS); do \
		for v in $(ALL_VARIANTS); do \
			tmpl="$(REPO_ROOT)/paths/$$p/pipeline-$$v.yml.j2"; \
			if [ -f "$$tmpl" ]; then \
				$(MAKE) --no-print-directory pipeline PATH_NAME=$$p VARIANT=$$v; \
			fi; \
		done; \
	done

## Destroy all golden path pipelines from local Concourse
clean:
	@echo "==> Destroying all golden path pipelines"
	@for p in $(ALL_PATHS); do \
		for v in $(ALL_VARIANTS); do \
			name="$$p-$$v"; \
			echo "--- destroying $$name"; \
			fly -t $(FLY_TARGET) destroy-pipeline -p $$name --non-interactive 2>/dev/null || true; \
		done; \
	done
	@echo "Done"

# ── Internal ──────────────────────────────────────────────────────────────────
_check-creds:
	@if [ ! -f $(CREDS_FILE) ]; then \
		echo ""; \
		echo "ERROR: dev/credentials.yml not found."; \
		echo "       Run: cp dev/credentials.yml.example dev/credentials.yml"; \
		echo "       Then edit it, or use the stubs as-is for a local demo."; \
		echo ""; \
		exit 1; \
	fi

help:
	@echo ""
	@echo "Fresh clone:"
	@echo "  bootstrap                                           Start Concourse + set all pipelines"
	@echo ""
	@echo "Local Concourse:"
	@echo "  concourse-up                                        Start via Docker Compose"
	@echo "  concourse-ready                                     Wait until Concourse is accepting requests"
	@echo "  concourse-down                                      Stop (data preserved)"
	@echo "  concourse-logs                                      Tail logs"
	@echo "  fly-login                                           Log fly into local Concourse"
	@echo ""
	@echo "Pipelines:"
	@echo "  pipeline PATH_NAME=<name> VARIANT=<minimal|full>  Render + validate + set one pipeline"
	@echo "  watch    PATH_NAME=<name> VARIANT=<minimal|full>  Watch for changes and re-render"
	@echo "  validate-all                                        Validate every template"
	@echo "  set-all                                             Set all pipelines in local Concourse"
	@echo "  clean                                               Destroy all golden path pipelines"
	@echo ""
	@echo "Variables:"
	@echo "  FLY_TARGET  fly target name   (default: local)"
	@echo "  CREDS_FILE  credentials file  (default: dev/credentials.yml)"
	@echo ""
