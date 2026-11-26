"""Resolución de rutas y carga de configuración.

Ningún script debe llevar rutas absolutas escritas a mano: todas salen de
`conf/config.yaml`, que es lo único que cambia entre máquinas.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "conf" / "config.yaml"


@lru_cache(maxsize=1)
def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def data_dir() -> Path:
    # TURBOFAN_DATA_DIR manda sobre config.yaml: así la misma copia corre en WSL,
    # en Windows, en un contenedor (/data) o en otra máquina sin editar el archivo.
    path = Path(os.environ.get("TURBOFAN_DATA_DIR") or load_config()["paths"]["data_dir"])
    if not path.is_dir():
        raise FileNotFoundError(
            f"No existe el directorio de datos: {path}\n"
            f"Ajusta paths.data_dir en {CONFIG_PATH}"
        )
    return path


def subset_path(name: str) -> Path:
    """Devuelve la ruta de un subconjunto declarado en config.yaml.

    `name` es la clave lógica ('accuracy', 'fleet'), no el nombre del archivo.
    """
    subsets = load_config()["subsets"]
    if name not in subsets:
        raise KeyError(f"Subconjunto '{name}' no declarado. Disponibles: {list(subsets)}")
    path = data_dir() / subsets[name]
    if not path.is_file():
        raise FileNotFoundError(f"No se encuentra el archivo: {path}")
    return path


def reports_dir() -> Path:
    path = REPO_ROOT / load_config()["paths"]["reports_dir"]
    path.mkdir(parents=True, exist_ok=True)
    return path
