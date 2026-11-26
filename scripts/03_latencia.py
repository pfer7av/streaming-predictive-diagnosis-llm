"""Fase 1 — Latencia de predicción: camino continuo frente a lotes de periodo P.

Reconstrucción (2026-11-17) del script perdido con el servidor. La latencia es una
medición temporal: se reproduce estadísticamente, no bit a bit. Lo que debe
reproducirse es la estructura —M10, E[Λ] = P/2 + δ, con error pequeño— y el orden de
magnitud de I₁; los valores absolutos caracterizan la máquina.

    python scripts/03_latencia.py --modelo models/modelo.joblib [--ciclos 80] [--tasa 6000]

Requiere el modelo congelado que guarda 02_modelo_y_calibracion.py --modelo.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from turbofan.datos import ENTRADAS, leer_particion  # noqa: E402
from turbofan.flujo import reproducir  # noqa: E402
from turbofan.paths import reports_dir, subset_path  # noqa: E402


def eventos(n_ciclos: int):
    obs = leer_particion(subset_path("accuracy"), "test")
    ciclos = obs[["unit", "cycle"]].drop_duplicates().head(n_ciclos)
    sel = obs.merge(ciclos, on=["unit", "cycle"], how="inner")
    return (sel.unit.to_numpy(), sel.cycle.to_numpy(), sel.Fc.to_numpy(),
            np.ascontiguousarray(sel[ENTRADAS].to_numpy()))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", type=Path, required=True)
    ap.add_argument("--ciclos", type=int, default=80)
    ap.add_argument("--tasa", type=float, default=6000.0)
    ap.add_argument("--periodos", type=float, nargs="+", default=[1.0, 5.0, 20.0])
    ap.add_argument("--salida", type=Path, default=None)
    args = ap.parse_args()
    salida = args.salida or reports_dir()
    salida.mkdir(parents=True, exist_ok=True)

    m = joblib.load(args.modelo)
    u, c, fc, x = eventos(args.ciclos)
    print(f"{len(u)} eventos de {args.ciclos} ciclos a {args.tasa:g} ev/s", flush=True)

    corridas = []
    for p in [0.0] + args.periodos:
        r = reproducir(u, c, fc, x, m["modelos"], m["Q"], args.tasa, p, normalizadores=m.get("normalizadores"))
        corridas.append(r)
        print(f"  {r.configuracion:<12} media {r.latencias_ms.mean():9.2f} ms  p95 {np.percentile(r.latencias_ms, 95):9.2f} ms"
              f"  {r.throughput:7.1f} ev/s", flush=True)

    delta = corridas[0].latencias_ms.mean()
    filas = []
    for r in corridas:
        lat = r.latencias_ms
        filas.append({
            "configuracion": r.configuracion, "periodo_s": r.periodo_s, "n_eventos": len(lat),
            "duracion_s": round(r.duracion_s, 2), "throughput_ev_s": round(r.throughput, 1),
            "lat_media_ms": round(lat.mean(), 2), "lat_p50_ms": round(np.percentile(lat, 50), 2),
            "lat_p95_ms": round(np.percentile(lat, 95), 2), "lat_p99_ms": round(np.percentile(lat, 99), 2),
            "M10_predicho_ms": round(r.periodo_s * 1000 / 2 + delta, 2),
            "razon_media_sobre_P": round(lat.mean() / (r.periodo_s * 1000), 3) if r.periodo_s else None,
        })
    pd.DataFrame(filas).to_csv(salida / "03_latencia.csv", index=False)

    cont, peor = corridas[0], corridas[-1]
    u_stat, p_val = mannwhitneyu(cont.latencias_ms, peor.latencias_ms, alternative="less")
    resumen = {
        "bus": "memory", "n_eventos": len(u), "tasa_objetivo_ev_s": args.tasa,
        "ciclos_reproducidos": args.ciclos,
        "I1_reduccion_relativa_p95": round(1 - np.percentile(cont.latencias_ms, 95) / np.percentile(peor.latencias_ms, 95), 4),
        "mann_whitney_U": float(u_stat), "mann_whitney_p": float(p_val),
        "comparacion": f"{cont.configuracion} vs {peor.configuracion}",
    }
    (salida / "03_resumen_latencia.json").write_text(json.dumps(resumen, indent=2), encoding="utf-8")
    print(json.dumps(resumen, indent=2))


if __name__ == "__main__":
    main()
