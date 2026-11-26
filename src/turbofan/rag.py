"""Índice léxico (BM25) sobre la base de conocimiento, y agregación de flota (M13).

El índice léxico es la línea base declarada frente a un índice vectorial denso: sin
dependencias, determinista y auditable.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PALABRA = re.compile(r"[a-z0-9]+")
VACIAS = set("de la el los las y o a en un una que se del al por con para es su sus no lo como más "
             "sobre entre este esta ese esa cada debe ser son si".split())


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def tokens(t: str) -> list[str]:
    return [w for w in PALABRA.findall(_norm(t)) if w not in VACIAS and len(w) > 1]


@dataclass
class Fragmento:
    documento: str
    titulo: str
    procedencia: str
    texto: str


def cargar_corpus(carpeta: Path) -> list[Fragmento]:
    frags = []
    for ruta in sorted(carpeta.glob("[0-9]*.md")):
        bloques = re.split(r"^## ", ruta.read_text(encoding="utf-8"), flags=re.M)[1:]
        for b in bloques:
            titulo, _, cuerpo = b.partition("\n")
            m = re.search(r"^Procedencia:\s*(.+)$", cuerpo, re.M)
            frags.append(Fragmento(ruta.name, titulo.strip(), m.group(1).strip() if m else "",
                                   re.sub(r"^Procedencia:.*$", "", cuerpo, flags=re.M).strip()))
    return frags


class IndiceLexico:
    def __init__(self, frags: list[Fragmento], k1: float = 1.5, b: float = 0.75):
        self.frags, self.k1, self.b = frags, k1, b
        self.docs = [Counter(tokens(f.titulo + " " + f.texto)) for f in frags]
        self.long = np.array([sum(d.values()) for d in self.docs], float)
        n = len(frags)
        df = Counter(w for d in self.docs for w in d)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def buscar(self, consulta: str, k: int = 4) -> list[Fragmento]:
        q = tokens(consulta)
        media = self.long.mean()
        puntos = []
        for i, d in enumerate(self.docs):
            s = 0.0
            for w in q:
                if w in d:
                    f = d[w]
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.long[i] / media))
            puntos.append(s)
        orden = np.argsort(-np.array(puntos), kind="stable")[:k]
        return [self.frags[i] for i in orden]


def estadisticos_flota(pred, ventana: int = 10):
    """M13 sobre las predicciones de prueba (DataFrame unit, cycle, pred, lo, hi).

    Para cada (unidad, ciclo): velocidad de degradación (pendiente de la estimación en
    los últimos `ventana` ciclos), dispersión (desviación típica en la ventana) y
    posición relativa en la flota (percentil de la estimación entre las unidades, con
    el último ciclo conocido de cada una hasta ese índice de ciclo).
    """
    import pandas as pd
    filas = []
    for u, g in pred.sort_values(["unit", "cycle"]).groupby("unit"):
        p = g.pred.to_numpy()
        for i in range(len(g)):
            w = p[max(0, i - ventana + 1): i + 1]
            pend = float(np.polyfit(np.arange(len(w)), w, 1)[0]) if len(w) >= 2 else 0.0
            filas.append({"unit": u, "cycle": g.cycle.iloc[i], "velocidad": pend, "dispersion": float(w.std(ddof=0))})
    est = pd.DataFrame(filas)
    pos = []
    for _, r in pred.iterrows():
        actual = pred[(pred.cycle <= r.cycle)].sort_values("cycle").groupby("unit").pred.last()
        pos.append(float((actual < r.pred).mean()) if len(actual) > 1 else 0.5)
    pred = pred.assign(posicion=pos)
    return pred.merge(est, on=["unit", "cycle"], how="left")
