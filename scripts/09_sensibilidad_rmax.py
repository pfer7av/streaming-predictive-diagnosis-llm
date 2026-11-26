"""Sensibilidad del modelo y de la calibración al tope de la etiqueta, R_max.

El valor de diseño, 72 ciclos, es la mayor vida remanente al inicio de la degradación
observada en DS02 (D-08); el intervalo admisible es 40–72. Este script entrena y calibra
con cada tope y reporta error, cobertura y amplitud sobre la prueba, cada uno contra su
propia etiqueta y, para comparar, el error contra la etiqueta de diseño (R_max = 72).

    python scripts/09_sensibilidad_rmax.py [--valores 40 48 56 64 72] [--salida reports/final]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from turbofan import metricas, modelo  # noqa: E402
from turbofan.datos import caracteristicas_por_ciclo, etiqueta, leer_particion  # noqa: E402
from turbofan.paths import load_config, reports_dir, subset_path  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--valores", type=float, nargs="+", default=[40, 48, 56, 64, 72])
    ap.add_argument("--salida", type=Path, default=None)
    args = ap.parse_args()
    alpha = float(load_config()["design"]["alpha"])
    ruta = subset_path("accuracy")
    dev = caracteristicas_por_ciclo(leer_particion(ruta, "dev"))
    test = caracteristicas_por_ciclo(leer_particion(ruta, "test"))
    filas = []
    for r in args.valores:
        paquete = modelo.ajustar_completo(dev, r, alpha)
        pred, m = modelo.evaluar(paquete["modelos"], paquete["Q"], test, r)
        filas.append({"R_max": r, "RMSE": m["RMSE"], "PICP": m["PICP"], "MPIW": m["MPIW"], "Q": m["Q"],
                      "RMSE_contra_72": metricas.rmse(etiqueta(test.RUL, 72.0), pred.pred),
                      "fraccion_saturada": float((test.RUL >= r).mean())})
        print(filas[-1], flush=True)
    df = pd.DataFrame(filas)
    salida = args.salida or reports_dir()
    salida.mkdir(parents=True, exist_ok=True)
    df.to_csv(salida / "09_sensibilidad_rmax.csv", index=False)
    (salida / "09_sensibilidad_rmax.json").write_text(json.dumps(filas, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
