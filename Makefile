# Kisa komutlar. Ilk kurulum:  make setup
PY := .venv/bin/python
export PATH := $(CURDIR)/.venv/bin:$(PATH)
export MLFLOW_DISABLE_AGENT_HINT := 1

.PHONY: setup data train evaluate all test lint mlflow dag demo tmdb

setup:            ## sanal ortam + tum bagimliliklar
	uv venv .venv --python 3.13
	uv pip install --python $(PY) -e ".[mlops,dev]"

data:             ## veri pipeline'i (indir -> dogrula -> filtrele -> katalog -> bol)
	dvc repro split merge

train:            ## ayar aramasi (fit -> val), MLflow'a kaydeder
	dvc repro train

evaluate:         ## test degerlendirmesi + yeni film deneyi
	dvc repro evaluate

all:              ## her sey: veri -> egitim -> degerlendirme -> web paketi
	dvc repro

tmdb:             ## .env'e TMDB anahtari eklendikten sonra film detaylarini cek
	dvc repro -f tmdb_ml tmdb_new && dvc repro

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check src tests

mlflow:           ## deney arayuzu: http://127.0.0.1:5000
	mlflow ui --backend-store-uri sqlite:///mlflow.db

dag:              ## pipeline semasi
	dvc dag

demo:             ## komut satirinda oneri ornegi
	$(PY) -m filmrec.recommend --like "Matrix" --like "Inception" --like "Interstellar" --dislike "Titanic"
