"""Etapa 1 — Caracterización del subconjunto N-CMAPSS.

Responde tres preguntas que el documento de tesis declara abiertas:

  1. ¿Dónde empieza la degradación observable?  -> evidencia para R_max
  2. ¿Cuántos eventos por segundo implica el conjunto a 1 Hz?
  3. ¿Cuáles son exactamente las 18 variables de entrada?

No carga las matrices grandes: solo lee `A` (auxiliares) e `Y` (etiqueta), que son
las columnas chicas, y consulta las formas del resto sin traerlo a memoria.

Uso:
    python scripts/01_explorar_dataset.py [--subset accuracy|fleet]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from turbofan.paths import reports_dir, subset_path  # noqa: E402

# Claves que esperamos encontrar. Si el archivo trae otras, el script lo dice en vez
# de fallar: la estructura se verifica, no se asume.
MATRIX_KEYS = ["W", "X_s", "X_v", "T", "A", "Y"]


def read_var_names(hdf: h5py.File, key: str) -> list[str]:
    """Lee los nombres de variables (`W_var`, `X_s_var`, ...).

    Vienen como arreglo de bytes de ancho fijo; hay que decodificarlos.
    """
    raw = np.array(hdf.get(f"{key}_var"))
    return [str(v).strip() for v in np.array(raw, dtype="U32").ravel()]


def orient(array: np.ndarray, n_vars: int) -> np.ndarray:
    """Devuelve la matriz como (n_muestras, n_variables).

    Distintas versiones del conjunto guardan la matriz transpuesta. En vez de
    confiar en una convención, se decide comparando contra el número de nombres
    de variable leídos del propio archivo.
    """
    if array.ndim == 1:
        return array.reshape(-1, 1)
    if array.shape[1] == n_vars:
        return array
    if array.shape[0] == n_vars:
        return array.T
    raise ValueError(
        f"Forma {array.shape} incompatible con {n_vars} variables declaradas"
    )


def describe_structure(path: Path) -> tuple[str, dict[str, list[str]]]:
    """Inventario del archivo: claves, formas y nombres, sin cargar las matrices."""
    lineas = [f"Archivo: {path.name}", f"Tamaño: {path.stat().st_size / 1e9:.2f} GB", ""]
    nombres: dict[str, list[str]] = {}

    with h5py.File(path, "r") as hdf:
        lineas.append("Claves presentes:")
        for clave in sorted(hdf.keys()):
            ds = hdf[clave]
            forma = getattr(ds, "shape", "?")
            lineas.append(f"  {clave:<12} {str(forma):>18}")
        lineas.append("")

        for key in MATRIX_KEYS:
            if f"{key}_var" not in hdf:
                continue
            nombres[key] = read_var_names(hdf, key)
            lineas.append(f"{key}  ({len(nombres[key])} variables)")
            for i, v in enumerate(nombres[key]):
                lineas.append(f"    [{i:>2}] {v}")
            lineas.append("")

    return "\n".join(lineas), nombres


def load_aux(path: Path, split: str) -> pd.DataFrame:
    """Carga auxiliares (`unit`, `cycle`, `Fc`, `hs`) y la etiqueta `Y`.

    Son las únicas columnas que este script necesita; juntas pesan un orden de
    magnitud menos que las matrices de señales.
    """
    with h5py.File(path, "r") as hdf:
        a_names = read_var_names(hdf, "A")
        a = orient(np.array(hdf.get(f"A_{split}")), len(a_names))
        y = np.array(hdf.get(f"Y_{split}")).ravel()

    df = pd.DataFrame(a, columns=a_names)
    df["RUL"] = y
    return df


def per_unit_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por motor: ciclos, filas, duración de vuelo, clase."""
    filas = []
    for unit, g in df.groupby("unit", sort=True):
        ciclos = g["cycle"].nunique()
        por_ciclo = g.groupby("cycle").size()
        filas.append(
            {
                "unit": int(unit),
                "ciclos": int(ciclos),
                "filas": int(len(g)),
                "seg_por_vuelo_medio": float(por_ciclo.mean()),
                "seg_por_vuelo_min": int(por_ciclo.min()),
                "seg_por_vuelo_max": int(por_ciclo.max()),
                "horas_vuelo_medio": float(por_ciclo.mean() / 3600),
                "clase_vuelo": int(g["Fc"].mode().iloc[0]) if "Fc" in g else -1,
                "RUL_max": float(g["RUL"].max()),
                "RUL_min": float(g["RUL"].min()),
            }
        )
    return pd.DataFrame(filas)


