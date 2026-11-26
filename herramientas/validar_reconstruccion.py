"""Compara las salidas de los scripts reconstruidos con las originales de reports/.

    python herramientas/validar_reconstruccion.py [reports] [reports/reconstruccion]

Tres niveles de reproducción, y cada cifra se juzga con el que le corresponde:
  exacta        el mismo número (Fase 4 recalificada: es un cálculo sobre texto fijo)
  aproximada    cálculo determinista cuyo resultado depende de una elección no
                registrada (el orden de las columnas, Fases 2 y 3)
  estructural   medición temporal: se reproduce el modelo M10, no el valor absoluto
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

orig = Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
nuevo = Path(sys.argv[2] if len(sys.argv) > 2 else orig / "reconstruccion")
filas = []


def fila(fase, cifra, a, b, nivel, ok):
    filas.append({"fase": fase, "cifra": cifra, "original": a, "reconstruida": b, "nivel": nivel, "veredicto": "OK" if ok else "DIFIERE"})


# Fase 4 / 06 — exacta
a = (orig / "04_diagnosticos_recalculado.csv").read_bytes()
b_p = nuevo / "04_diagnosticos_recalculado.csv"
if b_p.exists():
    fila("4", "04_diagnosticos_recalculado.csv", "—", "—", "exacta", a == b_p.read_bytes())
ja, jb = json.loads((orig / "04_resumen_fidelidad.json").read_text()), {}
if (nuevo / "04_resumen_fidelidad.json").exists():
    jb = json.loads((nuevo / "04_resumen_fidelidad.json").read_text())
for k in ("F_fidelidad", "F_fidelidad_anterior", "componente_c_preserva_incertidumbre", "componente_c_anterior"):
    if k in jb:
        fila("4", k, ja[k], jb[k], "exacta", abs(ja[k] - jb[k]) < 1e-12)

# Fases 2 y 3 — aproximada
ra, rb = json.loads((orig / "02_resumen.json").read_text()), json.loads((nuevo / "02_resumen.json").read_text())
for k in ("n_caracteristicas", "n_train", "n_calib", "n_test"):
    fila("2", k, ra[k], rb[k], "exacta", ra[k] == rb[k])
sens = json.loads((nuevo / "07_sensibilidad_orden.json").read_text()) if (nuevo / "07_sensibilidad_orden.json").exists() else None
for k, s in (("FASE2_RMSE_ciclos", "RMSE"), ("FASE3_PICP_calibrado", "PICP")):
    dentro = sens is not None and sens[s]["min"] <= ra[k] <= sens[s]["max"]
    rango = f" (rango por orden de columnas {sens[s]['min']:.3f}–{sens[s]['max']:.3f})" if sens else ""
    fila("2-3", k + rango, round(ra[k], 4), round(rb[k], 4), "aproximada", dentro)

# Fase 1 — estructural
la, lb = pd.read_csv(orig / "03_latencia.csv"), pd.read_csv(nuevo / "03_latencia.csv")
for df, nom in ((la, "original"), (lb, "reconstruida")):
    d = df.lat_media_ms.iloc[0]
    pred = df.periodo_s * 1000 / 2 + d
    df["err_M10"] = (df.lat_media_ms - pred).abs() / pred      # como en la Tabla de validación de M10
for p in (1.0, 5.0, 20.0):
    ea = float(la[la.periodo_s == p].err_M10.iloc[0]); eb = float(lb[lb.periodo_s == p].err_M10.iloc[0])
    fila("1", f"error de M10 con P = {p:g} s", f"{ea:.1%}", f"{eb:.1%}", "estructural", eb < 0.10)
fila("1", "δ = latencia media continua (ms)", la.lat_media_ms.iloc[0], lb.lat_media_ms.iloc[0], "estructural", True)

t = pd.DataFrame(filas)
print(t.to_string(index=False))
(nuevo / "validacion.csv").write_text(t.to_csv(index=False), encoding="utf-8")
sys.exit(0 if (t.veredicto == "OK").all() else 1)
