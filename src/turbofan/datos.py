"""Lectura de N-CMAPSS y construcción de la muestra por ciclo de vuelo.

Es el único lugar donde se define qué es una característica. La Fase 2 (modelo), la
Fase 3 (calibración), la Fase 1 (latencia) y la arquitectura en streaming importan
de aquí: así el conjunto de características es el mismo en los dos paradigmas por
construcción, no por disciplina.
"""

from __future__ import annotations

from pathlib import Path

import h5py
import numpy as np
import pandas as pd

# Las 18 entradas medibles: 4 condiciones de vuelo (W) y 14 señales físicas (X_s).
# Los 14 sensores virtuales (X_v) se excluyen: no son medibles en un motor real.
W_VARS = ["alt", "Mach", "TRA", "T2"]
XS_VARS = ["T24", "T30", "T48", "T50", "P15", "P2", "P21", "P24", "Ps30",
           "P40", "P50", "Nf", "Nc", "Wf"]
ENTRADAS = W_VARS + XS_VARS
ESTADISTICOS = ["mean", "std", "min", "max"]
CLAVES = ["unit", "cycle"]


def _nombres(hdf: h5py.File, clave: str) -> list[str]:
    raw = np.array(hdf.get(f"{clave}_var"))
    return [str(v).strip() for v in np.array(raw, dtype="U32").ravel()]


def leer_particion(ruta: Path, particion: str) -> pd.DataFrame:
    """Devuelve una fila por observación a 1 Hz: unit, cycle, Fc, hs, RUL y las 18 entradas.

    `particion` es 'dev' o 'test'. Los nombres se leen del propio archivo y se
    comprueban contra los declarados: la estructura se verifica, no se asume.
    """
    with h5py.File(ruta, "r") as hdf:
        partes = {}
        for clave in ("W", "X_s", "A"):
            nombres = _nombres(hdf, clave)
            datos = np.array(hdf[f"{clave}_{particion}"])
            partes[clave] = pd.DataFrame(datos, columns=nombres)
        y = np.array(hdf[f"Y_{particion}"]).ravel()
    faltan = set(ENTRADAS) - set(partes["W"].columns) - set(partes["X_s"].columns)
    if faltan:
        raise ValueError(f"El archivo no trae las variables {sorted(faltan)}")
    df = pd.concat([partes["A"], partes["W"], partes["X_s"]], axis=1)
    df["RUL"] = y
    return df


def caracteristicas_por_ciclo(obs: pd.DataFrame) -> pd.DataFrame:
    """Agrega las observaciones de cada ciclo en 74 características.

    Media, desviación típica (muestral, ddof=1), mínimo y máximo de cada una de las
    18 entradas, más la duración del vuelo en segundos y la clase de vuelo.
    Conserva unit, cycle y RUL (constante dentro del ciclo).
    """
    g = obs.groupby(CLAVES, sort=True)
    agregado = g[ENTRADAS].agg(ESTADISTICOS)
    agregado.columns = [f"{v}_{s}" for v, s in agregado.columns]
    agregado["duracion"] = g.size().astype(float)
    agregado["Fc"] = g["Fc"].first()
    agregado["RUL"] = g["RUL"].first()
    return agregado.reset_index()


def columnas_caracteristicas() -> list[str]:
    return [f"{v}_{s}" for v in ENTRADAS for s in ESTADISTICOS] + ["duracion", "Fc"]


def etiqueta(rul: pd.Series | np.ndarray, r_max: float) -> np.ndarray:
    """Etiqueta lineal por tramos (M2): la vida remanente saturada en R_max."""
    return np.minimum(np.asarray(rul, dtype=float), r_max)


class AcumuladorCiclo:
    """Las mismas 74 características, calculadas de forma incremental evento a evento.

    Es lo que usa el camino continuo: no acumula el ciclo para agregarlo al final,
    sino que mantiene suma, suma de cuadrados, mínimo y máximo y puede emitir el
    vector en cualquier instante. Al cerrar el ciclo coincide con
    `caracteristicas_por_ciclo` hasta el redondeo de coma flotante.
    """

    __slots__ = ("n", "s", "s2", "mn", "mx", "fc")

    def __init__(self, k: int = len(ENTRADAS)):
        self.n = 0
        self.s = np.zeros(k)
        self.s2 = np.zeros(k)
        self.mn = np.full(k, np.inf)
        self.mx = np.full(k, -np.inf)
        self.fc = np.nan

    def agregar(self, x: np.ndarray, fc: float) -> None:
        """`x` puede ser un vector (un evento) o una matriz (varios eventos del ciclo)."""
        x = np.atleast_2d(x)
        self.n += x.shape[0]
        self.s += x.sum(axis=0)
        self.s2 += (x * x).sum(axis=0)
        np.minimum(self.mn, x.min(axis=0), out=self.mn)
        np.maximum(self.mx, x.max(axis=0), out=self.mx)
        self.fc = fc

    def vector(self) -> np.ndarray:
        n = self.n
        media = self.s / n
        var = (self.s2 - n * media * media) / (n - 1) if n > 1 else np.zeros_like(media)
        std = np.sqrt(np.maximum(var, 0.0))
        bloques = np.stack([media, std, self.mn, self.mx], axis=1).ravel()
        return np.concatenate([bloques, [float(n), self.fc]])


# ---------------------------------------------------------------- normalización de estado sano (D-33)
CICLOS_REFERENCIA = 10


class NormalizadorSano:
    """Valor esperado de cada señal física en estado sano, dada la condición de vuelo.

    Regresión polinómica de grado 3 de las 14 señales X_s sobre las 4 variables W,
    ajustada con los primeros `CICLOS_REFERENCIA` ciclos de cada motor de entrenamiento
    (sin la marca de estado de salud del simulador). `transformar` devuelve las 18
    entradas con las 14 señales reemplazadas por su residuo: la parte de la lectura que la
    condición de vuelo no explica, que es donde aparece el deterioro (Lövberg, 2021).
    """

    def __init__(self, grado: int = 3, alfa: float = 1e-3):
        self.grado, self.alfa = grado, alfa

    def _phi(self, w: np.ndarray) -> np.ndarray:
        from sklearn.preprocessing import PolynomialFeatures
        z = (np.asarray(w, float) - self.mu) / self.sd
        return PolynomialFeatures(self.grado).fit_transform(z)

    def ajustar(self, obs: pd.DataFrame) -> "NormalizadorSano":
        from sklearn.linear_model import Ridge
        ref = obs[obs.cycle <= CICLOS_REFERENCIA]
        w = ref[W_VARS].to_numpy(float)
        self.mu, self.sd = w.mean(axis=0), w.std(axis=0)
        self.ridge = Ridge(alpha=self.alfa).fit(self._phi(w), ref[XS_VARS].to_numpy(float))
        return self

    def transformar(self, x: np.ndarray) -> np.ndarray:
        """`x`: matriz de eventos con las 18 entradas en el orden de ENTRADAS."""
        x = np.atleast_2d(np.asarray(x, float)).copy()
        nw = len(W_VARS)
        # por bloques: la expansión polinómica de millones de eventos no cabe de una vez
        for i in range(0, len(x), 200_000):
            b = x[i:i + 200_000]
            b[:, nw:] -= self.ridge.predict(self._phi(b[:, :nw]))
        return x

    def aplicar_obs(self, obs: pd.DataFrame) -> pd.DataFrame:
        o = obs.copy()
        o[ENTRADAS] = self.transformar(obs[ENTRADAS].to_numpy(float))
        return o