def degradation_onset(df: pd.DataFrame) -> pd.DataFrame:
    """Localiza el inicio de degradación observable por unidad.

    `hs` vale 1 mientras el motor está sano y 0 tras el inicio de la falla. El ciclo
    donde ocurre la transición, y la vida remanente en ese instante, son la evidencia
    empírica para fijar R_max: por encima de ese valor la etiqueta no tiene
    correlato observable en los sensores y saturarla está justificado.
    """
    if "hs" not in df.columns:
        return pd.DataFrame()

    filas = []
    for unit, g in df.groupby("unit", sort=True):
        por_ciclo = g.groupby("cycle").agg(hs=("hs", "min"), rul=("RUL", "max"))
        degradados = por_ciclo.index[por_ciclo["hs"] == 0]
        if len(degradados) == 0:
            filas.append({"unit": int(unit), "ciclo_inicio": None, "rul_en_inicio": None})
            continue
        ciclo_inicio = int(degradados.min())
        filas.append(
            {
                "unit": int(unit),
                "ciclo_inicio": ciclo_inicio,
                "ciclo_final": int(por_ciclo.index.max()),
                "rul_en_inicio": float(por_ciclo.loc[ciclo_inicio, "rul"]),
                "ciclos_sano": ciclo_inicio - int(por_ciclo.index.min()),
                "ciclos_degradado": int(por_ciclo.index.max()) - ciclo_inicio,
            }
        )
    return pd.DataFrame(filas)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--subset", default="accuracy", choices=["accuracy", "fleet"])
    args = ap.parse_args()

    path = subset_path(args.subset)
    out = reports_dir()
    print(f"Leyendo {path}\n")

    # --- 1. Estructura -----------------------------------------------------
    estructura, nombres = describe_structure(path)
    (out / "01_estructura.txt").write_text(estructura, encoding="utf-8")
    print(estructura)

    n_entrada = len(nombres.get("W", [])) + len(nombres.get("X_s", []))
    print(f"Variables de entrada (W + X_s): {n_entrada}")
    print(f"Sensores virtuales excluidos (X_v): {len(nombres.get('X_v', []))}")
    print(f"Parámetros de salud, no son entrada (T): {len(nombres.get('T', []))}\n")

    # --- 2. Por unidad -----------------------------------------------------
    marcos, resumenes = [], []
    for split in ("dev", "test"):
        df = load_aux(path, split)
        df["split"] = split
        marcos.append(df)

        r = per_unit_summary(df)
        r.insert(0, "split", split)
        resumenes.append(r)

    completo = pd.concat(marcos, ignore_index=True)
    resumen = pd.concat(resumenes, ignore_index=True)

    resumen.to_csv(out / "01_unidades.csv", index=False)
    print("=== Unidades ===")
    print(resumen.to_string(index=False))

    # --- 3. Rate implícito -------------------------------------------------
    total_filas = len(completo)
    seg_medio = resumen["seg_por_vuelo_medio"].mean()
    print("\n=== Volumen ===")
    print(f"Filas totales (dev + test): {total_filas:,}")
    print(f"Segundos por vuelo, promedio: {seg_medio:,.0f}  ({seg_medio/3600:.2f} h)")
    print(f"A 1 Hz, un motor en vuelo produce 1 evento/s.")
    print(f"Una flota de N motores simultáneos produce N eventos/s.")
    print(f"Para sostener 500 ev/s hacen falta ~500 motores en vuelo a la vez.")

    # --- 4. Inicio de degradación -> evidencia para R_max -------------------
    onset = degradation_onset(completo)
    if not onset.empty:
        onset.to_csv(out / "01_degradacion.csv", index=False)
        print("\n=== Inicio de degradación observable (hs: 1 -> 0) ===")
        print(onset.to_string(index=False))
        r = onset["rul_en_inicio"].dropna()
        if len(r):
            print("\nVida remanente en el instante de inicio de degradación:")
            print(f"  mínimo  {r.min():.0f} ciclos")
            print(f"  mediana {r.median():.0f} ciclos")
            print(f"  media   {r.mean():.1f} ciclos")
            print(f"  máximo  {r.max():.0f} ciclos")
            print(
                "\nLectura: por encima del máximo la etiqueta no tiene correlato\n"
                "observable en los sensores. Ese valor es el piso defendible para R_max."
            )

    print(f"\nSalidas escritas en {out}/")


if __name__ == "__main__":
    main()
