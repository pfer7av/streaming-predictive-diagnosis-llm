#!/usr/bin/env python3
"""
Tabla de las 18 variables de entrada: significado, unidad y valores observados en DS02.

Las unidades son las que declara la documentación del conjunto (Arias Chao et al., 2021,
tabla de variables): el archivo .h5 no las trae. Los valores (mínimo, media, máximo) se
calculan sobre todas las observaciones a 1 Hz de las particiones de desarrollo y prueba.

    python3 scripts/10_variables_entrada.py [carpeta_de_salida]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from turbofan.datos import ENTRADAS, leer_particion  # noqa: E402
from turbofan.paths import REPO_ROOT, subset_path  # noqa: E402

# símbolo: (grupo, descripción, unidad declarada por el conjunto)
META = {
    "alt": ("Condición de vuelo", "Altitud", "ft"),
    "Mach": ("Condición de vuelo", "Número de Mach", "—"),
    "TRA": ("Condición de vuelo", "Ángulo de la palanca de empuje", "%"),
    "T2": ("Condición de vuelo", "Temperatura total a la entrada del ventilador", "°R"),
    "T24": ("Sensor físico", "Temperatura total a la salida del compresor de baja presión", "°R"),
    "T30": ("Sensor físico", "Temperatura total a la salida del compresor de alta presión", "°R"),
    "T48": ("Sensor físico", "Temperatura total a la salida de la turbina de alta presión", "°R"),
    "T50": ("Sensor físico", "Temperatura total a la salida de la turbina de baja presión", "°R"),
    "P15": ("Sensor físico", "Presión total en el conducto de derivación", "psia"),
    "P2": ("Sensor físico", "Presión total a la entrada del ventilador", "psia"),
    "P21": ("Sensor físico", "Presión total a la salida del ventilador", "psia"),
    "P24": ("Sensor físico", "Presión total a la salida del compresor de baja presión", "psia"),
    "Ps30": ("Sensor físico", "Presión estática a la salida del compresor de alta presión", "psia"),
    "P40": ("Sensor físico", "Presión total a la salida del combustor", "psia"),
    "P50": ("Sensor físico", "Presión total a la salida de la turbina de baja presión", "psia"),
    "Nf": ("Sensor físico", "Velocidad física del eje del ventilador", "rpm"),
    "Nc": ("Sensor físico", "Velocidad física del eje del núcleo", "rpm"),
    "Wf": ("Sensor físico", "Flujo de combustible", "lbm/s"),
}


def main() -> None:
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "reports" / "reconstruccion"
    salida.mkdir(parents=True, exist_ok=True)
    ruta = subset_path("accuracy")
    filas, n = [], 0
    partes = [leer_particion(ruta, p)[ENTRADAS] for p in ("dev", "test")]
    obs = pd.concat(partes, ignore_index=True)
    n = len(obs)
    for v in ENTRADAS:
        g, d, u = META[v]
        x = obs[v]
        filas.append({"simbolo": v, "grupo": g, "descripcion": d, "unidad": u,
                      "minimo": float(x.min()), "media": float(x.mean()), "maximo": float(x.max())})
    df = pd.DataFrame(filas)
    df.to_csv(salida / "10_variables_entrada.csv", index=False)
    (salida / "10_variables_entrada.json").write_text(json.dumps(
        {"archivo": ruta.name, "observaciones": n, "fuente_unidades": "Arias Chao et al. (2021)"},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
