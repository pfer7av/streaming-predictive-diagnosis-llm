"""Exporta del lago Delta los resultados de una ejecución del experimento.

    docker compose run --rm --entrypoint python experimento /app/arquitectura/exportar.py [--sello AAAAMMDDTHHMMSS]

Sin --sello toma la ejecución más reciente. Escribe en reports/arquitectura/:

  03_precision_por_rama.csv   RMSE, puntaje y PICP de cada camino, con el pronóstico final
                              que cada uno publicó para cada ciclo (mide I₂ por rama)
  03_M10.csv                  latencia media medida frente a M10 = P/2 + δ, y el ajuste
                              ampliado P/2 + δ₀ + κ·P que añade el costo proporcional al lote
  03_latencias_<config>.csv.gz  la latencia de cada evento (para figuras y contrastes)
  03_resumen_arquitectura.json  todo lo anterior resumido, con I₁ … I_CG
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.environ.get("TURBOFAN_SRC", "/app/src"))

from turbofan import lago, metricas  # noqa: E402
from turbofan.datos import etiqueta, leer_particion  # noqa: E402
from turbofan.paths import REPO_ROOT, load_config, subset_path  # noqa: E402

SALIDA = REPO_ROOT / "reports" / "arquitectura"


def replicas() -> None:
    """Una fila por ejecución completa (las cuatro configuraciones): la variabilidad entre
    corridas es parte del resultado, no ruido que se descarta."""
    corr = lago.leer("obs_corridas")
    corr["sello"] = corr.corrida.str.split("__").str[-1]
    corr["config"] = corr.corrida.str.split("__").str[0]
    filas = []
    for sello, g in corr.groupby("sello"):
        g = g.set_index("config")
        if not {"continuo", "lotes_P1s", "lotes_P5s", "lotes_P20s"} <= set(g.index):
            continue
        c, b20 = g.loc["continuo"], g.loc["lotes_P20s"]
        f = {"sello": sello, "p95_continuo_ms": c.lat_p95_ms, "media_continuo_ms": c.lat_media_ms,
             "p99_continuo_ms": c.lat_p99_ms, "p95_P20_ms": b20.lat_p95_ms,
             "I1": 1 - c.lat_p95_ms / b20.lat_p95_ms, "n_eventos": int(c.n_eventos)}
        for cfg_, P in (("lotes_P1s", 1), ("lotes_P5s", 5), ("lotes_P20s", 20)):
            m10 = P * 500 + c.lat_media_ms
            f[f"media_P{P}_ms"] = g.loc[cfg_].lat_media_ms
            f[f"error_M10_P{P}"] = (g.loc[cfg_].lat_media_ms - m10) / m10
        filas.append(f)
    df = pd.DataFrame(filas).sort_values("sello")
    df.to_csv(SALIDA / "03_replicas.csv", index=False)
    res = {"n_replicas": len(df), "sellos": df.sello.tolist()}
    for k in ("I1", "p95_continuo_ms", "p95_P20_ms", "media_continuo_ms"):
        v = df[k].to_numpy()
        res[k] = {"mediana": float(np.median(v)), "min": float(v.min()), "max": float(v.max()),
                  "fraccion_I1_ge_090": float((df.I1 >= 0.90).mean()) if k == "I1" else None}
    (SALIDA / "03_resumen_replicas.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(df.round(4).to_string(index=False)); print(json.dumps(res, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sello", default=None)
    ap.add_argument("--replicas", action="store_true", help="resume todas las ejecuciones completas del lago")
    args = ap.parse_args()
    if args.replicas:
        SALIDA.mkdir(parents=True, exist_ok=True)
        return replicas()
    SALIDA.mkdir(parents=True, exist_ok=True)
    cfg = load_config()
    r_max, alpha = float(cfg["design"]["r_max"]), float(cfg["design"]["alpha"])

    corr = lago.leer("obs_corridas")
    corr["sello"] = corr.corrida.str.split("__").str[-1]
    sello = args.sello or corr.sort_values("ts_fin").sello.iloc[-1]
    corr = corr[corr.sello == sello].sort_values("periodo_s")
    print(f"ejecución {sello}: {corr.corrida.tolist()}")

    obs = leer_particion(subset_path("accuracy"), "test")
    y = obs.groupby(["unit", "cycle"]).RUL.first().reset_index()
    y["y"] = etiqueta(y.RUL, r_max)

    filas = []
    for r in corr.itertuples():
        g = lago.leer("gold_pronosticos", filtro=[("corrida", "=", r.corrida)])
        fin = g.sort_values("ts_publicacion").groupby(["unit", "cycle"]).tail(1).merge(y, on=["unit", "cycle"])
        filas.append({"configuracion": r.corrida.split("__")[0], "periodo_s": r.periodo_s, "ciclos": len(fin),
                      "RMSE": metricas.rmse(fin.y, fin.pred), "puntaje_asimetrico": metricas.puntaje_asimetrico(fin.y, fin.pred),
                      "PICP": metricas.picp(fin.y, fin.lo, fin.hi), "MPIW": metricas.mpiw(fin.lo, fin.hi)})
        lat = lago.leer("obs_latencias", filtro=[("corrida", "=", r.corrida)])
        lat[["i", "latencia_ms"]].sort_values("i").to_csv(SALIDA / f"03_latencias_{filas[-1]['configuracion']}.csv.gz",
                                                         index=False, compression="gzip")
    prec = pd.DataFrame(filas)
    base = prec.iloc[0]
    prec["I2_frente_al_continuo"] = 1 - (prec.RMSE - base.RMSE).abs() / prec.RMSE
    prec.to_csv(SALIDA / "03_precision_por_rama.csv", index=False)

    m10 = corr[["corrida", "periodo_s", "lat_media_ms", "lat_p95_ms"]].copy()
    delta = float(m10.lat_media_ms.iloc[0])
    m10["M10_ms"] = m10.periodo_s * 500 + delta
    m10["error_M10"] = (m10.lat_media_ms - m10.M10_ms) / m10.M10_ms
    lot = m10[m10.periodo_s > 0]
    # ajuste ampliado: Λ − P/2 = δ₀ + κ·P (mínimos cuadrados sobre los periodos medidos)
    A = np.c_[np.ones(len(lot)), lot.periodo_s * 1000]
    (d0, kappa), *_ = np.linalg.lstsq(A, lot.lat_media_ms - lot.periodo_s * 500, rcond=None)
    m10["ampliado_ms"] = m10.periodo_s * 500 + d0 + kappa * m10.periodo_s * 1000
    m10.to_csv(SALIDA / "03_M10.csv", index=False)

    i1 = 1 - corr.lat_p95_ms.iloc[0] / corr.lat_p95_ms.iloc[-1]
    i2 = float(prec.I2_frente_al_continuo.iloc[1:].min())
    i3 = 1 - abs(float(base.PICP) - (1 - alpha)) / (1 - alpha)
    f4 = os.environ.get("I4")
    w = cfg["indice"]["pesos"]
    res = {"sello": sello, "I1": round(i1, 4), "I2_min_por_rama": round(i2, 4), "I3": round(i3, 4),
           "RMSE_por_rama": dict(zip(prec.configuracion, prec.RMSE.round(4))),
           "PICP_por_rama": dict(zip(prec.configuracion, prec.PICP.round(4))),
           "delta_ms": round(delta, 2), "M10_error_por_P": dict(zip(lot.periodo_s, lot.error_M10.round(3))),
           "ampliado_delta0_ms": round(float(d0), 1), "ampliado_kappa": round(float(kappa), 4),
           "cruce_5min_M10_s": round(2 * (300 - delta / 1000), 1),
           "cruce_5min_ampliado_s": round((300 - d0 / 1000) / (0.5 + kappa), 1)}
    if f4:
        i4 = float(f4)
        res["I4"] = i4
        res["I_CG"] = round(float(np.exp(sum(wk * np.log(v) for wk, v in zip(w, [i1, i2, i3, i4])))), 4)
    (SALIDA / "03_resumen_arquitectura.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(prec.round(4).to_string(index=False)); print(m10.round(3).to_string(index=False)); print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
