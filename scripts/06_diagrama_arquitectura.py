#!/usr/bin/env python3
"""
Diagrama de la arquitectura implementada (figura del documento).

Dibuja los componentes tal como corren en docker-compose.yml y el recorrido del dato,
con la correspondencia a los bloques funcionales de ISO 13374-2. No lee resultados: es la
descripción del sistema, y se versiona junto al código para que no diverja de él.

    python3 scripts/06_diagrama_arquitectura.py carpeta_de_salida
"""
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

DESTINO = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
DESTINO.mkdir(parents=True, exist_ok=True)
AZUL, ROJO, VERDE, OCRE, GRIS = "#2F6FB7", "#B33A3A", "#0E9C8E", "#A66A1B", "#555555"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 8, "pdf.fonttype": 42})

fig, ax = plt.subplots(figsize=(7.2, 4.6))
ax.set_xlim(0, 100)
ax.set_ylim(-3, 64)
ax.axis("off")


def caja(x, y, w, h, titulo, sub="", color=AZUL, iso=""):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc=color + "14", ec=color, lw=1.2))
    ax.text(x + w / 2, y + h - 2.2, titulo, ha="center", va="top", fontsize=8.5, weight="bold", color="#222222")
    if sub:
        ax.text(x + w / 2, y + h - 5.6, sub, ha="center", va="top", fontsize=7, color="#333333", linespacing=1.25)
    if iso:
        ax.text(x + w - 0.6, y + 0.8, iso, ha="right", va="bottom", fontsize=6.5, color=color, style="italic")
    return (x, y, w, h)


def flecha(p, q, texto="", color=GRIS, estilo="-|>", ls="-", rad=0.0, dy=1.2):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=estilo, mutation_scale=9, lw=1.0, color=color, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}"))
    if texto:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + dy, texto, ha="center", va="bottom", fontsize=6.5, color=color)


# fila principal: el recorrido del evento
caja(1, 38, 12, 16, "Generador", "DS02 a 1 Hz\n6 000 ev/s\n(aparato\nexperimental)", GRIS)
caja(19, 38, 13, 16, "Apache Kafka", "bus de eventos\n3 particiones\nclave = unidad", AZUL, "DA")
caja(38, 37, 21, 18, "Spark Structured\nStreaming", "\n\nresiduo del estado sano\ncaracterísticas (74)\nmediana + calibración\nconforme cruzada (CV+)",
     AZUL, "DM · SD/HA · PA")
caja(66, 38, 13, 16, "Agente de\ndiagnóstico", "\nplantilla +\nmodelo de\nlenguaje con\ncitas", ROJO, "AG")
caja(86, 38, 13, 16, "Streamlit", "estado por\nunidad e\nintervalo;\nconsulta", ROJO)

# lago, ciclo de vida, orquestación y conocimiento
caja(38, 4, 21, 24, "Delta Lake", "bronze: evento crudo\nsilver: vector por ciclo\ngold: pronóstico\ne intervalo\nobservabilidad:\nlatencia por evento", VERDE)
caja(24, 15, 11.5, 13, "MLflow", "versiones;\nalias «activo»\ny «candidata»", OCRE)
caja(1, 4, 18, 24, "Apache Airflow", "carga inicial\n.h5 → bronze\nreentrenamiento\ny promoción\nrecalibración\nlote horario\nindexar conocimiento", OCRE)
caja(86, 4, 13, 24, "Base de\nconocimiento", "\nQdrant + BM25\n7 documentos\n15 fragmentos\ncon\nprocedencia", ROJO)

flecha((13.6, 46), (18.4, 46), "eventos", dy=1.0)
flecha((32.6, 46), (37.4, 46), "lote", dy=1.0)
flecha((59.6, 46), (65.4, 46), "disparo", dy=1.0)
flecha((79.6, 46), (85.4, 46))
flecha((48.5, 36.4), (48.5, 28.6))
ax.text(49.3, 31.5, "escribe", fontsize=6.5, color=VERDE)
flecha((31, 28.6), (40.5, 36.4), "", OCRE)
ax.text(28.0, 33.0, "modelo\nactivo", fontsize=6.5, color=OCRE, ha="center")
flecha((19.6, 21.5), (23.4, 21.5), "", OCRE)
ax.text(21.6, 23.6, "registra", fontsize=5.8, color=OCRE, ha="center")
flecha((19.6, 8), (37.4, 8), "lee / escribe", OCRE, dy=0.8)
flecha((59.6, 18), (91.5, 37.4), "", VERDE, ls=":")
ax.text(74.5, 24.0, "gold", fontsize=6.5, color=VERDE)
flecha((90.5, 28.6), (74.5, 37.4), "", ROJO)
ax.text(94.5, 32.0, "fragmentos", fontsize=6.5, color=ROJO, ha="center")
# ingesta de conocimiento: el DAG diario embebe e indexa los documentos (D-35)
flecha((10, 3.6), (10, 1.4), "", OCRE, estilo="-")
flecha((10, 1.4), (92.5, 1.4), "", OCRE, estilo="-")
flecha((92.5, 1.4), (92.5, 3.6), "", OCRE)
ax.text(72, -1.4, "indexa (DAG diario)", fontsize=6.5, color=OCRE, ha="center")

ax.text(50, 61.5, "Docker Compose · una estación de trabajo", ha="center", fontsize=7.5, color=GRIS)
ax.text(50, 58.6, "DA, DM, SD, HA, PA, AG: bloques funcionales de ISO 13374-2:2007", ha="center", fontsize=6.5,
        color=GRIS, style="italic")
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(DESTINO / f"fig_05_arquitectura.{ext}", dpi=200 if ext == "png" else None)
print("fig_05_arquitectura")
