"""Calibración conforme sobre regresión cuantílica (CQR; Romano et al., 2019)."""

from __future__ import annotations

import math

import numpy as np


def puntajes(y: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """Puntaje de conformidad E = max(lo − y, y − hi). Negativo si y cae dentro."""
    return np.maximum(lo - y, y - hi)


def correccion(e: np.ndarray, alpha: float) -> float:
    """Cuantil empírico de orden ⌈(n+1)(1−α)⌉/n de los puntajes: la corrección Q."""
    n = len(e)
    k = math.ceil((n + 1) * (1 - alpha))
    if k > n:
        return float("inf")
    return float(np.sort(e)[k - 1])


def intervalo(lo: np.ndarray, hi: np.ndarray, q: float) -> tuple[np.ndarray, np.ndarray]:
    return lo - q, hi + q


# ---------------------------------------------------------------- variante adoptada (D-31)
# Predicción conforme dividida sobre el residuo absoluto de la mediana (Lei et al., 2018):
# intervalo = mediana ± q, con q el cuantil conforme de |y − mediana| en calibración.
# Sustituye a CQR porque los cuantiles 0,05 y 0,95 del modelo base, entrenado con cuatro
# unidades, salen casi constantes (≈ 10 y ≈ 71 ciclos) y el intervalo no informaba.

def correccion_residuo(y: np.ndarray, med: np.ndarray, alpha: float) -> float:
    return correccion(np.abs(np.asarray(y) - np.asarray(med)), alpha)


def central(p: dict, cal) -> np.ndarray:
    """Pronóstico central: la mediana del modelo o, con CV+, la media de los modelos de pliegue."""
    if isinstance(cal, dict) and cal.get("metodo") == "cvplus":
        return np.mean([p[k] for k in cal["residuos"]], axis=0)
    return p["med"]


def intervalo_cvplus(p: dict, cal: dict) -> tuple[np.ndarray, np.ndarray]:
    """CV+ (Barber et al., 2021) con pliegues por unidad de motor: cada unidad de desarrollo
    se calibra con el modelo entrenado sin ella; el intervalo combina, para cada caso, las
    predicciones de los modelos de pliegue con los residuos fuera de muestra de su unidad."""
    lo_s = [np.asarray(p[k])[None, :] - np.asarray(r)[:, None] for k, r in cal["residuos"].items()]
    hi_s = [np.asarray(p[k])[None, :] + np.asarray(r)[:, None] for k, r in cal["residuos"].items()]
    L, H = np.vstack(lo_s), np.vstack(hi_s)
    n = L.shape[0]
    k = math.ceil((1 - cal["alpha"]) * (n + 1))
    k = min(k, n)
    lo = np.partition(L, n - k, axis=0)[n - k]
    hi = np.partition(H, k - 1, axis=0)[k - 1]
    return lo, hi


def aplicar(p: dict, cal, r_max: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Intervalo calibrado a partir de las predicciones `p` (lo, med, hi) y del calibrador.

    `cal` es un número (CQR: la corrección Q sobre los cuantiles, primera variante) o un
    diccionario {"metodo": "residuo", "q": ...} (variante adoptada). En la variante adoptada
    el intervalo se recorta al dominio de la etiqueta, [0, r_max].
    """
    if isinstance(cal, dict):
        if cal.get("metodo") == "cvplus":
            lo, hi = intervalo_cvplus(p, cal)
        else:
            lo, hi = p["med"] - cal["q"], p["med"] + cal["q"]
        tope = cal.get("r_max", r_max)
        if tope is not None:
            lo, hi = np.clip(lo, 0.0, tope), np.clip(hi, 0.0, tope)
        return lo, hi
    return intervalo(p["lo"], p["hi"], float(cal))


def describir(cal) -> str:
    if isinstance(cal, dict) and cal.get("metodo") == "cvplus":
        return f"CV+, {len(cal['residuos'])} pliegues por unidad"
    return f"residuo, q = {cal['q']:.4f}" if isinstance(cal, dict) else f"CQR, Q = {float(cal):.4f}"
