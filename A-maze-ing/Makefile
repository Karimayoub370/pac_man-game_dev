install:
	pip install -r requirements.txt

run:
	python3 a_maze_ing.py config.txt

debug:
	python3 -m pdb a_maze_ing.py config.txt

clean:
	rm -rf __pycache__ */__pycache__ */*/__pycache__
	rm -rf .mypy_cache
	rm -f *.pyc */*.pyc */*/*.pyc
	rm -rf dist
flake8:
	flake8 .

lint:
	flake8 --exclude test_package.py .
	python3 -m mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 --exclude test_package.py .
	python3 -m mypy --strict .

build:
	python3 -m build
	cp dist/*.whl .
	rm -rf dist mazegen.egg-info


.PHONY: install run debug clean lint lint-strict build test
