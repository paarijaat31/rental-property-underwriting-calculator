.PHONY: install test workbook validate clean

install:
	python3 -m pip install -r requirements.txt

test:
	python3 -m pytest -q

workbook:
	python3 src/build_workbook.py

validate: test workbook

clean:
	find . -type d -name __pycache__ -prune -exec rm -r {} +
	find . -type d -name .pytest_cache -prune -exec rm -r {} +
