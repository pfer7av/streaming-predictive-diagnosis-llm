#!/usr/bin/env python3
"""
Análisis físico de la degradación en DS02: qué componentes del motor se degradan y cómo
se manifiesta esa degradación en los sensores, a condiciones de vuelo comparables.

1. Parámetros de salud (matriz T del conjunto): modificadores de eficiencia y de capacidad
   de flujo de los cinco componentes rotativos, al inicio y al final de cada unidad.
2. Firma en los sensores: para cada una de las 14 señales físicas se ajusta un modelo de su
   valor en función de la condición de vuelo (alt, Mach, TRA, T2) con los ciclos de estado
   sano (hs = 1); el residuo es lo que la condición de vuelo no explica. Se compara el
   residuo medio de los primeros y de los últimos cinco ciclos de cada unidad.

    python3 scripts/11_analisis_motor.py [carpeta_de_salida]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from turbofan.datos import W_VARS, XS_VARS  # noqa: E402
from turbofan.paths import REPO_ROOT, subset_path  # noqa: E402


def nombres(f, clave):
    return [x.decode().strip() if isinstance(x, bytes) else str(x).strip() for x in np.array(f[f"{clave}_var"]).ravel()]


def leer(f, part):
    A = pd.DataFrame(np.array(f[f"A_{part}"], dtype=np.float32), columns=nombres(f, "A"))
    W = pd.DataFrame(np.array(f[f"W_{part}"], dtype=np.float32), columns=nombres(f, "W"))
    X = pd.DataFrame(np.array(f[f"X_s_{part}"], dtype=np.float32), columns=nombres(f, "X_s"))
    T = pd.DataFrame(np.array(f[f"T_{part}"], dtype=np.float32), columns=nombres(f, "T"))
    A["unit"] = A["unit"].astype(int)
    tg = pd.concat([A[["unit"]], T], axis=1).groupby("unit")
    salud = (tg.last() - tg.first()).reset_index().assign(particion=part)
    return pd.concat([A, W, X], axis=1), salud


def main() -> None:
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "reports" / "reconstruccion"
    salida.mkdir(parents=True, exist_ok=True)
    with h5py.File(subset_path("accuracy"), "r") as f:
        (d1, s1), (d2, s2) = leer(f, "dev"), leer(f, "test")
        tvars = nombres(f, "T")
    d = pd.concat([d1, d2], ignore_index=True); del d1, d2

    # 1. parámetros de salud
    salud = pd.concat([s1, s2], ignore_index=True)
    salud.to_csv(salida / "11_parametros_salud.csv", index=False)

    # 2. firma en los sensores a condición de vuelo comparable
    rng = np.random.default_rng(0)
    sano = d[d.hs == 1]
    idx = rng.choice(len(sano), size=min(400_000, len(sano)), replace=False)
    filas = []
    ciclo_max = d.groupby("unit").cycle.transform("max")
    primeros = d.cycle <= 5
    ultimos = d.cycle > ciclo_max - 5
    for s in XS_VARS:
        m = HistGradientBoostingRegressor(max_iter=200, random_state=0).fit(
            sano[W_VARS].to_numpy()[idx], sano[s].to_numpy()[idx])
        res = d[s].to_numpy() - m.predict(d[W_VARS].to_numpy())
        r = pd.DataFrame({"unit": d.unit, "res": res})
        a = r[primeros].groupby("unit").res.mean()
        b = r[ultimos].groupby("unit").res.mean()
        delta = (b - a)
        filas.append({"sensor": s, "delta_medio": float(delta.mean()), "delta_min": float(delta.min()),
                      "delta_max": float(delta.max()), "unidades_que_suben": int((delta > 0).sum()),
                      "desv_residuo_sano": float(np.std(res[d.hs.to_numpy() == 1])),
                      "delta_en_desviaciones": float(delta.mean() / np.std(res[d.hs.to_numpy() == 1]))})
        print(f"{s:5s} Δ = {delta.mean():9.3f}  ({(delta > 0).sum()} de {len(delta)} suben)", flush=True)
    firma = pd.DataFrame(filas)
    firma.to_csv(salida / "11_firma_sensores.csv", index=False)
    modos = {}
    for r in salud.itertuples():
        lpt = abs(r.LPT_eff_mod) > 1e-3 or abs(r.LPT_flow_mod) > 1e-3
        modos[str(int(r.unit))] = "HPT y LPT" if lpt else "HPT"
    (salida / "11_analisis_motor.json").write_text(json.dumps(
        {"modos_por_unidad": modos, "componentes_sin_degradacion":
         [t for t in tvars if (salud[t].abs() < 1e-6).all()]}, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
