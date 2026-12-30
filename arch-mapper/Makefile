.PHONY: setup doctor test scan sample gate phase1 review-test

T ?= $(TARGET)
SEED ?= 1
NAME ?= dvla
WORKSPACE ?= runs/$(NAME)
TARGET ?= targets/$(NAME)
ARCH ?= $(WORKSPACE)/architecture
GOOD ?= runs/$(NAME)
FLAWED ?= $(GOOD)-flawed
OPENCODE = opencode
HARD ?=
MAPPER ?=
REVIEWER ?=
FRESH ?=
PYTHON ?= python3
VENV_PY := .venv/bin/python
RUN_PY := $(if $(wildcard $(VENV_PY)),$(VENV_PY),$(PYTHON))

setup:
	$(PYTHON) -m venv .venv
	$(VENV_PY) -m pip install --disable-pip-version-check -r requirements-tools.txt
	bash scripts/install_gitleaks.sh
	@echo "Setup complete. Run 'make doctor' to verify the toolchain."

doctor:
	@bash scripts/doctor.sh

test:
	$(RUN_PY) -m pytest tests

scan:
	$(RUN_PY) scripts/surface_scan.py --target "$(TARGET)" --workspace "$(WORKSPACE)"

sample:
	$(RUN_PY) scripts/review_sample.py --workspace "$(WORKSPACE)" --seed $(SEED)

gate:
	$(RUN_PY) scripts/gate_phase1.py --workspace "$(WORKSPACE)" --target "$(TARGET)"

phase1:
	@if [ -z "$(NAME)" ] || [ -z "$(MAPPER)" ] || [ -z "$(REVIEWER)" ]; then \
		echo "usage: make phase1 NAME=<name> MAPPER=<provider/model> REVIEWER=<provider/model> [FRESH=1]" >&2; \
		exit 2; \
	fi
	$(RUN_PY) scripts/run_phase1.py --target "targets/$(NAME)" \
		--workspace "runs/$(NAME)" \
		--mapper-model "$(MAPPER)" --reviewer-model "$(REVIEWER)"$(if $(FRESH), --fresh)

review-test:
	@if [ -z "$(GOOD)" ] || [ -z "$(FLAWED)" ] || [ -z "$(REVIEWER)" ]; then \
		echo "usage: make review-test GOOD=<workspace> FLAWED=<out_workspace> REVIEWER=<provider/model> [SEED=1] [HARD=1]" >&2; \
		exit 2; \
	fi
	$(RUN_PY) scripts/make_flawed_map.py "$(GOOD)" "$(FLAWED)" \
		--seed $(SEED)$(if $(HARD), --hard) --run-review --reviewer "$(REVIEWER)" \
		--opencode "$(OPENCODE)"
