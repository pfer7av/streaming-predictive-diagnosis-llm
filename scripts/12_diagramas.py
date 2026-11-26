#!/usr/bin/env python3
"""
Diagramas del documento que describen el procedimiento y el sistema físico (no leen resultados):

  fig_06_turbofan        esquema del motor de dos ejes con sus estaciones y sensores
  fig_07_flujo_general   diagrama de flujo de las cuatro fases
  fig_08 … fig_11        diagrama de flujo de cada fase

    python3 scripts/12_diagramas.py carpeta_de_salida
"""
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

DESTINO = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
DESTINO.mkdir(parents=True, exist_ok=True)
AZUL, ROJO, VERDE, OCRE, GRIS = "#2F6FB7", "#B33A3A", "#0E9C8E", "#A66A1B", "#555555"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 8, "pdf.fonttype": 42})


def guardar(fig, nombre):
    for ext in ("pdf", "png"):
        fig.savefig(DESTINO / f"{nombre}.{ext}", dpi=200 if ext == "png" else None, bbox_inches="tight")
    plt.close(fig)
    print(nombre)


# =================================================================== diagramas de flujo
class Flujo:
    """Diagrama de flujo vertical: terminales, procesos, decisiones y entradas/salidas."""
    W, H, GAP = 58.0, 7.6, 3.6

    def __init__(self, n_alto, ancho=100):
        self.fig, self.ax = plt.subplots(figsize=(6.3, 6.3))
        self.ax.set_xlim(0, ancho)
        self.ax.set_ylim(-n_alto * 1.0, 2)
        self.ax.axis("off")
        self.y = 0.0
        self.x = ancho / 2
        self.prev = None
        self.nodos = {}

    def _alto(self, texto, tipo):
        h = 3.2 + 2.5 * (texto.count("\n") + 1)
        return h * (1.5 if tipo == "decision" else 1.0)

    def _caja(self, x, y, texto, tipo, color, w=None):
        w = w or self.W
        h = self._alto(texto, tipo) / (1.5 if tipo == "decision" else 1.0)
        if tipo == "terminal":
            p = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=3.0",
                               fc=color + "22", ec=color, lw=1.1)
        elif tipo == "decision":
            p = Polygon([(x, y + h * 0.78), (x + w / 2, y), (x, y - h * 0.78), (x - w / 2, y)],
                        closed=True, fc="#FFFFFF", ec=color, lw=1.1)
        elif tipo == "datos":
            d = 2.0
            p = Polygon([(x - w / 2 + d, y + h / 2), (x + w / 2 + d, y + h / 2), (x + w / 2 - d, y - h / 2),
                         (x - w / 2 - d, y - h / 2)], closed=True, fc=color + "14", ec=color, lw=1.0)
        else:
            p = Rectangle((x - w / 2, y - h / 2), w, h, fc=color + "12", ec=color, lw=1.0)
        self.ax.add_patch(p)
        self.ax.text(x, y, texto, ha="center", va="center", fontsize=7.2, linespacing=1.15, color="#1a1a1a")

    def _flecha(self, p, q, texto="", lado="right", rad=0.0):
        self.ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, lw=0.9, color=GRIS,
                                          connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
        if texto:
            self.ax.text((p[0] + q[0]) / 2 + (1.2 if lado == "right" else -1.2), (p[1] + q[1]) / 2, texto,
                         fontsize=6.8, color=GRIS, ha="left" if lado == "right" else "right", va="center")

    def paso(self, texto, tipo="proceso", color=AZUL, clave=None, etiqueta=""):
        h = self._alto(texto, tipo)
        if self.prev is not None:
            yb = self.prev[1] - self.prev[2] / 2
            self.y = yb - self.GAP - h / 2
            self._flecha((self.x, yb), (self.x, self.y + h / 2), etiqueta)
        self._caja(self.x, self.y, texto, tipo, color)
        self.prev = (self.x, self.y, h)
        if clave:
            self.nodos[clave] = (self.x, self.y, h)
        return self

    def lazo(self, desde, hasta, texto, x_off=30):
        """Rama que vuelve hacia arriba por el costado derecho."""
        x0, y0, _ = self.nodos[desde]
        x1, y1, _ = self.nodos[hasta]
        xr = x0 + self.W / 2 + 5
        self.ax.plot([x0 + self.W / 2, xr, xr], [y0, y0, y1], color=GRIS, lw=0.9)
        self.ax.add_patch(FancyArrowPatch((xr, y1), (x1 + self.W / 2, y1), arrowstyle="-|>", mutation_scale=8,
                                          lw=0.9, color=GRIS, shrinkA=0, shrinkB=0))
        self.ax.text(xr + 1.0, (y0 + y1) / 2, texto, fontsize=6.8, color=GRIS, ha="left", va="center")

    def lateral(self, desde, texto, etiqueta, color=OCRE, lado=1):
        """Caja a un costado de una decisión (salida alternativa que no vuelve)."""
        x0, y0, _ = self.nodos[desde]
        xc = x0 + lado * (self.W / 2 + 22)
        self._flecha((x0 + lado * self.W / 2, y0), (xc - lado * 18, y0), etiqueta, "right" if lado > 0 else "left")
        self._caja(xc, y0, texto, "proceso", color, w=34)

    def cerrar(self, nombre):
        ys = self.prev[1] - self.prev[2] / 2 - 1.5
        self.ax.set_ylim(ys, 4.5)
        self.ax.set_aspect("equal")
        self.fig.set_size_inches(5.6, (4.5 - ys) * 5.6 / 100)
        guardar(self.fig, nombre)


