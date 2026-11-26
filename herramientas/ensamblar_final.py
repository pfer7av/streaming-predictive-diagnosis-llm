"""Reúne en reports/final/ el juego de resultados que cita el documento (D-26).

  01_*  caracterización          ← reports/               (sin cambios)
  02_*  modelo y calibración     ← reports/reconstruccion/ (scripts reconstruidos, D-24)
  07_*  sensibilidad al orden    ← reports/reconstruccion/
  03_*  latencia                 ← reports/arquitectura/   (Kafka · Spark · Delta · MLflow, D-25)
  04_*  diagnóstico              ← reports/fase4_50_d35/   (50 casos, diseño híbrido, modelo D-33; D-35)
  04l_* comparación: diseño libre ← reports/fase4_50_d35_libre/ (el modelo de lenguaje redacta todo)
  indices.json                   I₁ … I₄ e I_CG calculados aquí, desde esos archivos

I₁ es la MEDIANA de las réplicas del experimento (03_resumen_replicas.json): la
latencia en la arquitectura real varía entre corridas y una sola réplica no la representa.

    python herramientas/ensamblar_final.py
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import yaml

R = Path(__file__).resolve().parents[1] / "reports"
F = R / "final"
ORIGEN = [
    (R, ["01_degradacion.csv", "01_unidades.csv", "01_estructura.txt"]),
    (R / "reconstruccion", ["02_predicciones_test.csv", "02_por_clase_vuelo.csv", "02_resumen.json",
                            "02_cobertura_por_tramo.csv", "02_variantes_intervalo.json",
                            "07_sensibilidad_orden.csv", "07_sensibilidad_orden.json", "validacion.csv",
                            "08_particion_filas.csv", "08_particion_filas.json",
                            "09_sensibilidad_rmax.csv", "09_sensibilidad_rmax.json",
                            "10_variables_entrada.csv", "10_variables_entrada.json",
                            "11_parametros_salud.csv", "11_firma_sensores.csv", "11_analisis_motor.json",
                            "13_comparacion_modelos.csv", "13_comparacion_modelos_normalizado.csv", "14_ampliacion_datos.csv", "14_modos_por_subconjunto.csv",
                            "15_normalizacion_residuos.csv", "16_equivalencia_flujo.json",
                            "17_firmas_por_unidad.csv", "17_firmas_resumen.json", "18_dos_etapas.json"]),
    (R / "arquitectura", ["03_latencia.csv", "03_resumen_latencia.json", "03_precision_por_rama.csv",
                          "03_M10.csv", "03_resumen_arquitectura.json", "03_replicas.csv",
                          "03_resumen_replicas.json", "05_robustez.json", "19_alertas_en_vivo.csv"]),
    (R / "fase4_50_d35", ["04_diagnosticos.csv", "04_resumen_fidelidad.json"]),
]
# fragmentos que la recuperación entregó en cada caso (corrida sin modelo de lenguaje: la
# recuperación es determinista y no depende de él)
RECUP = R / "fase4_50_d35_recuperacion" / "04_diagnosticos.csv"
# la comparación con el diseño libre se copia con prefijo propio para no confundirla con el oficial
COMPARACION = R / "fase4_50_d35_libre"

F.mkdir(parents=True, exist_ok=True)
faltan = []
for carpeta, nombres in ORIGEN:
    for n in nombres:
        if (carpeta / n).exists():
            shutil.copy2(carpeta / n, F / n)
        else:
            faltan.append(str(carpeta / n))

if RECUP.exists():
    shutil.copy2(RECUP, F / "04_recuperacion.csv")
for n in ("04_diagnosticos.csv", "04_resumen_fidelidad.json"):
    if (COMPARACION / n).exists():
        shutil.copy2(COMPARACION / n, F / n.replace("04_", "04l_"))

cfg = yaml.safe_load((R.parent / "conf" / "config.yaml").read_text(encoding="utf-8"))
alpha = cfg["design"]["alpha"]
w = cfg["indice"]["pesos"]
rep = json.loads((F / "03_resumen_replicas.json").read_text())
arq = json.loads((F / "03_resumen_arquitectura.json").read_text())
m2 = json.loads((F / "02_resumen.json").read_text())
I = {
    "I1": rep["I1"]["mediana"],
    "I1_min": rep["I1"]["min"],
    "I1_max": rep["I1"]["max"],
    "I2": arq["I2_min_por_rama"],
    "I3": 1 - abs(m2["FASE3_PICP_calibrado"] - (1 - alpha)) / (1 - alpha),
}
if (F / "04_resumen_fidelidad.json").exists():
    I["I4"] = json.loads((F / "04_resumen_fidelidad.json").read_text())["F_fidelidad"]
    I["I_CG"] = math.exp(sum(wk * math.log(I[k]) for wk, k in zip(w, ("I1", "I2", "I3", "I4"))))
I["pesos"] = w
I["faltan"] = faltan
(F / "indices.json").write_text(json.dumps(I, indent=2), encoding="utf-8")
print(json.dumps(I, indent=2))
