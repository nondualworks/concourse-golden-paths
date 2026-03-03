# dev/Makefile — automation for the Concourse golden paths iteration loop
#
# Usage:
#   make pipeline PATH_NAME=java-gradle VARIANT=minimal
#   make watch PATH_NAME=java-gradle VARIANT=minimal
#   make validate-all
#   make set-all
#   make clean

REPO_ROOT  := $(shell cd .. && pwd)
FLY_TARGET := local
CREDS_FILE := $(REPO_ROOT)/dev/credentials.yml
EXAMPLES   := $(REPO_ROOT)/examples

# Override on the command line: make pipeline PATH_NAME=go VARIANT=full
PATH_NAME  ?= java-gradle
VARIANT    ?= minimal

PIPELINE_NAME := $(PATH_NAME)-$(VARIANT)
PIPELINE_FILE := $(EXAMPLES)/$(PIPELINE_NAME).yml

ALL_PATHS   := java-gradle go node static-site
ALL_VARIANTS := minimal full

.PHONY: pipeline validate set-pipeline watch validate-all set-all clean help \
        concourse-up concourse-down concourse-logs fly-login

## Render, validate, and set a single pipeline
pipeline: render validate set-pipeline unpause

render:
	@echo "==> Rendering $(PIPELINE_NAME)"
	cd $(REPO_ROOT) && python3 render.py $(PATH_NAME) $(VARIANT)

validate:
	@echo "==> Validating $(PIPELINE_FILE)"
	fly -t $(FLY_TARGET) validate-pipeline -c $(PIPELINE_FILE)

set-pipeline:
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
	@command -v fswatch >/dev/null 2>&1 || { echo "ERROR: fswatch not found. Install with: brew install fswatch"; exit 1; }
	@echo "==> Watching $(REPO_ROOT)/paths/$(PATH_NAME)/ for changes..."
	fswatch -o $(REPO_ROOT)/paths/$(PATH_NAME)/ | xargs -n1 -I{} $(MAKE) render validate PATH_NAME=$(PATH_NAME) VARIANT=$(VARIANT)

## Render and validate every template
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

## Set all pipelines in local Concourse
set-all:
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

## Start local Concourse (Docker required)
concourse-up:
	@echo "==> Starting local Concourse"
	docker compose up -d
	@echo ""
	@echo "Concourse UI: http://localhost:8080  (admin / admin)"
	@echo "Run 'make fly-login' once Concourse is ready."

## Stop local Concourse (database volume is preserved)
concourse-down:
	@echo "==> Stopping local Concourse"
	docker compose down

## Tail Concourse logs
concourse-logs:
	docker compose logs -f concourse

## Log fly into the local Concourse instance
fly-login:
	fly -t $(FLY_TARGET) login \
		-c http://localhost:8080 \
		-u admin \
		-p admin \
		-n main

help:
	@echo ""
	@echo "Local Concourse:"
	@echo "  concourse-up                                        Start Concourse via Docker Compose"
	@echo "  concourse-down                                      Stop Concourse (data preserved)"
	@echo "  concourse-logs                                      Tail Concourse logs"
	@echo "  fly-login                                           Log fly into local Concourse"
	@echo ""
	@echo "Pipelines:"
	@echo "  pipeline PATH_NAME=<name> VARIANT=<minimal|full>  Render + validate + set one pipeline"
	@echo "  watch    PATH_NAME=<name> VARIANT=<minimal|full>  Watch for changes and re-render"
	@echo "  validate-all                                        Render and validate all templates"
	@echo "  set-all                                             Set all pipelines in local Concourse"
	@echo "  clean                                               Destroy all golden path pipelines"
	@echo ""
	@echo "Variables:"
	@echo "  FLY_TARGET  fly target name   (default: local)"
	@echo "  CREDS_FILE  credentials file  (default: dev/credentials.yml)"
	@echo ""
