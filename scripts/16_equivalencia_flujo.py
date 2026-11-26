#!/usr/bin/env python3
"""
Equivalencia entre el pronóstico fuera de línea y el del procesador en streaming (D-33).

Reproduce los 1,25 millones de eventos de prueba en lotes de un segundo a 6000 ev/s con
`flujo.Procesador` y el paquete congelado, y compara el pronóstico final de cada ciclo con
`02_predicciones_test.csv`. Mide además el costo de cómputo por lote del procesador.

    python scripts/16_equivalencia_flujo.py --modelo models/modelo.joblib [carpeta_de_salida]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from turbofan.datos import ENTRADAS, leer_particion  # noqa: E402
from turbofan.flujo import Procesador  # noqa: E402
from turbofan.paths import REPO_ROOT, subset_path  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", type=Path, required=True)
    ap.add_argument("salida", type=Path, nargs="?", default=REPO_ROOT / "reports" / "reconstruccion")
    ap.add_argument("--lote", type=int, default=6000)
    a = ap.parse_args()
    paq = joblib.load(a.modelo)
    obs = leer_particion(subset_path("accuracy"), "test")
    ref = pd.read_csv(a.salida / "02_predicciones_test.csv")
    proc = Procesador(paq["modelos"], paq["Q"], paq.get("normalizadores"))
    u, c, f, x = obs.unit.to_numpy(), obs.cycle.to_numpy(), obs.Fc.to_numpy(), obs[ENTRADAS].to_numpy()
    fin, tiempos = {}, []
    for i in range(0, len(u), a.lote):
        t = time.perf_counter()
        pub = proc.procesar(u[i:i + a.lote], c[i:i + a.lote], f[i:i + a.lote], x[i:i + a.lote])
        tiempos.append(time.perf_counter() - t)
        for r in pub:
            fin[(r[0], r[1])] = r[2:]
    g = pd.DataFrame([(k[0], k[1], *v) for k, v in fin.items()], columns=["unit", "cycle", "pred", "lo", "hi"]) \
        .merge(ref, on=["unit", "cycle"], suffixes=("", "_ref"))
    t = pd.Series(tiempos) * 1000
    r = {"eventos": int(len(u)), "lotes": len(tiempos), "eventos_por_lote": a.lote, "ciclos_comparados": int(len(g)),
         "ciclos_referencia": int(len(ref)),
         "max_dif_pronostico": float((g.pred - g.pred_ref).abs().max()),
         "max_dif_limite_inferior": float((g.lo - g.lo_ref).abs().max()),
         "max_dif_limite_superior": float((g.hi - g.hi_ref).abs().max()),
         "ms_por_lote_media": float(t.mean()), "ms_por_lote_p95": float(t.quantile(.95)),
         "us_por_evento": float(1e6 * sum(tiempos) / len(u)),
         "normalizado": bool(paq.get("normalizadores"))}
    (a.salida / "16_equivalencia_flujo.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(r, indent=2))


if __name__ == "__main__":
    main()
