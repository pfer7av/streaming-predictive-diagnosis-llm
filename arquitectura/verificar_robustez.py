"""Verifica las pruebas de robustez: falla inducida del consumidor y cambio de modelo en caliente.

    docker compose run --rm --entrypoint python experimento /app/arquitectura/verificar_robustez.py

Toma la ejecución más reciente de cada prueba (falla_continuo__*, cambio_continuo__*) y la
compara con la corrida continua de referencia sin perturbaciones más reciente que tenga los
pronósticos completos. Escribe reports/arquitectura/05_robustez.json.

Criterios (especificaciones EF-07/ED-07 y EF-10/ED-08 del Capítulo II):
  * cada evento emitido aparece exactamente una vez en bronze y en el registro de latencias;
  * el pronóstico final de cada ciclo coincide con el de la referencia;
  * durante el cambio de modelo no hay interrupción de la publicación.
"""

from __future__ import annotations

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


def ultima(prefijo: str, corr: pd.DataFrame) -> str | None:
    c = corr[corr.corrida.str.startswith(prefijo + "__")].sort_values("ts_fin")
    return c.corrida.iloc[-1] if len(c) else None


def finales(corrida: str) -> pd.DataFrame:
    g = lago.leer("gold_pronosticos", filtro=[("corrida", "=", corrida)])
    return g.sort_values("ts_publicacion").groupby(["unit", "cycle"]).tail(1)


def completitud(corrida: str, n_esperado: int) -> dict:
    lat = lago.leer("obs_latencias", filtro=[("corrida", "=", corrida)])
    br = lago.leer("bronze_telemetria", filtro=[("corrida", "=", corrida)])
    return {"emitidos": n_esperado, "latencias_filas": len(lat), "latencias_unicos": int(lat.i.nunique()),
            "bronze_filas": len(br), "bronze_unicos": int(br.i.nunique()),
            "duplicados": int(len(lat) - lat.i.nunique()) + int(len(br) - br.i.nunique()),
            "perdidos": int(n_esperado - lat.i.nunique()),
            "lat_p95_ms": float(np.percentile(lat.latencia_ms, 95)), "lat_max_ms": float(lat.latencia_ms.max())}, lat


def comparar(corrida: str, ref: str, y: pd.DataFrame) -> dict:
    a, b = finales(corrida), finales(ref)
    m = a.merge(b, on=["unit", "cycle"], suffixes=("", "_ref")).merge(y, on=["unit", "cycle"])
    return {"ciclos_comparados": len(m),
            "max_dif_pred": float((m.pred - m.pred_ref).abs().max()),
            "max_dif_intervalo": float(np.maximum((m.lo - m.lo_ref).abs(), (m.hi - m.hi_ref).abs()).max()),
            "RMSE": metricas.rmse(m.y, m.pred), "RMSE_ref": metricas.rmse(m.y, m.pred_ref)}


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    corr = lago.leer("obs_corridas")
    ev = lago.leer("obs_eventos")
    obs = leer_particion(subset_path("accuracy"), "test")
    r_max = float(load_config()["design"]["r_max"])
    y = obs.groupby(["unit", "cycle"]).RUL.first().reset_index()
    y["y"] = etiqueta(y.RUL, r_max)
    ciclos = obs[["unit", "cycle"]].drop_duplicates().head(80)
    n = int(len(obs.merge(ciclos, on=["unit", "cycle"])))

    # referencia: la corrida continua sin perturbar más reciente con pronósticos completos (≥ 80 ciclos)
    ref = None
    for c in corr[corr.corrida.str.startswith("continuo__")].sort_values("ts_fin", ascending=False).corrida:
        if len(finales(c)) >= 80:
            ref = c
            break
    res = {"referencia": ref}

    falla = ultima("falla_continuo", corr)
    if falla:
        comp, lat = completitud(falla, n)
        e = ev[ev.corrida == falla].sort_values("ts")
        t_f = float(e[e.evento == "falla_inducida"].ts.iloc[0])
        pub = np.sort(lat.ts_publicacion.unique())
        despues = pub[pub > t_f]
        comp["interrupcion_s"] = float(despues[0] - t_f) if len(despues) else None
        comp["lat_max_tras_falla_ms"] = float(lat[lat.ts_publicacion > t_f].latencia_ms.max())
        res["falla"] = {"corrida": falla, **comp, **comparar(falla, ref, y)}

    cambio = ultima("cambio_continuo", corr)
    if cambio:
        comp, lat = completitud(cambio, n)
        e = ev[ev.corrida == cambio].sort_values("ts")
        t_a = float(e[e.evento == "alias_movido"].ts.iloc[0])
        g = lago.leer("gold_pronosticos", filtro=[("corrida", "=", cambio)])
        versiones = g.modelo_version.value_counts().to_dict()
        v_ini = g.sort_values("ts_publicacion").modelo_version.iloc[0]
        nuevas = g[g.modelo_version != v_ini]
        pub = np.sort(lat.ts_publicacion.unique())
        huecos = np.diff(pub)
        cerca = (pub[1:] > t_a - 30) & (pub[1:] < t_a + 30)
        comp.update({"versiones_publicadas": {str(k): int(v) for k, v in versiones.items()},
                     "demora_cambio_s": float(nuevas.ts_publicacion.min() - t_a) if len(nuevas) else None,
                     "hueco_max_alrededor_s": float(huecos[cerca].max()) if cerca.any() else None,
                     "hueco_mediano_s": float(np.median(huecos)),
                     "hueco_max_total_s": float(huecos.max()),
                     "p95_10s_tras_cambio_ms": float(np.percentile(
                         lat[(lat.ts_publicacion > t_a) & (lat.ts_publicacion < t_a + 10)].latencia_ms, 95))})
        res["cambio"] = {"corrida": cambio, **comp}

    (SALIDA / "05_robustez.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
