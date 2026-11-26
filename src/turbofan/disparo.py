"""Disparo automático del agente de diagnóstico en el flujo en vivo (D-36).

El consumidor llama a `Disparador.observar` con los pronósticos que publica en cada
micro-lote. Cuando el ciclo de una unidad se cierra (llega el primer evento del ciclo
siguiente), su pronóstico final se compara con el umbral de aviso; si el límite superior
queda por debajo y la unidad no tenía aviso en esta corrida, se encola un diagnóstico.

El diagnóstico corre en un hilo aparte, de modo que la llamada al modelo de lenguaje no
retrasa el procesamiento de los eventos ni su latencia medida. Se dispara una vez por
unidad y por corrida, nunca por evento. El resultado se escribe en gold/alertas.
"""

from __future__ import annotations

import time
import traceback
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from turbofan import agente, lago
from turbofan.paths import REPO_ROOT, load_config
from turbofan.rag import cargar_corpus

VENTANA_VELOCIDAD = 10


class Disparador:
    def __init__(self, corrida: str):
        cfg = load_config()["diagnostico"]
        self.corrida, self.cfg = corrida, cfg
        self.umbral = float(cfg["umbral_alerta_ciclos"])
        self.k = int(cfg.get("recuperacion_k", 4))
        self.corpus = cargar_corpus(REPO_ROOT / "conocimiento")
        try:
            self.indice, self.recuperacion = agente.indice(self.corpus, "hibrida"), "hibrida"
        except BaseException:          # sin Qdrant o sin colección: recuperación léxica
            self.indice, self.recuperacion = agente.indice(self.corpus, "lexica"), "lexica"
        try:
            # síntomas por ciclo calculados por scripts/17_firmas_falla.py para las unidades de prueba
            self.sintomas = agente.cargar_sintomas(REPO_ROOT / "reports" / "reconstruccion" / "17_firmas_por_ciclo.csv")
        except FileNotFoundError:
            self.sintomas = None
        previas = lago.leer("gold_alertas", filtro=[("corrida", "=", corrida)])
        self.avisadas = set(previas.unit.tolist()) if not previas.empty else set()
        self.abierto: dict[float, tuple] = {}      # unidad -> (ciclo, pred, lo, hi) del ciclo en curso
        self.cerrados: dict[float, list] = {}      # unidad -> pronósticos finales de ciclos cerrados
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.pendientes = []

    # ------------------------------------------------------------------ en el hilo del consumidor
    def observar(self, publicados: list[tuple]) -> None:
        for unidad, ciclo, pred, lo, hi in publicados:
            previo = self.abierto.get(unidad)
            if previo is not None and ciclo > previo[0]:
                self._cerrar(unidad, *previo)
            self.abierto[unidad] = (ciclo, pred, lo, hi)

    def _cerrar(self, unidad, ciclo, pred, lo, hi) -> None:
        self.cerrados.setdefault(unidad, []).append(pred)
        if hi >= self.umbral or unidad in self.avisadas:
            return
        self.avisadas.add(unidad)
        h = self.cerrados[unidad][-VENTANA_VELOCIDAD:]
        velocidad = float(np.polyfit(np.arange(len(h)), h, 1)[0]) if len(h) >= 2 else 0.0
        flota = [v[-1] for v in self.cerrados.values() if v]
        posicion = float(np.mean([p < pred for p in flota])) if len(flota) > 1 else 0.5
        caso = pd.Series({"unit": unidad, "cycle": ciclo, "Fc": 0, "pred": pred, "lo": lo, "hi": hi,
                          "posicion": posicion, "velocidad": velocidad, "dispersion": float(np.std(h))})
        print(f"[{self.corrida}] AVISO unidad {int(unidad)}, ciclo {int(ciclo)}: límite superior {hi:.1f} "
              f"< {self.umbral:g}; diagnóstico encolado", flush=True)
        self.pendientes.append(self.pool.submit(self._diagnosticar, caso, time.time()))

    # ------------------------------------------------------------------ en el hilo del agente
    def _diagnosticar(self, c: pd.Series, t_aviso: float) -> None:
        fila = {"corrida": self.corrida, "unit": c.unit, "cycle": c.cycle, "pred": c.pred, "lo": c.lo, "hi": c.hi,
                "ts_aviso": t_aviso, "recuperacion": self.recuperacion, "modelo": self.cfg["modelo"]}
        try:
            texto = agente.plantilla(c, self.umbral)
            comp, fuentes = None, None
            s = None
            if self.sintomas is not None:
                try:
                    s = agente.sintomas_de(self.sintomas, c.unit, c.cycle)
                except KeyError:
                    s = None
            if s is not None:
                frags = agente.con_reglas(self.indice.buscar(agente.consulta_hibrida(c, s), k=self.k),
                                          self.corpus, True)
                r, _ = agente.generar(self.cfg["modelo"], agente.INSTRUCCION_HIBRIDA,
                                      agente.mensaje_hibrido(c, frags, s, self.umbral))
                exp = agente.explicacion_sin_componente(r)
                fuentes = agente.fuentes(exp, frags)
                comp = agente.extraer_componente(r)
                texto = texto + "\n\n" + exp + ("\n\n" + fuentes if fuentes else "")
            fila.update({"texto": texto, "componente": comp, "estado": "ok" if s is not None else "sin_sintomas"})
        except BaseException as e:      # el flujo no se detiene por una falla del proveedor
            fila.update({"texto": agente.plantilla(c, self.umbral), "componente": None,
                         "estado": f"error: {type(e).__name__}: {str(e)[:200]}"})
            traceback.print_exc()
        fila["ts_diagnostico"] = time.time()
        fila["latencia_diagnostico_s"] = fila["ts_diagnostico"] - t_aviso
        lago.anexar("gold_alertas", pd.DataFrame([fila]), particion=["corrida"])
        print(f"[{self.corrida}] diagnóstico de la unidad {int(c.unit)} publicado en "
              f"{fila['latencia_diagnostico_s']:.1f} s ({fila['estado']})", flush=True)

    def esperar(self, tiempo_max: float = 120.0) -> None:
        """Al terminar la corrida, espera a que se publiquen los diagnósticos en curso."""
        t0 = time.time()
        for f in self.pendientes:
            try:
                f.result(timeout=max(1.0, tiempo_max - (time.time() - t0)))
            except Exception:
                pass
        self.pool.shutdown(wait=False)
