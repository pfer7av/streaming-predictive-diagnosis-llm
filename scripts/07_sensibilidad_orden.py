"""Sensibilidad de las Fases 2 y 3 al orden de las columnas de características.

Con subsample = 0,9 y random_state fijo, la potenciación del gradiente es determinista
para un orden de columnas dado, pero cuando dos características inducen la misma
partición el desempate depende de su posición. Reordenar las mismas 74 columnas
cambia, por tanto, las predicciones. Este script mide cuánto: entrena el modelo
completo (tres cuantiles + CQR) con K permutaciones aleatorias de las columnas.

    python scripts/07_sensibilidad_orden.py --k 40 [--salida reports/reconstruccion]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from turbofan import conforme, metricas, modelo  # noqa: E402
from turbofan.datos import caracteristicas_por_ciclo, columnas_caracteristicas, etiqueta, leer_particion  # noqa: E402
from turbofan.paths import load_config, reports_dir, subset_path  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=40)
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--salida", type=Path, default=None)
    args = ap.parse_args()
    cfg = load_config()["design"]
    r_max, alpha = float(cfg["r_max"]), float(cfg["alpha"])
    ruta = subset_path("accuracy")
    dev = caracteristicas_por_ciclo(leer_particion(ruta, "dev"))
    test = caracteristicas_por_ciclo(leer_particion(ruta, "test"))
    ent = dev[dev.unit.isin(modelo.UNIDADES_ENTRENAMIENTO)]
    cal = dev[dev.unit.isin(modelo.UNIDADES_CALIBRACION)]
    base = columnas_caracteristicas()
    rng = np.random.default_rng(args.semilla)
    filas = []
    for k in range(args.k + 1):
        cols = base if k == 0 else list(rng.permutation(base))
        ms = modelo.entrenar(ent[cols].to_numpy(), etiqueta(ent.RUL, r_max))
        pc = modelo.predecir(ms, cal[cols].to_numpy())
        q = conforme.correccion(conforme.puntajes(etiqueta(cal.RUL, r_max), pc["lo"], pc["hi"]), alpha)
        pt = modelo.predecir(ms, test[cols].to_numpy())
        y = etiqueta(test.RUL, r_max)
        lo, hi = conforme.intervalo(pt["lo"], pt["hi"], q)
        filas.append({"permutacion": k, "RMSE": metricas.rmse(y, pt["med"]), "PICP": metricas.picp(y, lo, hi),
                      "PICP_sin_calibrar": metricas.picp(y, pt["lo"], pt["hi"]), "MPIW": metricas.mpiw(lo, hi), "Q": q})
        print(f"{k:3d}  RMSE {filas[-1]['RMSE']:.3f}  PICP {filas[-1]['PICP']:.3f}", flush=True)
    df = pd.DataFrame(filas)
    salida = args.salida or reports_dir()
    salida.mkdir(parents=True, exist_ok=True)
    df.to_csv(salida / "07_sensibilidad_orden.csv", index=False)
    perm = df[df.permutacion > 0]
    res = {"k": args.k, "semilla": args.semilla}
    for c in ("RMSE", "PICP", "PICP_sin_calibrar", "MPIW"):
        v = perm[c].to_numpy()
        res[c] = {"media": float(v.mean()), "de": float(v.std(ddof=1)), "min": float(v.min()),
                  "p05": float(np.percentile(v, 5)), "p95": float(np.percentile(v, 95)), "max": float(v.max())}
    (salida / "07_sensibilidad_orden.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
