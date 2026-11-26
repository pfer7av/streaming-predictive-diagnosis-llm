#!/usr/bin/env python3
"""
Figuras del trabajo de investigación, generadas desde los archivos de resultados.

Reconstrucción del 2026-11-16: el 05_figuras.py original se perdió con el servidor.
Se rehízo desde los mismos archivos de reports/, con dos cambios deliberados:
  - letra sin remates (Liberation Sans, métricamente igual a Arial), como el texto;
  - sin título interno: el título lo pone la leyenda de la figura en el documento.

    python3 scripts/05_figuras.py reports carpeta_de_salida
"""
import csv, sys, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

ORIGEN = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
DESTINO = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else ORIGEN)
DESTINO.mkdir(parents=True, exist_ok=True)

# Paleta validada: azul, rojo, verde azulado, ocre. Cada serie lleva además una
# codificación secundaria (marcador, trazo o trama) para leerse en blanco y negro.
AZUL, ROJO, VERDE, OCRE, GRIS = "#2F6FB7", "#B33A3A", "#0E9C8E", "#A66A1B", "#555555"

plt.rcParams.update({
    "font.family": "Liberation Sans",
    "font.size": 9, "axes.labelsize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#DDDDDD", "grid.linewidth": 0.6,
    "pdf.fonttype": 42, "ps.fonttype": 42,
})
coma = FuncFormatter(lambda v, _: (f"{v:g}").replace(".", ","))
miles = FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", " "))

def leer(nombre):
    return list(csv.DictReader(open(ORIGEN / nombre, encoding="utf-8")))

def guardar(fig, nombre):
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(DESTINO / f"{nombre}.{ext}", dpi=200 if ext == "png" else None)
    plt.close(fig)
    print("  ", nombre)

# ---------------------------------------------------------------- Figura: latencia
lat = leer("03_latencia.csv")
cont = next(r for r in lat if r["configuracion"] == "continuo")
lotes = [r for r in lat if r["configuracion"] != "continuo"]
P = [float(r["periodo_s"]) for r in lotes]
media = [float(r["lat_media_ms"]) for r in lotes]
p95 = [float(r["lat_p95_ms"]) for r in lotes]
delta = float(cont["M10_predicho_ms"])
fig, ax = plt.subplots(figsize=(6.0, 3.3))
xs = [0.5 + i * 0.25 for i in range(int((22 - 0.5) / 0.25) + 1)]
amp = ORIGEN / "03_resumen_arquitectura.json"
if amp.exists():                     # arquitectura completa: M10 es cota inferior; se añade el ajuste ampliado
    import json
    a = json.loads(amp.read_text())
    d0, k = a["ampliado_delta0_ms"], a["ampliado_kappa"]
    ax.plot(xs, [x / 2 * 1000 for x in xs], "-", color=GRIS, lw=0.8, label=r"Cota inferior: $P/2$")
    ax.plot(xs, [x / 2 * 1000 + delta for x in xs], ":", color=GRIS, lw=1.2, label=r"M10: $P/2 + \delta$")
    ax.plot(xs, [x * 1000 * (0.5 + k) + d0 for x in xs], "-.", color=GRIS, lw=1.0, label=r"Ajuste ampliado: $P/2 + \delta_0 + \kappa P$")
else:
    ax.plot(xs, [x / 2 * 1000 + delta for x in xs], ":", color=GRIS, lw=1.2, label=r"Modelo M10: $P/2 + \delta$")
ax.plot(P, media, "-s", color=ROJO, mfc="white", mew=1.4, ms=6, label="Por lotes, media")
ax.plot(P, p95, "--^", color=OCRE, mfc="white", mew=1.4, ms=6, label="Por lotes, percentil 95")
ax.axhline(float(cont["lat_p95_ms"]), color=AZUL, lw=1.8, label="Continuo, percentil 95")
ax.set_yscale("log")
ax.yaxis.set_major_formatter(miles); ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_yticks([500, 1000, 2000, 5000, 10000, 20000, 50000])
ax.set_xlabel("Periodo de programación del lote, $P$ (s)")
ax.set_ylabel("Latencia de predicción (ms)")
ax.set_xlim(0, 22)
ax.set_xticks([0, 5, 10, 15, 20]); ax.xaxis.set_major_formatter(coma)
ax.legend(loc="upper left", frameon=False)
guardar(fig, "fig_01_latencia")

