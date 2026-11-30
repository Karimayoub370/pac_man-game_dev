PYTHON ?= .venv/bin/python
CONFIG ?= config.json
export PATH := $(CURDIR)/.venv/bin:$(PATH)

.PHONY: install run debug clean lint lint-strict package test
install:
	python3 install.py
run:
	$(PYTHON) pac-man.py $(CONFIG)
debug:
	$(PYTHON) -m pdb pac-man.py $(CONFIG)
clean:
	python3 -c "from pathlib import Path; import shutil; [shutil.rmtree(p) for root in ('pacman', 'verification') for p in Path(root).rglob('__pycache__')]; [shutil.rmtree(p, ignore_errors=True) for p in ('.mypy_cache', '.pytest_cache', '__pycache__')]"
lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
lint-strict:
	flake8 .
	mypy . --strict --ignore-missing-imports
package:
	python3 package.py
test:
	PYTHONPATH=. $(PYTHON) verification/test_game.py
