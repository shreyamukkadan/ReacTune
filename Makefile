install:
	@if ! command -v poetry >/dev/null 2>&1; then \
		echo "Poetry is not installed. Installing..."; \
		pip install poetry; \
	fi
	poetry install --no-root

run:
	poetry run uvicorn backend.app.app:app --port 8001 --reload

tympes:
	# todo
	# pydantic2ts --module ./datamodels/datamodels.py --output ../frontend/types/apiTypes.ts

lint:
	- ruff check --fix
	- ruff format .
