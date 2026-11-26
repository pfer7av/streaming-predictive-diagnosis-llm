"""Ciclo de vida del modelo (MLflow): registro, alias «activo» y carga del modelo congelado.

El modelo se registra como un artefacto joblib con los tres regresores cuantílicos y la
corrección conforme Q. El alias «activo» es el que consumen el streaming y los lotes;
una versión nueva entra como candidata y se promueve solo si mejora (DAG de Airflow).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import joblib

NOMBRE = "turbofan-rul-cqr"


def _mlflow():
    import mlflow
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
    return mlflow


def registrar(paquete: dict, metricas: dict, parametros: dict, alias: str | None = "activo") -> str:
    mlflow = _mlflow()
    mlflow.set_experiment("turbofan")
    with mlflow.start_run() as run, tempfile.TemporaryDirectory() as d:
        mlflow.log_params(parametros)
        mlflow.log_metrics(metricas)
        f = Path(d) / "modelo.joblib"
        joblib.dump(paquete, f)
        mlflow.log_artifact(str(f), artifact_path="modelo")
        uri = f"runs:/{run.info.run_id}/modelo"
        v = mlflow.register_model(uri, NOMBRE)
    if alias:
        mlflow.MlflowClient().set_registered_model_alias(NOMBRE, alias, v.version)
    return v.version


def cargar(alias: str = "activo") -> dict:
    """Devuelve el paquete del alias; si MLflow no responde y existe MODELO_LOCAL, usa ese archivo."""
    local = os.environ.get("MODELO_LOCAL")
    try:
        mlflow = _mlflow()
        v = mlflow.MlflowClient().get_model_version_by_alias(NOMBRE, alias)
        d = mlflow.artifacts.download_artifacts(f"models:/{NOMBRE}@{alias}")
        paquete = joblib.load(next(Path(d).rglob("modelo.joblib")))
        paquete["version"] = v.version
        return paquete
    except Exception:
        if local and Path(local).exists():
            paquete = joblib.load(local)
            paquete["version"] = "local"
            return paquete
        raise


def version_alias(alias: str = "activo") -> str | None:
    try:
        return str(_mlflow().MlflowClient().get_model_version_by_alias(NOMBRE, alias).version)
    except Exception:
        return None


def mover_alias(alias: str, version: str) -> None:
    _mlflow().MlflowClient().set_registered_model_alias(NOMBRE, alias, version)