# ---------------------------------------------------------------- general
f = Flujo(66)
f.paso("Inicio", "terminal", GRIS)
f.paso("N-CMAPSS, subconjunto DS02 (.h5)\n18 variables medibles a 1 Hz", "datos", GRIS)
f.paso("Fase 1 · Canal de datos\nKafka → Spark (continuo y por lotes) → Delta\ncaracterísticas por ciclo y latencia por evento", color=AZUL)
f.paso("Fase 2 · Modelo de pronóstico\nresiduo respecto del estado sano; mediana por\npotenciación del gradiente, pliegues por unidad", color=AZUL, clave="f2")
f.paso("Fase 3 · Calibración de la incertidumbre\nCV+ por unidad: intervalo al 90 %", color=VERDE, clave="f3")
f.paso("¿Cobertura e información\nadecuadas por clase y tramo?", "decision", VERDE, clave="d3")
f.paso("Fase 4 · Diagnóstico\nplantilla + síntomas → recuperación híbrida →\nmodelo de lenguaje con citas → verificación", color=ROJO, etiqueta="sí")
f.paso("Integración: índice I_CG\ncontraste de hipótesis", color=OCRE)
f.paso("Fin", "terminal", GRIS)
f.lazo("d3", "f2", "no: revisar la variante")
f.cerrar("fig_07_flujo_general")

# ---------------------------------------------------------------- fase 1
f = Flujo(74)
f.paso("Inicio", "terminal", GRIS)
f.paso("Leer DS02: condición de vuelo (W),\nseñales físicas (X_s) y auxiliares (A)", "datos", GRIS)
f.paso("Generador: emitir cada observación como\nevento al tópico de Kafka (3 particiones)", color=AZUL, clave="emit")
f.paso("Spark Structured Streaming: micro-lote\ncontinuo o cada P s (P = 1, 5, 20)", color=AZUL)
f.paso("Persistir el evento crudo (bronze)\ny actualizar el acumulador del ciclo", color=AZUL)
f.paso("Pronosticar con el modelo activo de MLflow;\npublicar silver y gold", color=AZUL)
f.paso("Registrar la latencia de cada evento\n(emisión → publicación)", color=VERDE, clave="lat")
f.paso("¿Se procesaron todos\nlos eventos?", "decision", VERDE, clave="d1")
f.paso("Percentiles p50, p95, p99; throughput;\nU de Mann-Whitney; I₁ y cota P/2", color=OCRE, etiqueta="sí")
f.paso("Fin", "terminal", GRIS)
f.lazo("d1", "emit", "no")
f.cerrar("fig_08_flujo_fase1")

