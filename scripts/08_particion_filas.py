"""Partición por filas frente a partición por unidad: cuánto optimismo evita el diseño.

El diseño exige separar entrenamiento y calibración por unidad de motor (D-03). Este script
mide qué pasa si se separan por ciclos al azar («por filas»): las mismas 309 / 137 muestras
de desarrollo, repartidas sin respetar la unidad, con K semillas.

Para cada partición reporta la corrección conforme Q, la cobertura y la amplitud sobre el
conjunto de prueba (unidades 11, 14, 15) y la cobertura «aparente»: la que vería quien
valida dentro del propio conjunto de calibración (calibra en una mitad, mide en la otra).

    python scripts/08_particion_filas.py --k 20 [--salida reports/final]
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


def evaluar(ent, cal, test, r_max, alpha, rng=None):
    cols = columnas_caracteristicas()
    ms = modelo.entrenar(ent[cols].to_numpy(), etiqueta(ent.RUL, r_max))
    pc = modelo.predecir(ms, cal[cols].to_numpy())
    yc = etiqueta(cal.RUL, r_max)
    e = conforme.puntajes(yc, pc["lo"], pc["hi"])
    q = conforme.correccion(e, alpha)
    pt = modelo.predecir(ms, test[cols].to_numpy())
    y = etiqueta(test.RUL, r_max)
    lo, hi = conforme.intervalo(pt["lo"], pt["hi"], q)
    # cobertura aparente: calibrar en una mitad del conjunto de calibración y medir en la otra
    idx = np.arange(len(cal))
    (rng or np.random.default_rng(0)).shuffle(idx)
    a, b = idx[: len(idx) // 2], idx[len(idx) // 2:]
    aparente = []
    for x, z in ((a, b), (b, a)):
        qa = conforme.correccion(e[x], alpha)
        aparente.append(metricas.picp(yc[z], pc["lo"][z] - qa, pc["hi"][z] + qa))
    return {"Q": q, "PICP_test": metricas.picp(y, lo, hi), "MPIW_test": metricas.mpiw(lo, hi),
            "PICP_aparente": float(np.mean(aparente)), "RMSE_test": metricas.rmse(y, pt["med"])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--salida", type=Path, default=None)
    args = ap.parse_args()
    cfg = load_config()["design"]
    r_max, alpha = float(cfg["r_max"]), float(cfg["alpha"])
    ruta = subset_path("accuracy")
    dev = caracteristicas_por_ciclo(leer_particion(ruta, "dev"))
    test = caracteristicas_por_ciclo(leer_particion(ruta, "test"))
    filas = [{"particion": "unidad", "semilla": 0,
              **evaluar(dev[dev.unit.isin(modelo.UNIDADES_ENTRENAMIENTO)], dev[dev.unit.isin(modelo.UNIDADES_CALIBRACION)],
                        test, r_max, alpha)}]
    n_ent = int(dev.unit.isin(modelo.UNIDADES_ENTRENAMIENTO).sum())
    for s in range(1, args.k + 1):
        rng = np.random.default_rng(s)
        perm = rng.permutation(len(dev))
        ent, cal = dev.iloc[np.sort(perm[:n_ent])], dev.iloc[np.sort(perm[n_ent:])]
        filas.append({"particion": "filas", "semilla": s, **evaluar(ent, cal, test, r_max, alpha, rng)})
        print(f"filas {s:2d}: Q {filas[-1]['Q']:.3f}  PICP test {filas[-1]['PICP_test']:.3f}  aparente {filas[-1]['PICP_aparente']:.3f}", flush=True)
    df = pd.DataFrame(filas)
    salida = args.salida or reports_dir()
    salida.mkdir(parents=True, exist_ok=True)
    df.to_csv(salida / "08_particion_filas.csv", index=False)
    u, f = df[df.particion == "unidad"].iloc[0], df[df.particion == "filas"]
    res = {"k": args.k, "unidad": {c: float(u[c]) for c in ("Q", "PICP_test", "MPIW_test", "PICP_aparente", "RMSE_test")},
           "filas": {c: {"media": float(f[c].mean()), "min": float(f[c].min()), "max": float(f[c].max())}
                     for c in ("Q", "PICP_test", "MPIW_test", "PICP_aparente", "RMSE_test")}}
    (salida / "08_particion_filas.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
