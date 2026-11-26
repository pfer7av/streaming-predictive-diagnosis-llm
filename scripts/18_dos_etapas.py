#!/usr/bin/env python3
"""
Experimento de dos etapas (D-34): ¿mejora el pronóstico si primero se identifica el modo de
falla y luego se usa un modelo especialista entrenado solo con unidades de ese modo?

Se compara, con el protocolo de la tesis (cada unidad de desarrollo se evalúa con modelos
que no la vieron), un modelo global con un especialista al que se le da el modo correcto
(el mejor caso posible para la segunda etapa), y se mide cuán bien se puede identificar el
modo con un clasificador. Características sin normalizar, como en el experimento original.

    python scripts/18_dos_etapas.py [carpeta_de_salida]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from turbofan import modelo  # noqa: E402
from turbofan.datos import caracteristicas_por_ciclo, columnas_caracteristicas, etiqueta, leer_particion  # noqa: E402
from turbofan.paths import REPO_ROOT, subset_path  # noqa: E402

R = 72.0


def main() -> None:
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "reports" / "reconstruccion"
    modos = json.loads((REPO_ROOT / "reports" / "reconstruccion" / "11_analisis_motor.json").read_text(encoding="utf-8"))["modos_por_unidad"]
    ruta = subset_path("accuracy")
    dev = caracteristicas_por_ciclo(leer_particion(ruta, "dev"))
    test = caracteristicas_por_ciclo(leer_particion(ruta, "test"))
    for d in (dev, test):
        d["modo"] = d.unit.astype(int).astype(str).map(modos)
    cols = columnas_caracteristicas()

    def ajustar(d):
        return GradientBoostingRegressor(loss="quantile", alpha=0.5, **modelo.HIPERPARAMETROS).fit(
            d[cols].to_numpy(), etiqueta(d.RUL, R))

    def rmse(m, d):
        return float(np.sqrt(np.mean((m.predict(d[cols].to_numpy()) - etiqueta(d.RUL, R)) ** 2)))

    por_unidad = []
    for u in sorted(dev.unit.unique()):
        ent, ev = dev[dev.unit != u], dev[dev.unit == u]
        modo_u = ev.modo.iloc[0]
        esp = ent[ent.modo == modo_u]
        clf = GradientBoostingClassifier(random_state=0).fit(ent[cols], ent.modo)
        por_unidad.append({"unidad": int(u), "modo": modo_u, "RMSE_global": rmse(ajustar(ent), ev),
                           "RMSE_especialista": rmse(ajustar(esp), ev), "unidades_especialista": int(esp.unit.nunique()),
                           "acierto_clasificador_modo": float((clf.predict(ev[cols]) == ev.modo.to_numpy()).mean())})
    glob, esp = ajustar(dev), ajustar(dev[dev.modo == test.modo.iloc[0]])
    r = {"por_unidad": por_unidad,
         "RMSE_global_fuera_de_muestra": float(np.sqrt(np.mean([p["RMSE_global"] ** 2 for p in por_unidad]))),
         "RMSE_especialista_fuera_de_muestra": float(np.sqrt(np.mean([p["RMSE_especialista"] ** 2 for p in por_unidad]))),
         "RMSE_global_prueba": rmse(glob, test), "RMSE_especialista_prueba": rmse(esp, test),
         "acierto_clasificador_min": min(p["acierto_clasificador_modo"] for p in por_unidad),
         "acierto_clasificador_max": max(p["acierto_clasificador_modo"] for p in por_unidad),
         "nota": "características sin normalizar; el especialista recibe el modo correcto (cota optimista de la segunda etapa)"}
    (salida / "18_dos_etapas.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "por_unidad"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
