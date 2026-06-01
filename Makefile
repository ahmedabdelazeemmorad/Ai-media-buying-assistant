# Convenience targets. On Windows, run the underlying commands directly or use
# `make` via Git Bash / WSL / `choco install make`.

.PHONY: install data train api dashboard mlflow test cov clean docker

install:          ## Install Python dependencies
	pip install -r requirements.txt

data:             ## Generate the synthetic sample dataset
	python -m src.data.data_generator

train:            ## Train all models (CTR/CPC/engagement/conversion)
	python -m src.training.train --rows 20000

api:              ## Run the FastAPI server (http://localhost:8000/docs)
	uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

dashboard:        ## Run the Streamlit dashboard (http://localhost:8501)
	streamlit run dashboard/app.py

mlflow:           ## Launch the MLflow UI (http://localhost:5000)
	mlflow ui --backend-store-uri file:./mlruns --port 5000

test:             ## Run the test suite
	pytest

cov:              ## Run tests with coverage
	pytest --cov=src --cov=api --cov-report=term-missing

docker:           ## Build and run the full stack
	docker compose up --build

clean:            ## Remove caches and generated artifacts
	rm -rf .pytest_cache __pycache__ */__pycache__ */*/__pycache__ .coverage
