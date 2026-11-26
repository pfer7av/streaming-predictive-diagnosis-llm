"""Entrenamiento y calibración del modelo línea base (Fases 2 y 3), reutilizable.

Lo usan scripts/02_modelo_y_calibracion.py, el DAG de reentrenamiento de Airflow y el
de recalibración. Una sola definición del modelo para todo el sistema.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor

from turbofan import conforme, metricas
from turbofan.datos import columnas_caracteristicas, etiqueta

UNIDADES_ENTRENAMIENTO = [2, 5, 10, 16]
UNIDADES_CALIBRACION = [18, 20]
CUANTILES = {"lo": 0.05, "med": 0.50, "hi": 0.95}
HIPERPARAMETROS = dict(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.9, random_state=0)


def entrenar(X: np.ndarray, y: np.ndarray, hiper: dict | None = None) -> dict:
    h = {**HIPERPARAMETROS, **(hiper or {})}
    return {k: GradientBoostingRegressor(loss="quantile", alpha=q, **h).fit(X, y) for k, q in CUANTILES.items()}


def predecir(modelos: dict, X: np.ndarray) -> dict:
    return {k: m.predict(X) for k, m in modelos.items()}


def calibrar(modelos: dict, cal: pd.DataFrame, r_max: float, alpha: float, metodo: str = "residuo"):
    """Calibrador conforme. «residuo» (adoptado, D-31) devuelve {"metodo", "q", "r_max"};
    «cqr» (primera variante) devuelve la corrección Q sobre los cuantiles."""
    cols = columnas_caracteristicas()
    p = predecir(modelos, cal[cols].to_numpy())
    y = etiqueta(cal.RUL, r_max)
    if metodo == "cqr":
        return conforme.correccion(conforme.puntajes(y, p["lo"], p["hi"]), alpha)
    return {"metodo": "residuo", "q": conforme.correccion_residuo(y, p["med"], alpha), "r_max": r_max}


def evaluar(modelos: dict, q, test: pd.DataFrame, r_max: float) -> tuple[pd.DataFrame, dict]:
    cols = columnas_caracteristicas()
    p = predecir(modelos, test[cols].to_numpy())
    y = etiqueta(test.RUL, r_max)
    lo, hi = conforme.aplicar(p, q, r_max)
    med = conforme.central(p, q)
    pred = pd.DataFrame({"unit": test.unit.to_numpy(), "cycle": test.cycle.to_numpy(), "Fc": test.Fc.to_numpy(),
                         "y": y, "pred": med, "lo": lo, "hi": hi})
    pred["dentro"] = (pred.y >= pred.lo) & (pred.y <= pred.hi)
    crudo = "lo" in p and "hi" in p
    m = {"RMSE": metricas.rmse(y, med), "puntaje_asimetrico": metricas.puntaje_asimetrico(y, med),
         "PICP": metricas.picp(y, lo, hi),
         "PICP_sin_calibrar": metricas.picp(y, p["lo"], p["hi"]) if crudo else float("nan"),
         "MPIW": metricas.mpiw(lo, hi),
         "MPIW_sin_calibrar": metricas.mpiw(p["lo"], p["hi"]) if crudo else float("nan"),
         "Q": (q.get("q", float("nan")) if isinstance(q, dict) else q)}
    if crudo:
        pred = pred.assign(lo_crudo=p["lo"], hi_crudo=p["hi"])
    return pred, m


def ajustar_completo(dev: pd.DataFrame, r_max: float, alpha: float, hiper: dict | None = None) -> dict:
    cols = columnas_caracteristicas()
    ent = dev[dev.unit.isin(UNIDADES_ENTRENAMIENTO)]
    cal = dev[dev.unit.isin(UNIDADES_CALIBRACION)]
    modelos = entrenar(ent[cols].to_numpy(), etiqueta(ent.RUL, r_max), hiper)
    q = calibrar(modelos, cal, r_max, alpha)
    return {"modelos": modelos, "Q": q, "Q_cqr": calibrar(modelos, cal, r_max, alpha, "cqr"), "columnas": cols, "r_max": r_max, "alpha": alpha,
            "hiperparametros": {**HIPERPARAMETROS, **(hiper or {})}, "cuantiles": CUANTILES,
            "n_train": len(ent), "n_calib": len(cal)}


def ajustar_cvplus(dev: pd.DataFrame, r_max: float, alpha: float, hiper: dict | None = None) -> dict:
    """Variante adoptada (D-32): CV+ con pliegues por unidad de motor. Usa las seis unidades
    de desarrollo para entrenar y para calibrar: para cada unidad, un modelo de mediana
    entrenado con las otras cinco y los residuos absolutos de esa unidad fuera de muestra."""
    cols = columnas_caracteristicas()
    h = {**HIPERPARAMETROS, **(hiper or {})}
    modelos, residuos = {}, {}
    for u in sorted(dev.unit.unique()):
        ent, cal = dev[dev.unit != u], dev[dev.unit == u]
        m = GradientBoostingRegressor(loss="quantile", alpha=CUANTILES["med"], **h).fit(
            ent[cols].to_numpy(), etiqueta(ent.RUL, r_max))
        k = f"pliegue_u{int(u)}"
        modelos[k] = m
        residuos[k] = np.abs(etiqueta(cal.RUL, r_max) - m.predict(cal[cols].to_numpy()))
    cal = {"metodo": "cvplus", "alpha": alpha, "r_max": r_max, "residuos": residuos}
    return {"modelos": modelos, "Q": cal, "columnas": cols, "r_max": r_max, "alpha": alpha,
            "hiperparametros": h, "cuantiles": {"med": CUANTILES["med"]},
            "n_train": len(dev), "n_calib": len(dev), "unidades": sorted(int(u) for u in dev.unit.unique())}


def recalibrar_cvplus(paquete: dict, dev: pd.DataFrame) -> dict:
    """Recalcula los residuos fuera de muestra de cada pliegue sin reentrenar. `dev` son
    características por ciclo o, si el paquete normaliza (D-33), observaciones crudas."""
    from turbofan.datos import caracteristicas_por_ciclo
    cols = columnas_caracteristicas()
    r_max = paquete["r_max"]
    res = {}
    for k, m in paquete["modelos"].items():
        cal = dev[dev.unit == int(k.split("_u")[1])]
        if paquete.get("normalizadores"):
            cal = caracteristicas_por_ciclo(paquete["normalizadores"][k].aplicar_obs(cal))
        res[k] = np.abs(etiqueta(cal.RUL, r_max) - m.predict(cal[cols].to_numpy()))
    paquete["Q"] = {**paquete["Q"], "residuos": res}
    return paquete


def ajustar_cvplus_normalizado(obs_dev: pd.DataFrame, r_max: float, alpha: float, hiper: dict | None = None) -> dict:
    """Variante adoptada (D-33): CV+ por unidad sobre características de residuos respecto del
    estado sano. Cada pliegue tiene su propio normalizador, ajustado solo con sus unidades de
    entrenamiento, de modo que la unidad que calibra no interviene en ninguna parte del pliegue."""
    from turbofan.datos import NormalizadorSano, caracteristicas_por_ciclo
    cols = columnas_caracteristicas()
    h = {**HIPERPARAMETROS, **(hiper or {})}
    modelos, residuos, normalizadores = {}, {}, {}
    for u in sorted(obs_dev.unit.unique()):
        nz = NormalizadorSano().ajustar(obs_dev[obs_dev.unit != u])
        # las características se agregan por (unidad, ciclo): calcularlas sobre todo dev y
        # separar después da lo mismo y evita copiar las observaciones de entrenamiento
        f = caracteristicas_por_ciclo(nz.aplicar_obs(obs_dev))
        fe, fc = f[f.unit != u], f[f.unit == u]
        m = GradientBoostingRegressor(loss="quantile", alpha=CUANTILES["med"], **h).fit(
            fe[cols].to_numpy(), etiqueta(fe.RUL, r_max))
        k = f"pliegue_u{int(u)}"
        modelos[k], normalizadores[k] = m, nz
        residuos[k] = np.abs(etiqueta(fc.RUL, r_max) - m.predict(fc[cols].to_numpy()))
    cal = {"metodo": "cvplus", "alpha": alpha, "r_max": r_max, "residuos": residuos}
    return {"modelos": modelos, "normalizadores": normalizadores, "Q": cal, "columnas": cols, "r_max": r_max,
            "alpha": alpha, "hiperparametros": h, "cuantiles": {"med": CUANTILES["med"]},
            "n_train": int(obs_dev.groupby(["unit", "cycle"]).ngroups), "n_calib": int(obs_dev.groupby(["unit", "cycle"]).ngroups),
            "unidades": sorted(int(u) for u in obs_dev.unit.unique())}


def evaluar_normalizado(paquete: dict, obs_test: pd.DataFrame, r_max: float) -> tuple[pd.DataFrame, dict]:
    """Como `evaluar`, pero cada pliegue pronostica sobre las características de su normalizador."""
    from turbofan.datos import caracteristicas_por_ciclo
    cols = columnas_caracteristicas()
    p, base = {}, None
    for k, m in paquete["modelos"].items():
        f = caracteristicas_por_ciclo(paquete["normalizadores"][k].aplicar_obs(obs_test))
        p[k] = m.predict(f[cols].to_numpy())
        base = f if base is None else base
    q = paquete["Q"]
    y = etiqueta(base.RUL, r_max)
    lo, hi = conforme.aplicar(p, q, r_max)
    med = conforme.central(p, q)
    pred = pd.DataFrame({"unit": base.unit.to_numpy(), "cycle": base.cycle.to_numpy(), "Fc": base.Fc.to_numpy(),
                         "y": y, "pred": med, "lo": lo, "hi": hi})
    pred["dentro"] = (pred.y >= pred.lo) & (pred.y <= pred.hi)
    m = {"RMSE": metricas.rmse(y, med), "puntaje_asimetrico": metricas.puntaje_asimetrico(y, med),
         "PICP": metricas.picp(y, lo, hi), "PICP_sin_calibrar": float("nan"), "MPIW": metricas.mpiw(lo, hi),
         "MPIW_sin_calibrar": float("nan"), "Q": float("nan")}
    return pred, m
