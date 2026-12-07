PYTHON ?= python

.PHONY: setup data pipeline report test all clean

setup:            ## install pinned dependencies
	$(PYTHON) -m pip install -r requirements.txt

data:             ## generate synthetic raw CSVs into data/raw
	$(PYTHON) -m retail_pipeline generate

pipeline:         ## build staging + star schema in warehouse.duckdb
	$(PYTHON) -m retail_pipeline run

report:           ## run the sample analytical queries
	$(PYTHON) -m retail_pipeline report

test:             ## run the 15 data tests
	$(PYTHON) -m pytest

all: data pipeline report test

clean:
	rm -rf data/raw warehouse.duckdb .pytest_cache
