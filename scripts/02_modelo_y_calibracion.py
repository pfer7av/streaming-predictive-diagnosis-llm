"""Fases 2 y 3 — Modelo de pronóstico de vida remanente y calibración conforme.

Reconstrucción (2026-11-17) del script perdido con el servidor el 2026-11-16 (D-18).
La definición del modelo vive en src/turbofan/modelo.py y la de las características en
src/turbofan/datos.py; este script solo las ejecuta y escribe las salidas.

    python scripts/02_modelo_y_calibracion.py [--salida reports] [--modelo models/modelo.joblib]

Muestra: 74 características por ciclo de vuelo. Partición por unidad: entrenamiento
2, 5, 10, 16; calibración 18, 20; prueba 11, 14, 15. Tres GradientBoostingRegressor
cuantílicos (0,05 / 0,50 / 0,95), 300 iteraciones, profundidad 3, tasa 0,05,
subsample 0,9, random_state=0. Corrección conforme CQR con α = 0,10.

Desde D-33 la variante adoptada es CV+ por unidad sobre las seis unidades de desarrollo, con
las señales expresadas como residuo respecto del estado sano (Lövberg, 2021); las demás se
conservan como comparación.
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

from turbofan import metricas, modelo  # noqa: E402
from turbofan.datos import caracteristicas_por_ciclo, leer_particion  # noqa: E402
from turbofan.paths import load_config, reports_dir, subset_path  # noqa: E402


TRAMOS = [-1, 10, 20, 30, 45, 60, 72]
ETIQ = ["0–10", "10–20", "20–30", "30–45", "45–60", "60–72"]


def comparar_variantes(pred, variantes, salida) -> None:
    """Cobertura y amplitud por tramo de vida remanente real para cada variante del
    intervalo, y comportamiento del criterio de aviso (límite superior < umbral)."""
    import numpy as np
    y = pred.y.to_numpy()
    tramo = pd.cut(y, TRAMOS, labels=ETIQ)
    filas, resumen = [], []
    umbral = float(load_config()["diagnostico"]["umbral_alerta_ciclos"])
    for nombre, (lo, hi) in variantes.items():
        dentro = (y >= lo) & (y <= hi)
        for t in ETIQ:
            s = np.asarray(tramo == t)
            filas.append({"variante": nombre, "tramo": t, "n": int(s.sum()),
                          "PICP": float(dentro[s].mean()), "MPIW": float((hi - lo)[s].mean())})
        aviso = hi < umbral
        primero = {}
        for u in sorted(pred.unit.unique()):
            su = np.asarray(pred.unit == u)
            a = aviso[su]
            primero[str(int(u))] = float(y[su][np.argmax(a)]) if a.any() else None
        anticip = [v for v in primero.values() if v is not None]
        por_clase = {str(int(fc)): float(dentro[np.asarray(pred.Fc == fc)].mean()) for fc in sorted(pred.Fc.unique())}
        resumen.append({"variante": nombre, "PICP": float(dentro.mean()), "MPIW": float((hi - lo).mean()),
                        "PICP_0_10": float(dentro[np.asarray(tramo == "0–10")].mean()), "PICP_por_clase": por_clase,
                        "avisos": int(aviso.sum()), "avisos_con_RUL_bajo_umbral": int((aviso & (y < umbral)).sum()),
                        "ciclos_con_RUL_bajo_umbral": int((y < umbral).sum()),
                        "unidades_avisadas": len(anticip), "unidades": len(primero),
                        "RUL_real_en_primer_aviso": primero,
                        "anticipacion_media_ciclos": float(np.mean(anticip)) if anticip else None})
    pd.DataFrame(filas).to_csv(salida / "02_cobertura_por_tramo.csv", index=False)
    (salida / "02_variantes_intervalo.json").write_text(json.dumps(
        {"umbral": umbral, "variantes": resumen}, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, default=None, help="carpeta de salida (por defecto reports/)")
    ap.add_argument("--modelo", type=Path, default=None, help="guarda el modelo congelado (joblib)")
    args = ap.parse_args()
    t0 = time.time()
    cfg = load_config()["design"]
    r_max, alpha = float(cfg["r_max"]), float(cfg["alpha"])
    ruta = subset_path("accuracy")
    salida = args.salida or reports_dir()
    salida.mkdir(parents=True, exist_ok=True)

    obs_dev, obs_test = leer_particion(ruta, "dev"), leer_particion(ruta, "test")
    dev, test = caracteristicas_por_ciclo(obs_dev), caracteristicas_por_ciclo(obs_test)
    # variante adoptada (D-33): CV+ por unidad sobre residuos respecto del estado sano
    paquete = modelo.ajustar_cvplus_normalizado(obs_dev, r_max, alpha)
    pred, m = modelo.evaluar_normalizado(paquete, obs_test, r_max)
    del obs_dev, obs_test
    # tercera variante (D-32): CV+ por unidad sobre las señales sin normalizar
    paq_cv = modelo.ajustar_cvplus(dev, r_max, alpha)
    pred_v, m_v = modelo.evaluar(paq_cv["modelos"], paq_cv["Q"], test, r_max)
    # variantes anteriores, con el modelo de cuatro unidades y calibración en 18 y 20 (D-31)
    paq4 = modelo.ajustar_completo(dev, r_max, alpha)
    pred_r, m_r = modelo.evaluar(paq4["modelos"], paq4["Q"], test, r_max)        # residuo
    pred_c, m_c = modelo.evaluar(paq4["modelos"], paq4["Q_cqr"], test, r_max)    # CQR
    for o in (pred_v, pred_r, pred_c):
        assert (o.unit.to_numpy() == pred.unit.to_numpy()).all() and (o.cycle.to_numpy() == pred.cycle.to_numpy()).all()
    pred["lo_crudo"], pred["hi_crudo"] = pred_c.lo_crudo.to_numpy(), pred_c.hi_crudo.to_numpy()
    pred["lo_cqr"], pred["hi_cqr"] = pred_c.lo.to_numpy(), pred_c.hi.to_numpy()
    pred["lo_res4"], pred["hi_res4"] = pred_r.lo.to_numpy(), pred_r.hi.to_numpy()
    pred["lo_cv"], pred["hi_cv"] = pred_v.lo.to_numpy(), pred_v.hi.to_numpy()
    pred["pred_4u"], pred["pred_cv"] = pred_c.pred.to_numpy(), pred_v.pred.to_numpy()

    pred.drop(columns=["lo_crudo", "hi_crudo"]).to_csv(salida / "02_predicciones_test.csv", index=False)
    comparar_variantes(pred, {"CQR (primera variante)": (pred.lo_cqr.to_numpy(), pred.hi_cqr.to_numpy()),
                              "Residuo, cuatro unidades (segunda variante)": (pred.lo_res4.to_numpy(), pred.hi_res4.to_numpy()),
                              "CV+ por unidad (tercera variante)": (pred.lo_cv.to_numpy(), pred.hi_cv.to_numpy()),
                              "CV+ con normalización al estado sano (adoptada)": (pred.lo.to_numpy(), pred.hi.to_numpy())}, salida)
    filas = []
    for fc, g in pred.groupby("Fc"):
        filas.append({"clase_vuelo": int(fc), "unidades": str(sorted(g.unit.astype(int).unique().tolist())),
                      "n_ciclos": len(g), "RMSE": metricas.rmse(g.y, g.pred),
                      "PICP_calibrado": metricas.picp(g.y, g.lo, g.hi),
                      "PICP_sin_calibrar": metricas.picp(g.y, g.lo_crudo, g.hi_crudo),
                      "MPIW_calibrado": metricas.mpiw(g.lo, g.hi),
                      "PICP_CQR": metricas.picp(g.y, g.lo_cqr, g.hi_cqr),
                      "PICP_RES4": metricas.picp(g.y, g.lo_res4, g.hi_res4),
                      "PICP_CVplus": metricas.picp(g.y, g.lo_cv, g.hi_cv),
                      "RMSE_CVplus": metricas.rmse(g.y, g.pred_cv)})
    pd.DataFrame(filas).to_csv(salida / "02_por_clase_vuelo.csv", index=False)

    resumen = {
        "subconjunto": ruta.name, "R_max": r_max, "alpha": alpha, "cobertura_nominal": 1 - alpha,
        "n_caracteristicas": len(paquete["columnas"]),
        "unidades_entrenamiento": paquete["unidades"], "unidades_calibracion": paquete["unidades"],
        "unidades_entrenamiento_4u": modelo.UNIDADES_ENTRENAMIENTO, "unidades_calibracion_4u": modelo.UNIDADES_CALIBRACION,
        "n_train": paquete["n_train"], "n_calib": paquete["n_calib"], "n_test": len(test),
        "n_train_4u": paq4["n_train"], "n_calib_4u": paq4["n_calib"],
        "FASE2_RMSE_ciclos": m["RMSE"], "FASE2_puntaje_asimetrico": m["puntaje_asimetrico"],
        "FASE3_correccion_conforme_Q": m_r["Q"], "FASE3_PICP_calibrado": m["PICP"],
        "FASE3_PICP_sin_calibrar": m_c["PICP_sin_calibrar"], "FASE3_MPIW_calibrado": m["MPIW"],
        "FASE3_MPIW_sin_calibrar": m_c["MPIW_sin_calibrar"], "FASE3_metodo": "cvplus_normalizado_estado_sano",
        "FASE3_CVplus_PICP": m_v["PICP"], "FASE3_CVplus_MPIW": m_v["MPIW"], "FASE2_RMSE_CVplus": m_v["RMSE"],
        "normalizacion": {"referencia": "primeros 10 ciclos de las unidades de entrenamiento de cada pliegue", "modelo": "Ridge sobre polinomio de grado 3 de W"},
        "FASE3_CQR_Q": m_c["Q"], "FASE3_CQR_PICP": m_c["PICP"], "FASE3_CQR_MPIW": m_c["MPIW"],
        "FASE3_RES4_q": m_r["Q"], "FASE3_RES4_PICP": m_r["PICP"], "FASE3_RES4_MPIW": m_r["MPIW"],
        "FASE2_RMSE_4unidades": m_c["RMSE"], "n_residuos_cvplus": int(sum(len(v) for v in paquete["Q"]["residuos"].values())),
        "segundos_ejecucion": round(time.time() - t0, 1),
    }
    (salida / "02_resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.modelo:
        args.modelo.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(paquete, args.modelo)
    print(json.dumps({k: resumen[k] for k in ("FASE2_RMSE_ciclos", "FASE3_PICP_calibrado",
                                              "FASE3_correccion_conforme_Q", "n_train", "n_calib", "n_test")}, indent=2))


if __name__ == "__main__":
    main()
