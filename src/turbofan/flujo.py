"""Banco de pruebas de latencia: reproducción de eventos y dos caminos de procesamiento.

El generador emite las observaciones de la partición de prueba, en su orden, a una
tasa fija. Ambos caminos ejecutan exactamente el mismo cómputo —actualizar las
características del ciclo en curso de cada unidad y pronosticar con el modelo
congelado—; solo cambia cuándo se ejecuta:

* continuo: en cuanto hay eventos en el bus, se procesan;
* por lotes de periodo P: los eventos se acumulan y se procesan cada P segundos.

La latencia de cada evento es el tiempo entre su emisión y la publicación del
pronóstico que lo incorpora (M8). El bus es una cola en memoria: el experimento
aísla el paradigma de procesamiento, no el transporte.
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass

import numpy as np

from turbofan import conforme
from turbofan.datos import AcumuladorCiclo


@dataclass
class Corrida:
    configuracion: str
    periodo_s: float
    latencias_ms: np.ndarray
    duracion_s: float

    @property
    def throughput(self) -> float:
        return len(self.latencias_ms) / self.duracion_s


class Procesador:
    """Mantiene un acumulador por (unidad, ciclo) y pronostica con el modelo congelado."""

    def __init__(self, modelos: dict, q, normalizadores: dict | None = None):
        self.modelos = modelos
        self.q = q
        # con normalización de estado sano (D-33) cada pliegue acumula sus propios residuos
        self.normalizadores = normalizadores
        self.acum_n: dict = {}
        self.acum: dict[tuple[float, float], AcumuladorCiclo] = {}
        self.ultimo: dict[float, tuple] = {}

    def procesar(self, unit, cycle, fc, x) -> None:
        # agrupa el lote por (unidad, ciclo): una actualización vectorizada por grupo
        clave = unit * 1000 + cycle
        orden = np.argsort(clave, kind="stable")
        cl = clave[orden]
        cortes = np.flatnonzero(np.diff(cl)) + 1
        afectados = []
        for ini, fin in zip(np.r_[0, cortes], np.r_[cortes, len(cl)]):
            idx = orden[ini:fin]
            k = (float(unit[idx[0]]), float(cycle[idx[0]]))
            a = self.acum.get(k)
            if a is None:
                a = self.acum[k] = AcumuladorCiclo()
            a.agregar(x[idx], float(fc[idx[0]]))
            if self.normalizadores:
                por_pliegue = self.acum_n.setdefault(k, {kk: AcumuladorCiclo() for kk in self.normalizadores})
                for kk, nz in self.normalizadores.items():
                    por_pliegue[kk].agregar(nz.transformar(x[idx]), float(fc[idx[0]]))
            afectados.append(k)
        if self.normalizadores:
            p = {kk: m.predict(np.vstack([self.acum_n[k][kk].vector() for k in afectados]))
                 for kk, m in self.modelos.items()}
        else:
            V = np.vstack([self.acum[k].vector() for k in afectados])
            p = {k: m.predict(V) for k, m in self.modelos.items()}
        med = conforme.central(p, self.q)
        lo, hi = conforme.aplicar(p, self.q)
        for k, m, l, h in zip(afectados, med, lo, hi):
            self.ultimo[k[0]] = (k[1], m, l, h)
        # todos los (unidad, ciclo) tocados en este lote: si un lote cierra el ciclo k e
        # inicia el k+1 de la misma unidad, el pronóstico final del ciclo k también se publica
        self.publicados = [(k[0], k[1], m, l, h) for k, m, l, h in zip(afectados, med, lo, hi)]
        return self.publicados


def reproducir(unit, cycle, fc, x, modelos, q, tasa: float, periodo_s: float,
               trozo: int = 60, normalizadores: dict | None = None) -> Corrida:
    """Emite los eventos a `tasa` ev/s; periodo_s = 0 es el camino continuo."""
    n = len(unit)
    bus: queue.SimpleQueue = queue.SimpleQueue()
    emision = np.empty(n)
    publicacion = np.empty(n)
    proc = Procesador(modelos, q, normalizadores)
    fin_emision = threading.Event()

    def productor():
        t0 = time.perf_counter()
        for ini in range(0, n, trozo):
            objetivo = t0 + ini / tasa
            espera = objetivo - time.perf_counter()
            if espera > 0:
                time.sleep(espera)
            fin = min(ini + trozo, n)
            emision[ini:fin] = time.perf_counter()
            bus.put((ini, fin))
        fin_emision.set()

    def drenar():
        tramos = []
        while True:
            try:
                tramos.append(bus.get_nowait())
            except queue.Empty:
                return tramos

    hilo = threading.Thread(target=productor, daemon=True)
    t_inicio = time.perf_counter()
    hilo.start()
    proximo = t_inicio + periodo_s
    procesados = 0
    while procesados < n:
        if periodo_s > 0:
            espera = proximo - time.perf_counter()
            if espera > 0:
                time.sleep(espera)
            proximo += periodo_s
        else:
            if bus.empty():
                time.sleep(0.0005)
                continue
        tramos = drenar()
        if not tramos:
            continue
        idx = np.concatenate([np.arange(a, b) for a, b in tramos])
        proc.procesar(unit[idx], cycle[idx], fc[idx], x[idx])
        publicacion[idx] = time.perf_counter()
        procesados += len(idx)
    duracion = time.perf_counter() - t_inicio
    hilo.join()
    nombre = "continuo" if periodo_s == 0 else f"lotes_P{periodo_s:g}s"
    return Corrida(nombre, periodo_s, (publicacion - emision) * 1000.0, duracion)
