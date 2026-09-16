install:
	python -m pip install -r requirements.txt
pipeline:
	python run_pipeline.py
test:
	python -m pytest -q
app:
	python -m streamlit run app.py
docker:
	docker compose up --build