# ---------------------------------------------------------------- fase 2
f = Flujo(70)
f.paso("Inicio", "terminal", GRIS)
f.paso("Etiqueta: vida remanente con tope\nR_max = 72 ciclos", color=AZUL)
f.paso("Partición por unidad: desarrollo (6)\ny prueba (3), según el conjunto", color=AZUL)
f.paso("Para la unidad u de desarrollo: normalizador\nde estado sano con los 10 primeros ciclos\nde las otras cinco (polinomio de grado 3 en W)", color=AZUL, clave="u")
f.paso("Residuo de las 14 señales y agregación por ciclo:\n74 características (media, desv., mín., máx.)", color=AZUL)
f.paso("Entrenar la mediana con las otras cinco", color=AZUL)
f.paso("¿Quedan unidades\nsin excluir?", "decision", AZUL, clave="d2")
f.paso("Pronóstico central: media de los seis modelos", color=AZUL, etiqueta="no")
f.paso("RMSE y puntaje asimétrico en prueba;\nprecisión por rama (continuo frente a lotes)", color=OCRE)
f.paso("I₂ = 1 − |RMSE_str − RMSE_bat| / RMSE_bat", color=OCRE)
f.paso("Fin", "terminal", GRIS)
f.lazo("d2", "u", "sí: siguiente unidad")
f.cerrar("fig_09_flujo_fase2")

# ---------------------------------------------------------------- fase 3
f = Flujo(70)
f.paso("Inicio", "terminal", GRIS)
f.paso("Error absoluto de cada unidad de desarrollo\ncon el modelo que no la vio (446 residuos)", color=VERDE, clave="res")
f.paso("Para cada caso: combinar las predicciones\nde los pliegues con sus residuos", color=VERDE)
f.paso("Límites: cuantiles de orden (1−α)(n+1);\nrecortar a [0, R_max]", color=VERDE)
f.paso("Cobertura (PICP) y amplitud (MPIW):\nglobal, por clase y por tramo de vida", color=OCRE)
f.paso("¿Cobertura e información\nadecuadas?", "decision", VERDE, clave="d3")
f.paso("I₃; contrato de datos del intervalo\nhacia la capa de diagnóstico", color=OCRE, etiqueta="sí")
f.paso("Fin", "terminal", GRIS)
f.lazo("d3", "res", "no: revisar la variante")
f.cerrar("fig_10_flujo_fase3")

# ---------------------------------------------------------------- fase 4
f = Flujo(74)
f.paso("Inicio", "terminal", GRIS)
f.paso("Pronóstico e intervalo del ciclo", "datos", GRIS, clave="pron")
f.paso("¿Límite superior < 30 ciclos\no solicitud explícita?", "decision", ROJO, clave="d4")
f.paso("Plantilla: intervalo, estimación central\ny decisión de aviso (la escribe el sistema)", color=ROJO, etiqueta="sí")
f.paso("Síntomas: residuo de cada señal respecto\ndel estado sano; estadísticos de flota", color=ROJO)
f.paso("Recuperación híbrida (BM25 + Qdrant, RRF)\nmás reglas y firmas fijas en el contexto", color=ROJO)
f.paso("Modelo de lenguaje: explicación del componente\ncon citas [n]; temperatura 0, tres repeticiones", color=ROJO)
f.paso("El sistema añade la lista de fuentes\na partir de los números citados", color=ROJO)
f.paso("Verificación: c, g, r y F; citas (validez,\ncobertura, soporte); componente", color=OCRE)
f.paso("Fin", "terminal", GRIS)
f.lazo("d4", "pron", "no: siguiente ciclo")
f.cerrar("fig_11_flujo_fase4")


# =================================================================== corte del turbofán con sus sensores
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
METAL, METAL2, OSC = "#C9CED6", "#AEB5BF", "#5B6470"
TEMP, PRES, VEL, FLU = "#C0392B", "#1F5FA8", "#7D3C98", "#B9770E"
fig, ax = plt.subplots(figsize=(7.4, 4.6))
ax.set_xlim(-2, 96); ax.set_ylim(-40, 44); ax.set_aspect("equal"); ax.axis("off")
METAL, METAL2, OSC = "#C9CED6", "#AEB5BF", "#5B6470"
TEMP, PRES, VEL, FLU = "#C0392B", "#1F5FA8", "#7D3C98", "#B9770E"

