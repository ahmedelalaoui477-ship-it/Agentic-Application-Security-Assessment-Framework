.PHONY: phase2 review-trial test approve-phase2 verify-phase2

NAME ?=
ANALYST ?=
REVIEWER ?=
CHAIN ?=
CHUNK ?= CH-01
ANALYST_FAMILY ?=
REVIEWER_FAMILY ?=
CHAIN_FAMILY ?=
ARCH_MAPPER ?= ../arch-mapper
OPENCODE = opencode
FAMILIES ?= config/model_families.local.yaml
PYTHON ?= python3
VENV_PY := .venv/bin/python
RUN_PY := $(if $(wildcard $(VENV_PY)),$(VENV_PY),$(PYTHON))

ARCH_DIR = $(ARCH_MAPPER)/runs/$(NAME)/architecture
RUN_DIR = runs/$(NAME)
TRIAL_RUN_DIR = runs/$(NAME)-trial

phase2:
	@if [ -z "$(NAME)" ] || [ -z "$(ANALYST)" ] || [ -z "$(REVIEWER)" ]; then \
		echo "usage: make phase2 NAME=<name> ANALYST=<provider/model> REVIEWER=<provider/model> [CHAIN=<provider/model>] [ANALYST_FAMILY=<family>] [REVIEWER_FAMILY=<family>]" >&2; \
		exit 2; \
	fi
	@META_TARGET=$$($(RUN_PY) -c "import yaml; print(yaml.safe_load(open('$(ARCH_DIR)/meta.yaml'))['target'] or '')" 2>/dev/null); \
	if [ -z "$$META_TARGET" ]; then echo "no target in $(ARCH_DIR)/meta.yaml" >&2; exit 2; fi; \
	EXIT_CODE=0; \
	$(RUN_PY) scripts/run_phase2.py "$(ARCH_DIR)" "$(ARCH_MAPPER)/$$META_TARGET" "$(RUN_DIR)" \
		--adapter "opencode" --opencode "$(OPENCODE)" --families "$(FAMILIES)" \
		--analyst-model "$(ANALYST)" --reviewer-model "$(REVIEWER)" \
		--chain-model "$(if $(CHAIN),$(CHAIN),$(ANALYST))" \
		$(if $(ANALYST_FAMILY),--analyst-family "$(ANALYST_FAMILY)") \
		$(if $(REVIEWER_FAMILY),--reviewer-family "$(REVIEWER_FAMILY)") \
		$(if $(CHAIN_FAMILY),--chain-family "$(CHAIN_FAMILY)") || EXIT_CODE=$$?; \
	$(RUN_PY) scripts/make_summary.py "$(RUN_DIR)" || true; \
	exit $$EXIT_CODE

approve-phase2:
	@if [ -z "$(NAME)" ]; then \
		echo "usage: make approve-phase2 NAME=<name> [NOTE='<note>']" >&2; \
		exit 2; \
	fi
	@NOTE='$(subst ",\",$(NOTE))' $(RUN_PY) scripts/approve_phase2.py "$(RUN_DIR)"

verify-phase2:
	@if [ -z "$(NAME)" ]; then \
		echo "usage: make verify-phase2 NAME=<name>" >&2; \
		exit 2; \
	fi
	$(RUN_PY) scripts/verify_phase2.py "$(RUN_DIR)"
review-trial:
	@if [ -z "$(NAME)" ] || [ -z "$(REVIEWER)" ]; then \
		echo "usage: make review-trial NAME=<name> REVIEWER=<provider/model> [CHUNK=CH-01] [ANALYST_FAMILY=<family>] [REVIEWER_FAMILY=<family>]" >&2; \
		exit 2; \
	fi
	@ANALYST_MODEL=$$($(RUN_PY) -c "import yaml; d=yaml.safe_load(open('$(TRIAL_RUN_DIR)/progress.yaml')); chunk=d.get('chunks',{}).get('$(CHUNK)',{}); model=chunk.get('analyst_model') or next((s.get('model') for s in d.get('steps',[]) if s.get('stage')=='analyst' and s.get('chunk')=='$(CHUNK)' and s.get('model')), ''); print(model or '')" 2>/dev/null); \
	if [ -z "$$ANALYST_MODEL" ]; then echo "no analyst model recorded for chunk $(CHUNK) in $(TRIAL_RUN_DIR)/progress.yaml; run the trial first" >&2; exit 2; fi; \
	META_TARGET=$$($(RUN_PY) -c "import yaml; print(yaml.safe_load(open('$(ARCH_DIR)/meta.yaml'))['target'] or '')" 2>/dev/null); \
	if [ -z "$$META_TARGET" ]; then echo "no target in $(ARCH_DIR)/meta.yaml" >&2; exit 2; fi; \
	$(RUN_PY) scripts/run_phase2.py "$(ARCH_DIR)" "$(ARCH_MAPPER)/$$META_TARGET" "$(TRIAL_RUN_DIR)" \
		--adapter "opencode" --opencode "$(OPENCODE)" --families "$(FAMILIES)" \
		--review-trial --trial-chunk "$(CHUNK)" \
		--analyst-model "$$ANALYST_MODEL" --reviewer-model "$(REVIEWER)" \
		$(if $(ANALYST_FAMILY),--analyst-family "$(ANALYST_FAMILY)") \
		$(if $(REVIEWER_FAMILY),--reviewer-family "$(REVIEWER_FAMILY)")

test:
	$(RUN_PY) -m pytest tests
