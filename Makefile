dev:
	uvicorn backend.main:app --reload --env-file .env
test:
	python -m pytest -q
lint:
	ruff check .
up:
	docker compose up --build
