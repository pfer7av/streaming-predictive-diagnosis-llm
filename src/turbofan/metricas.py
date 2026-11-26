"""Métricas de precisión, calibración y latencia (M6, M7 y las del Capítulo II)."""

from __future__ import annotations

import numpy as np


def rmse(y, p) -> float:
    y, p = np.asarray(y, float), np.asarray(p, float)
    return float(np.sqrt(np.mean((p - y) ** 2)))


def puntaje_asimetrico(y, p) -> float:
    """M7 sin el término −1 que restan algunas formulaciones: Σ exp(d/a) con
    a = 13 si se subestima y a = 10 si se sobreestima."""
    d = np.asarray(p, float) - np.asarray(y, float)
    return float(np.sum(np.where(d < 0, np.exp(-d / 13.0), np.exp(d / 10.0))))


def picp(y, lo, hi) -> float:
    y = np.asarray(y, float)
    return float(np.mean((y >= lo) & (y <= hi)))


def mpiw(lo, hi) -> float:
    return float(np.mean(np.asarray(hi, float) - np.asarray(lo, float)))