def sim(pts, **kw):  # dibuja la mitad superior y su reflejo
    ax.add_patch(Polygon(pts, closed=True, **kw))
    ax.add_patch(Polygon([(x, -y) for x, y in pts], closed=True, **kw))

def perfil(xs, ys):
    return lambda x: np.interp(x, xs, ys)
casing = perfil([16, 24, 38, 47, 52, 64, 80], [13, 12, 9.5, 9.5, 10, 12.5, 8.5])
hub = perfil([16, 24, 38, 47, 52, 64, 80], [5, 6, 7, 7, 6.5, 6, 3.5])

# góndola (nacelle)
sim([(4, 25.5), (10, 27.6), (30, 28.2), (52, 26.6), (62, 23.6), (62, 22.0), (52, 24.4), (30, 25.6), (10, 25.4), (5, 24.3)],
    fc=METAL, ec=OSC, lw=0.9)
# capota del núcleo (exterior) desde el divisor hasta la tobera
xs = np.linspace(16, 80, 60)
up = [(x, casing(x) + 1.6) for x in xs] + [(x, casing(x)) for x in xs[::-1]]
sim(up, fc=METAL2, ec=OSC, lw=0.8)
# cubo (hub) del núcleo
xs2 = np.linspace(16, 80, 60)
hb = [(x, hub(x)) for x in xs2] + [(80, 0), (16, 0)]
sim(hb, fc="#E7EAEE", ec=OSC, lw=0.6)
# cono de escape y spinner
sim([(80, 3.5), (88, 0.0), (80, 0)], fc=METAL2, ec=OSC, lw=0.8)
sim([(1.5, 0), (9.5, 5.8), (11.5, 6.0), (11.5, 0)], fc=METAL2, ec=OSC, lw=0.8)
# álabes del ventilador
sim([(10.2, 6.0), (12.8, 6.0), (13.4, 25.0), (9.6, 25.0)], fc="#9FB4CC", ec=OSC, lw=0.8)
# cámara de flujo: álabes de compresores y turbinas
def fila(x, w, col):
    sim([(x, hub(x) + 0.3), (x + w, hub(x) + 0.3), (x + w, casing(x) - 0.3), (x, casing(x) - 0.3)], fc=col, ec=OSC, lw=0.4)
for x in (17.5, 19.8, 22.1):                 fila(x, 1.1, "#B9C7D9")   # LPC
for x in np.linspace(25.5, 36.5, 7):         fila(x, 0.9, "#9FB4CC")   # HPC
for x in (48.3, 50.4):                       fila(x, 1.1, "#E0A96D")   # HPT
for x in np.linspace(53.6, 62.2, 5):         fila(x, 1.2, "#EBC59A")   # LPT
# cámara de combustión
sim([(39.5, 7.6), (46.5, 7.6), (47.2, 8.4), (46.5, 9.2), (39.5, 9.2), (39.0, 8.4)], fc="#F3B48B", ec="#B5512A", lw=0.7)
ax.plot([41, 43, 45], [8.4, 8.4, 8.4], color="#D35400", lw=1.4)
# ejes
ax.add_patch(Rectangle((11.5, -0.9), 54, 1.8, fc="#8E99A6", ec=OSC, lw=0.5))       # eje de baja
sim([(26, 2.2), (51, 2.2), (51, 3.4), (26, 3.4)], fc="#6F7B88", ec=OSC, lw=0.5)    # eje de alta (tubo)
# flujos
for y in (19, -19):
    ax.add_patch(FancyArrowPatch((20, y), (58, y * 0.98), arrowstyle="-|>", mutation_scale=9, color="#4A90C2", lw=1.0))
