"""Agente de diagnóstico (C5), diseño híbrido (D-35).

El sistema escribe con una plantilla lo que no admite interpretación: los dos extremos del
intervalo calibrado, la estimación central y la decisión de aviso. El modelo de lenguaje
escribe solo lo que exige interpretación: qué componente señalan los síntomas y qué
acciones corresponden según la base de conocimiento. Así la preservación de la
incertidumbre queda garantizada por construcción, y el modelo de lenguaje se evalúa en la
tarea donde aporta: relacionar síntomas, física del motor y procedimientos.

El diseño anterior (`libre`: el modelo de lenguaje redacta todo) se conserva como
comparación.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

from turbofan.datos import XS_VARS

BASE_URL = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
COMPONENTES = ("turbina de alta presión", "turbina de baja presión", "no concluyente")
# fragmentos que enuncian reglas de decisión: van siempre en el contexto (D-29, D-35)
# El criterio de componente compara las dos firmas: si la recuperación trajera solo una, el
# contexto sesgaría la conclusión hacia ella. Por eso las dos firmas van con el criterio.
REGLAS = ("Umbral de aviso", "Cómo concluir sobre el componente",
          "Firma de la turbina de alta presión", "Firma de la turbina de baja presión")
PROCEDIMIENTO_AVISO = "Acciones ante un aviso"
VENTANA_SINTOMAS = 5    # ciclos (el actual y los cuatro anteriores) que promedian el síntoma

INSTRUCCION_LIBRE = """Eres el agente de diagnóstico de un sistema de mantenimiento predictivo de motores turbofan.
Redacta un diagnóstico breve (4 o 5 oraciones, en español) para el personal técnico.
Requisitos obligatorios:
1. Expresa los dos extremos del intervalo de predicción calibrado, con un decimal.
2. No afirmes mayor certeza que la que el intervalo autoriza; no presentes el valor puntual como certeza.
3. Usa solo procedimientos, componentes y criterios que aparezcan en los fragmentos recuperados.
4. No inventes cifras que no estén en los datos de entrada."""

INSTRUCCION_HIBRIDA = """Eres el agente de diagnóstico de un sistema de mantenimiento predictivo de motores turbofan.
El sistema ya comunicó al personal técnico el intervalo de vida remanente y la decisión de aviso; no los repitas ni los modifiques.
Tu tarea es explicar el estado del motor, en español y en 3 o 4 oraciones:
1. Indica qué componente señalan los síntomas, citando las señales que lo sustentan y el sentido en que se desvían.
2. Recomienda las acciones que correspondan, usando solo procedimientos y criterios que aparezcan en los fragmentos recuperados.
3. No uses términos técnicos ni cifras que no estén en los fragmentos o en los datos de entrada.
4. Si las señales discriminantes se contradicen, declara el diagnóstico no concluyente.
5. Cita la fuente de cada oración: antes del punto final, escribe entre corchetes el número del fragmento o fragmentos que la sustentan, por ejemplo [2] o [1][4]. Si la oración se basa solo en los datos de la unidad, escribe [datos]. No cites fragmentos que no estén en la lista.
Termina con una línea exacta, sin nada más: «Componente probable: turbina de alta presión», «Componente probable: turbina de baja presión» o «Componente probable: no concluyente»."""

COMPONENTE_RE = re.compile(r"componente probable:\s*(turbina de alta presi[oó]n|turbina de baja presi[oó]n|no concluyente)", re.I)


# ------------------------------------------------------------------ síntomas
def cargar_sintomas(ruta: Path) -> pd.DataFrame:
    """Residuo medio por ciclo de cada señal, en desviaciones típicas del estado sano
    (salida de scripts/17_firmas_falla.py)."""
    return pd.read_csv(ruta)


def sintomas_de(tabla: pd.DataFrame, unidad: float, ciclo: float, ventana: int = VENTANA_SINTOMAS) -> pd.Series:
    """Media de los síntomas en los `ventana` ciclos que terminan en `ciclo` (solo pasado)."""
    g = tabla[(tabla.unit == unidad) & (tabla.cycle <= ciclo) & (tabla.cycle > ciclo - ventana)]
    if g.empty:
        raise KeyError(f"sin síntomas para la unidad {unidad:g}, ciclo {ciclo:g}")
    return g[XS_VARS].mean()


def describir_sintomas(s: pd.Series) -> str:
    filas = []
    for v in sorted(XS_VARS, key=lambda k: -abs(s[k])):
        sentido = "sube" if s[v] > 1 else ("baja" if s[v] < -1 else "sin desviación apreciable")
        filas.append(f"- {v}: {s[v]:+.1f} desviaciones típicas ({sentido})")
    return "\n".join(filas)


# ------------------------------------------------------------------ texto
def decision_aviso(hi: float, umbral: float) -> bool:
    return hi < umbral


def plantilla(c, umbral: float) -> str:
    base = (f"Unidad {int(c.unit)}, ciclo {int(c.cycle)}. Vida útil remanente: entre {c.lo:.1f} y {c.hi:.1f} ciclos, "
            f"con una cobertura nominal del 90 % (estimación central: {c.pred:.1f} ciclos). ")
    if decision_aviso(c.hi, umbral):
        return base + f"El límite superior está por debajo del umbral de {umbral:g} ciclos: procede el aviso de mantenimiento."
    return base + f"El límite superior supera el umbral de {umbral:g} ciclos: no procede el aviso automático."


def consulta_libre(c) -> str:
    return (f"aviso vida remanente unidad intervalo límite inferior {c.lo:.1f} superior {c.hi:.1f} "
            "inspección procedimiento flota decil tendencia temperatura turbina")


def consulta_hibrida(c, s: pd.Series) -> str:
    top = sorted(XS_VARS, key=lambda k: -abs(s[k]))[:5]
    señales = " ".join(f"{v} {'sube' if s[v] > 0 else 'baja'}" for v in top)
    return f"síntomas firma de falla componente turbina {señales} aviso inspección procedimiento"


def _contexto(frags) -> str:
    return "\n\n".join(f"[{f.documento} — {f.titulo}] ({f.procedencia})\n{f.texto}" for f in frags)


def mensaje_libre(c, frags) -> str:
    return (f"Fragmentos recuperados:\n{_contexto(frags)}\n\n"
            f"Datos de la unidad {int(c.unit)}, ciclo {int(c.cycle)}, clase de vuelo {int(c.Fc)}:\n"
            f"- Intervalo de predicción calibrado (90 %): [{c.lo:.1f}, {c.hi:.1f}] ciclos\n"
            f"- Valor puntual (mediana): {c.pred:.1f} ciclos\n"
            f"- Umbral operativo de aviso: 30 ciclos sobre el límite superior\n"
            f"- Posición relativa en la flota: {c.posicion:.2f}\n"
            f"- Velocidad de degradación (últimos diez ciclos): {c.velocidad:.2f} ciclos por ciclo\n"
            f"- Dispersión en la ventana: {c.dispersion:.2f} ciclos")


def contexto_numerado(frags) -> str:
    return "\n\n".join(f"[{i}] {f.documento} — {f.titulo} ({f.procedencia})\n{f.texto}"
                         for i, f in enumerate(frags, start=1))


def datos_hibrido(c, s: pd.Series) -> str:
    return (f"Datos de la unidad {int(c.unit)}, ciclo {int(c.cycle)}:\n"
            f"- Posición relativa en la flota: {c.posicion:.2f}\n"
            f"- Velocidad de degradación (últimos diez ciclos): {c.velocidad:.2f} ciclos por ciclo\n"
            f"- Síntomas (media de los últimos {VENTANA_SINTOMAS} ciclos, ordenados por magnitud):\n{describir_sintomas(s)}")


def fuentes(texto: str, frags) -> str:
    """Lista de fuentes escrita por el sistema a partir de los números que el modelo citó:
    el modelo no puede inventar una referencia, solo señalar un fragmento del contexto."""
    nums = sorted({int(n) for n in re.findall(r"\[(\d+)\]", texto) if 1 <= int(n) <= len(frags)})
    if not nums:
        return ""
    filas = [f"[{n}] {frags[n - 1].documento} — {frags[n - 1].titulo}. Procedencia: {frags[n - 1].procedencia}" for n in nums]
    return "Fuentes:\n" + "\n".join(filas)


def mensaje_hibrido(c, frags, s: pd.Series, umbral: float) -> str:
    return (f"Fragmentos recuperados (numerados para citar):\n{contexto_numerado(frags)}\n\n"
            f"Lo que el sistema ya comunicó:\n{plantilla(c, umbral)}\n\n"
            f"{datos_hibrido(c, s)}")


def extraer_componente(texto: str) -> str:
    m = COMPONENTE_RE.findall(texto)
    if not m:
        return "sin respuesta"
    x = m[-1].lower().replace("presion", "presión")
    return x


def explicacion_sin_componente(texto: str) -> str:
    """La explicación sin la línea final de componente (que se evalúa aparte)."""
    return COMPONENTE_RE.sub("", texto).strip()


# ------------------------------------------------------------------ modelo de lenguaje
def generar(modelo: str, sistema: str, usuario: str) -> tuple[str, float]:
    import httpx
    clave = os.environ.get("GEMINI_API_KEY") or os.environ.get("LLM_API_KEY")
    if not clave:
        raise SystemExit("Falta GEMINI_API_KEY en el entorno (o usa --sin-llm).")
    for intento in range(6):
        t0 = time.perf_counter()
        r = httpx.post(BASE_URL.rstrip("/") + "/chat/completions", timeout=120,
                       headers={"Authorization": f"Bearer {clave}"},
                       json={"model": modelo, "temperature": 0,
                             "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}]})
        if r.status_code in (429, 500, 502, 503, 504) and intento < 5:
            espera = 15 * (intento + 1)
            print(f"  respuesta {r.status_code}; reintento en {espera} s", flush=True)
            time.sleep(espera)
            continue
        if r.status_code >= 400:
            raise SystemExit(f"el proveedor respondió {r.status_code}: {r.text[:300]}")
        # la latencia registrada es la de la solicitud que respondió, sin las esperas de reintento
        return r.json()["choices"][0]["message"]["content"].strip(), time.perf_counter() - t0
    raise SystemExit("el proveedor no respondió tras seis intentos")


# ------------------------------------------------------------------ recuperación
def con_reglas(frags: list, corpus: list, aviso: bool = False) -> list:
    """Añade al final los fragmentos de reglas que la recuperación no trajo y, si procede el
    aviso, el procedimiento de respuesta a un aviso."""
    fijos = REGLAS + ((PROCEDIMIENTO_AVISO,) if aviso else ())
    titulos = {f.titulo for f in frags} | set(fijos)
    # orden del corpus: el contexto no depende del rango ni sugiere una firma antes que otra
    return [f for f in corpus if f.titulo in titulos]


def indice(corpus: list, modo: str):
    """`hibrida`: BM25 + vectores (Qdrant) con RRF; `lexica`: solo BM25."""
    from turbofan.rag import IndiceLexico
    lex = IndiceLexico(corpus)
    if modo == "lexica":
        return lex
    from turbofan import vectorial
    cli = vectorial.cliente()
    if not cli.collection_exists(vectorial.COLECCION):
        raise SystemExit("La colección de Qdrant no existe: ejecuta el DAG indexar_conocimiento "
                         "(o usa --recuperacion lexica).")
    return vectorial.IndiceHibrido(lex, vectorial.IndiceVectorial(cli))


# ------------------------------------------------------------------ línea base sin LLM
def centroides(firmas_unidad: pd.DataFrame, dominante: dict) -> pd.DataFrame:
    """Firma media al final de la vida de las unidades de desarrollo, por componente dominante."""
    d = firmas_unidad[firmas_unidad.particion == "dev"].copy()
    d["dominante"] = d.unit.astype(int).astype(str).map(dominante)
    return d.groupby("dominante")[XS_VARS].mean()


def clasificar_centroide(s: pd.Series, cent: pd.DataFrame) -> str:
    return ((cent - s[XS_VARS].to_numpy()) ** 2).sum(axis=1).idxmin()


def nombre_componente(dominante: str) -> str:
    return {"turbina de alta": "turbina de alta presión", "turbina de baja": "turbina de baja presión"}.get(dominante, dominante)


__all__ = ["plantilla", "mensaje_hibrido", "mensaje_libre", "generar", "extraer_componente", "sintomas_de",
           "INSTRUCCION_HIBRIDA", "INSTRUCCION_LIBRE", "np"]
