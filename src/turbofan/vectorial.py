"""Índice vectorial de la base de conocimiento (Qdrant) y recuperación híbrida (D-35).

* `embeber`: embeddings con la interfaz compatible con OpenAI del proveedor (por defecto,
  Gemini, con la misma clave que el modelo de lenguaje). El modelo se fija en
  conf/config.yaml (`diagnostico.embeddings_modelo`).
* `indexar`: carga los fragmentos de conocimiento/, los embebe y los escribe en una
  colección de Qdrant. Es idempotente: el identificador de cada punto se deriva del
  documento y el título, y la colección se recrea si cambia la dimensión.
* `IndiceVectorial`: búsqueda por similitud de coseno.
* `IndiceHibrido`: fusión por rango recíproco (RRF) del ranking léxico (BM25) y del
  vectorial. El léxico atrapa los símbolos exactos (T48, Ps30); el vectorial, la paráfrasis.

La función de embeddings se puede inyectar, lo que permite probar todo con Qdrant en
memoria y sin red.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from pathlib import Path
from typing import Callable

import numpy as np

from turbofan.rag import Fragmento, IndiceLexico, cargar_corpus

COLECCION = "conocimiento_turbofan"
Embebedor = Callable[[list[str]], np.ndarray]


def _config() -> dict:
    from turbofan.paths import load_config
    return load_config()["diagnostico"]


def embeber(textos: list[str], modelo: str | None = None) -> np.ndarray:
    """Embeddings normalizados (norma 1) de una lista de textos, en una sola solicitud."""
    import httpx
    base = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
    clave = os.environ.get("GEMINI_API_KEY") or os.environ.get("LLM_API_KEY")
    if not clave:
        raise SystemExit("Falta GEMINI_API_KEY en el entorno para calcular embeddings.")
    modelo = modelo or _config()["embeddings_modelo"]
    r = httpx.post(base.rstrip("/") + "/embeddings", timeout=120, headers={"Authorization": f"Bearer {clave}"},
                   json={"model": modelo, "input": textos})
    if r.status_code >= 400:
        raise SystemExit(f"el proveedor de embeddings respondió {r.status_code}: {r.text[:300]}")
    datos = r.json()["data"]
    # la interfaz de OpenAI incluye «index» en cada elemento; la de Gemini no, y devuelve
    # los vectores en el orden de entrada
    if all("index" in d for d in datos):
        datos = sorted(datos, key=lambda d: d["index"])
    if len(datos) != len(textos):
        raise SystemExit(f"el proveedor devolvió {len(datos)} embeddings para {len(textos)} textos")
    v = np.array([d["embedding"] for d in datos], dtype=float)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def texto_de(f: Fragmento) -> str:
    return f"{f.titulo}\n{f.texto}"


def id_de(f: Fragmento) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"turbofan/{f.documento}/{f.titulo}"))


def cliente(url: str | None = None):
    from qdrant_client import QdrantClient
    url = url or os.environ.get("QDRANT_URL", "http://qdrant:6333")
    return QdrantClient(location=":memory:") if url == ":memory:" else QdrantClient(url=url, timeout=30)


def indexar(carpeta: Path, cli, emb: Embebedor = embeber, coleccion: str = COLECCION) -> dict:
    """Embebe e indexa todos los fragmentos de `carpeta`. Devuelve un resumen."""
    from qdrant_client import models
    frags = cargar_corpus(carpeta)
    v = emb([texto_de(f) for f in frags])
    dim = int(v.shape[1])
    existe = cli.collection_exists(coleccion)
    if existe and cli.get_collection(coleccion).config.params.vectors.size != dim:
        cli.delete_collection(coleccion)
        existe = False
    if not existe:
        cli.create_collection(coleccion, vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE))
    puntos = [models.PointStruct(id=id_de(f), vector=v[i].tolist(),
                                 payload={"documento": f.documento, "titulo": f.titulo, "procedencia": f.procedencia,
                                          "texto": f.texto, "huella": hashlib.sha256(texto_de(f).encode()).hexdigest()[:16]})
              for i, f in enumerate(frags)]
    cli.upsert(coleccion, points=puntos, wait=True)
    # retira los puntos de fragmentos que ya no existen en la carpeta
    vigentes = {p.id for p in puntos}
    viejos = [p.id for p in cli.scroll(coleccion, limit=10_000, with_payload=False)[0] if str(p.id) not in vigentes]
    if viejos:
        cli.delete(coleccion, points_selector=models.PointIdsList(points=viejos))
    return {"coleccion": coleccion, "fragmentos": len(frags), "documentos": len({f.documento for f in frags}),
            "dimension": dim, "retirados": len(viejos)}


class IndiceVectorial:
    def __init__(self, cli, emb: Embebedor = embeber, coleccion: str = COLECCION):
        self.cli, self.emb, self.coleccion = cli, emb, coleccion

    def buscar(self, consulta: str, k: int = 4) -> list[Fragmento]:
        q = self.emb([consulta])[0].tolist()
        res = self.cli.query_points(self.coleccion, query=q, limit=k, with_payload=True).points
        return [Fragmento(p.payload["documento"], p.payload["titulo"], p.payload["procedencia"], p.payload["texto"])
                for p in res]


class IndiceHibrido:
    """RRF: puntaje(f) = Σ 1 / (k_rrf + rango(f)) sobre los dos rankings (Cormack et al., 2009)."""

    def __init__(self, lexico: IndiceLexico, vectorial: IndiceVectorial, k_rrf: int = 60, profundidad: int = 10):
        self.lexico, self.vectorial, self.k_rrf, self.profundidad = lexico, vectorial, k_rrf, profundidad

    def buscar(self, consulta: str, k: int = 4) -> list[Fragmento]:
        puntos: dict[tuple[str, str], float] = {}
        por_clave: dict[tuple[str, str], Fragmento] = {}
        for ranking in (self.lexico.buscar(consulta, self.profundidad), self.vectorial.buscar(consulta, self.profundidad)):
            for r, f in enumerate(ranking, start=1):
                c = (f.documento, f.titulo)
                puntos[c] = puntos.get(c, 0.0) + 1.0 / (self.k_rrf + r)
                por_clave.setdefault(c, f)
        orden = sorted(puntos, key=lambda c: (-puntos[c], c))
        return [por_clave[c] for c in orden[:k]]