# ---------------------------------------------------------------- Figura: cobertura por clase
cls = sorted(leer("02_por_clase_vuelo.csv"), key=lambda r: r["clase_vuelo"])
uni = {r["clase_vuelo"]: r["unidades"].strip("[]") for r in cls}
sin = [float(r["PICP_sin_calibrar"]) for r in cls]
con = [float(r["PICP_calibrado"]) for r in cls]
fig, ax = plt.subplots(figsize=(6.0, 3.3))
x = range(len(cls)); w = 0.36
ax.bar([i - w/2 for i in x], sin, w, color="white", edgecolor=ROJO, hatch="////", lw=1.0, label="Sin calibrar")
b = ax.bar([i + w/2 for i in x], con, w, color=AZUL, label="Calibrado (variante adoptada)")
for rect, v in zip(b, con):
    ax.text(rect.get_x() + rect.get_width()/2, v + 0.006, f"{v:.3f}".replace(".", ","), ha="center", va="bottom", fontsize=8)
ax.axhline(0.90, color="black", ls="--", lw=1.0)
ax.text(-0.42, 0.905, "Cobertura nominal 0,90", fontsize=8, va="bottom", ha="left")
ax.set_xticks(list(x), [f"Clase {r['clase_vuelo']}\n(unidad {uni[r['clase_vuelo']]})" for r in cls])
ax.set_ylabel("Cobertura empírica del intervalo (PICP)")
ax.set_ylim(0.60, 1.05); ax.yaxis.set_major_formatter(coma)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper right", frameon=False, ncol=2, bbox_to_anchor=(1.0, 1.16))
guardar(fig, "fig_02_cobertura_por_clase")

# ---------------------------------------------------------------- Figura: inicio de degradación
deg = sorted(leer("01_degradacion.csv"), key=lambda r: float(r["rul_en_inicio"]))
rul = [float(r["rul_en_inicio"]) for r in deg]
nom = [f"Unidad {int(float(r['unit']))}" for r in deg]
fig, ax = plt.subplots(figsize=(6.0, 3.0))
ax.hlines(range(len(deg)), 0, rul, color=GRIS, lw=1.0)
ax.plot(rul, range(len(deg)), "o", color=VERDE, ms=6)
rmax = max(rul)
ax.axvline(rmax, color=ROJO, ls="--", lw=1.2)
ax.text(rmax - 0.8, len(deg) - 0.6, r"$R_{\max} = %d$" % rmax, color=ROJO, ha="right", fontsize=8)
ax.set_yticks(range(len(deg)), nom)
ax.set_xlabel("Vida útil remanente al inicio de la degradación observable (ciclos)")
ax.set_xlim(0, 80); ax.grid(axis="y", visible=False)
guardar(fig, "fig_03_inicio_degradacion")

# ---------------------------------------------------------------- Figura: intervalo de la unidad 14
pred = [r for r in leer("02_predicciones_test.csv") if float(r["unit"]) == 14]
pred.sort(key=lambda r: float(r["cycle"]))
c = [float(r["cycle"]) for r in pred]
y = [float(r["y"]) for r in pred]; yh = [float(r["pred"]) for r in pred]
lo = [float(r["lo"]) for r in pred]; hi = [float(r["hi"]) for r in pred]
fuera = [(ci, yi) for ci, yi, l, h in zip(c, y, lo, hi) if not (l <= yi <= h)]
fig, ax = plt.subplots(figsize=(6.0, 3.3))
ax.fill_between(c, lo, hi, color=AZUL, alpha=0.18, lw=0, label="Intervalo calibrado, 90 %")
ax.plot(c, yh, "-", color=AZUL, lw=1.3, label="Estimación puntual")
ax.plot(c, y, "--", color="black", lw=1.2, label="Vida remanente real")
ax.plot([f[0] for f in fuera], [f[1] for f in fuera], "o", color=ROJO, ms=4, label=f"Fuera del intervalo ({len(fuera)})")
ax.set_xlabel("Ciclo de vuelo"); ax.set_ylabel("Vida útil remanente (ciclos)")
ax.legend(loc="upper right", frameon=False)
guardar(fig, "fig_04_intervalo_unidad")
print(f"unidad 14: {len(pred)} ciclos, {len(fuera)} fuera del intervalo")