ax.text(39, 20.3, "flujo de derivación", ha="center", fontsize=7, color="#2C6E9E")
ax.add_patch(FancyArrowPatch((-1, 15), (8, 15), arrowstyle="-|>", mutation_scale=9, color="#4A90C2", lw=1.0))
ax.text(-1, 16.3, "aire", fontsize=7, color="#2C6E9E")
ax.add_patch(FancyArrowPatch((82, 6.5), (93, 6.5), arrowstyle="-|>", mutation_scale=9, color="#C0392B", lw=1.0))
ax.text(87.5, 7.8, "gases", fontsize=7, color="#C0392B", ha="center")

# sensores (mitad superior) con llamadas
def sensor(x, y, tipo, etiqueta, lx, ly, ha="center"):
    m = {"T": ("o", TEMP), "P": ("s", PRES), "N": ("^", VEL), "W": ("D", FLU)}[tipo]
    ax.plot([x, lx], [y, ly - 1.0], color="#7F8C8D", lw=0.6, zorder=4)
    ax.plot(x, y, m[0], ms=6.5, mfc=m[1], mec="white", mew=0.9, zorder=6)
    ax.text(lx, ly, etiqueta, ha=ha, va="bottom", fontsize=7.6, weight="bold", color=m[1], zorder=6)
mid = lambda x: (hub(x) + casing(x)) / 2
sensor(6.5, 17.5, "T", "T2", 3, 31); sensor(7.5, 13.5, "P", "P2", 7.5, 34.5)
sensor(14.6, 20.5, "P", "P21", 12.5, 31)
sensor(27, 18.6, "P", "P15", 20, 34.5)
sensor(24.4, mid(24.4) + 1.6, "T", "T24", 25.5, 31); sensor(24.4, mid(24.4) - 1.6, "P", "P24", 30.5, 34.5)
sensor(38.4, mid(38.4) + 1.2, "T", "T30", 35, 31); sensor(38.4, mid(38.4) - 1.4, "P", "Ps30", 40.0, 34.5)
sensor(47.9, mid(47.9), "P", "P40", 45.5, 31)
sensor(52.3, mid(52.3), "T", "T48", 51, 34.5)
sensor(63.8, mid(63.8) + 1.4, "T", "T50", 61, 31); sensor(63.8, mid(63.8) - 1.6, "P", "P50", 66.5, 34.5)
sensor(42.5, 9.2, "W", "Wf", 56, 31)
def eje(x, y, txt, dx):
    ax.plot(x, y, "^", ms=7, mfc=VEL, mec="white", mew=0.9, zorder=6)
    ax.text(x + dx, y, txt, ha="left", va="center", fontsize=7.6, weight="bold", color=VEL, zorder=7,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))
eje(18, 0.0, "Nf (eje de baja)", 1.2)
eje(33, 2.8, "Nc (eje de alta)", 1.2)

# componentes (mitad inferior)
def comp(x, y, texto, ty):
    ax.plot([x, x], [y, ty + 2.2], color="#95A5A6", lw=0.5)
    ax.text(x, ty, texto, ha="center", va="top", fontsize=7.2, color="#2C3E50")
A, B = -29.0, -34.5
comp(11.5, -24, "Ventilador", A); comp(20.5, -9, "Compresor\nde baja (LPC)", B); comp(31, -8, "Compresor\nde alta (HPC)", A)
comp(43, -8.4, "Cámara de\ncombustión", B); comp(51, -8, "Turbina de\nalta (HPT)", A); comp(59, -9, "Turbina de\nbaja (LPT)", B)
comp(73, -7.5, "Tobera", A)
ax.annotate("", xy=(66, -1.6), xytext=(66, -1.6))
ax.legend(handles=[Line2D([], [], ls="", marker="o", mfc=TEMP, mec="white", ms=7, label="Temperatura"),
                   Line2D([], [], ls="", marker="s", mfc=PRES, mec="white", ms=7, label="Presión"),
                   Line2D([], [], ls="", marker="^", mfc=VEL, mec="white", ms=7, label="Velocidad de eje"),
                   Line2D([], [], ls="", marker="D", mfc=FLU, mec="white", ms=7, label="Flujo de combustible")],
          loc="upper center", bbox_to_anchor=(0.5, 1.04), ncol=4, frameon=False, fontsize=8, handletextpad=0.3)
guardar(fig, "fig_06_turbofan")
