PY ?= python

.PHONY: run test bench docker

run:
	PYTHONPATH=src $(PY) -m bondpricer.cli --input data/sample/bonds.csv --output out/priced.csv

test:
	$(PY) -m unittest discover -s tests -t . -v

bench:
	PYTHONPATH=src $(PY) bench/bench_pricing.py

docker:
	docker build -t bondpricer . && docker run --rm bondpricer
