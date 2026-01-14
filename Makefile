# 工业旋转机组故障诊断评估系统 - Makefile

.PHONY: help install run clean

help:		## Show this help message
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install:		## Install dependencies
	pip install -r requirements.txt

run:		## Run evaluation
	python evaluate.py

clean:		## Clean output files
	rm -rf output/*
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

format:		## Format code with black
	black src/ evaluate.py

lint:		## Lint code with pylint
	pylint src/

all: install run		## Install and run
