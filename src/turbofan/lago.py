"""Rutas y escritura de las tablas Delta del lago (C2): bronze, silver, gold y observabilidad.

Se escribe con delta-rs (`deltalake`), que no necesita una JVM: así Spark, Airflow y
Streamlit leen y escriben las mismas tablas desde contenedores distintos.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake

RAIZ = Path(os.environ.get("TURBOFAN_LAGO", "/lago"))

TABLAS = {
    "bronze_telemetria": "bronze/telemetria",        # cada evento tal como llegó del bus
    "bronze_historico": "bronze/historico",          # carga inicial del .h5
    "silver_caracteristicas": "silver/caracteristicas",  # vector de 74 por (unidad, ciclo) y lote
    "gold_pronosticos": "gold/pronosticos",          # mediana e intervalo calibrado
    "gold_alertas": "gold/alertas",                  # disparos del agente
    "obs_latencias": "observabilidad/latencias",     # una fila por evento: emisión y publicación
    "obs_corridas": "observabilidad/corridas",       # una fila por corrida del experimento
    "obs_eventos": "observabilidad/eventos",         # reinicios, cambios de modelo: lo que pasa al sistema
}


def ruta(nombre: str) -> str:
    return str(RAIZ / TABLAS[nombre])


def anexar(nombre: str, df: pd.DataFrame, particion: list[str] | None = None) -> None:
    if df.empty:
        return
    write_deltalake(ruta(nombre), pa.Table.from_pandas(df, preserve_index=False),
                    mode="append", partition_by=particion, schema_mode="merge")


def leer(nombre: str, filtro=None) -> pd.DataFrame:
    p = ruta(nombre)
    if not (Path(p) / "_delta_log").exists():
        return pd.DataFrame()
    return DeltaTable(p).to_pandas(filters=filtro)


def borrar(nombre: str, predicado: str) -> int:
    """Borra las filas que cumplen `predicado` (SQL de delta-rs). Devuelve cuántas borró."""
    p = ruta(nombre)
    if not (Path(p) / "_delta_log").exists():
        return 0
    r = DeltaTable(p).delete(predicado)
    return int(r.get("num_deleted_rows", 0) or 0)
