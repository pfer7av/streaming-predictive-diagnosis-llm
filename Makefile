.PHONY: setup explore cerebro verificar auditar lint test limpiar

PY := .venv/bin/python
PIP := .venv/bin/pip

## entorno virtual e instalación de dependencias
setup:
	python3 -m venv .venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

## caracterización del conjunto de datos (fase 1)
explore:
	$(PY) scripts/01_explorar_dataset.py

## regenera cerebro/30_RESULTADOS.md desde los archivos crudos de reports/
cerebro:
	python3 herramientas/generar_resultados.py reports cerebro/30_RESULTADOS.md

## recalcula cada cifra declarada desde los datos crudos
auditar:
	python3 herramientas/auditar_resultados.py reports

## auditoría de cifras + consistencia del cerebro. Correr antes de cerrar sesión.
verificar: auditar
	python3 herramientas/verificar_cerebro.py

lint:
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .

test:
	$(PY) -m pytest -q

limpiar:
	rm -rf __pycache__ .pytest_cache .ruff_cache
