#!/usr/bin/env bash
# Vuelve a correr las fases con los scripts reconstruidos (D-24) y valida contra reports/.
# Uso, desde turbofan-stream/ en WSL:   bash herramientas/reproducir.sh
# Requiere el entorno: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
set -e
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
R=reports/reconstruccion
$PY scripts/02_modelo_y_calibracion.py --salida $R --modelo models/modelo.joblib
$PY scripts/03_latencia.py --modelo models/modelo.joblib --salida $R
$PY scripts/06_recalcular_fidelidad.py --entrada reports --salida $R
$PY scripts/07_sensibilidad_orden.py --k 40 --salida $R
$PY herramientas/validar_reconstruccion.py reports $R
