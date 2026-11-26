"""C2 — Orquestación por lotes (Apache Airflow).

Cinco flujos, que comparten el código de src/turbofan con el streaming:

* carga_inicial       (manual)  .h5 → bronze/historico (Delta), una vez.
* reentrenamiento     (manual)  entrena con bronze/historico, evalúa y registra en MLflow
                                como candidata; la promueve a «activo» si no empeora el RMSE.
* recalibracion       (manual)  recalcula la corrección conforme Q del modelo activo con las
                                unidades de calibración y registra una versión nueva.
* indexar_conocimiento (@daily) embebe los documentos de conocimiento/ y los escribe en la
                                base vectorial (Qdrant) que usa el agente de diagnóstico (D-35).
* lote_periodico      (@hourly) el camino por lotes de periodo largo: toma los eventos de
                                bronze/telemetria llegados desde la última ejecución, pronostica
                                y publica en gold/pronosticos con corrida = «airflow_horario».
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import ExternalPythonOperator

PY = "/opt/venv-turbofan/bin/python"
DEF = dict(owner="turbofan", retries=0)


def _carga_inicial():
    import sys; sys.path.insert(0, "/opt/turbofan/src")
    from turbofan import tareas; tareas.carga_inicial()


def _reentrenamiento():
    import sys; sys.path.insert(0, "/opt/turbofan/src")
    from turbofan import tareas; tareas.reentrenamiento()


def _recalibracion():
    import sys; sys.path.insert(0, "/opt/turbofan/src")
    from turbofan import tareas; tareas.recalibracion()


def _indexar_conocimiento():
    import sys; sys.path.insert(0, "/opt/turbofan/src")
    from turbofan import tareas; tareas.indexar_conocimiento()


def _lote_periodico(ini, fin):
    import sys; sys.path.insert(0, "/opt/turbofan/src")
    from turbofan import tareas; tareas.lote_periodico(ini, fin)


def tarea(task_id, f, **kw):
    return ExternalPythonOperator(task_id=task_id, python=PY, python_callable=f, expect_airflow=False, **kw)


with DAG("carga_inicial", start_date=datetime(2026, 11, 1), schedule=None, catchup=False, default_args=DEF, tags=["turbofan"]):
    tarea("h5_a_bronze", _carga_inicial, execution_timeout=timedelta(hours=1))

with DAG("reentrenamiento", start_date=datetime(2026, 11, 1), schedule=None, catchup=False, default_args=DEF, tags=["turbofan"]):
    tarea("entrenar_registrar_promover", _reentrenamiento)

with DAG("recalibracion", start_date=datetime(2026, 11, 1), schedule=None, catchup=False, default_args=DEF, tags=["turbofan"]):
    tarea("recalcular_Q", _recalibracion)

with DAG("indexar_conocimiento", start_date=datetime(2026, 11, 1), schedule="@daily", catchup=False,
         default_args=DEF, tags=["turbofan", "conocimiento"], max_active_runs=1):
    tarea("embeber_e_indexar", _indexar_conocimiento, execution_timeout=timedelta(minutes=10))

with DAG("lote_periodico", start_date=datetime(2026, 11, 1), schedule="@hourly", catchup=False, default_args=DEF,
         tags=["turbofan"], max_active_runs=1):
    tarea("pronosticar_lote", _lote_periodico,
          op_kwargs={"ini": "{{ data_interval_start.timestamp() }}", "fin": "{{ data_interval_end.timestamp() }}"})
