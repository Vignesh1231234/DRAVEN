.PHONY: install build test bench serve rust cpp

install:
	python -m pip install -r requirements.txt
	cd app && npm install

build:
	cd app && npm run build
	cd cpp && cmake -S . -B build && cmake --build build

test:
	python -m unittest discover -s tests -v
	cd cpp && ctest --test-dir build --output-on-failure

bench:
	python benchmarks/benchmark.py

serve:
	python -m draven.cli serve

rust:
	cd rust && cargo test && cargo run --release

cpp:
	cd cpp && cmake -S . -B build && cmake --build build && ctest --test-dir build --output-on-failure
