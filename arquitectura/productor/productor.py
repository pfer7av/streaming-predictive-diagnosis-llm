"""C1 — Generador de carga: reproduce la partición de prueba de DS02 hacia Kafka.

Emite las observaciones de los primeros N_CICLOS ciclos (en el orden del archivo) a
TASA eventos por segundo, cada una con su marca de emisión `ts` (reloj de pared) y su
índice `i`. La clave del mensaje es la unidad: Kafka garantiza el orden por partición,
y así el orden de los eventos de cada motor.

Variables: KAFKA, TOPICO, TASA (6000), N_CICLOS (80), FUENTE=kafka|archivos,
CARPETA_FUENTE (solo para FUENTE=archivos).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ.get("TURBOFAN_SRC", "/app/src"))

from turbofan.datos import ENTRADAS, leer_particion  # noqa: E402
from turbofan.paths import subset_path  # noqa: E402

TASA = float(os.environ.get("TASA", "6000"))
N_CICLOS = int(os.environ.get("N_CICLOS", "80"))
TOPICO = os.environ.get("TOPICO", "telemetria")
FUENTE = os.environ.get("FUENTE", "kafka")
TROZO = 60   # eventos por envío: 10 ms a 6 000 ev/s


def eventos():
    obs = leer_particion(subset_path("accuracy"), "test")
    ciclos = obs[["unit", "cycle"]].drop_duplicates().head(N_CICLOS)
    sel = obs.merge(ciclos, on=["unit", "cycle"], how="inner")
    return sel.unit.to_numpy(), sel.cycle.to_numpy(), sel.Fc.to_numpy(), sel[ENTRADAS].to_numpy()


def main() -> None:
    u, c, fc, x = eventos()
    n = len(u)
    print(f"{n} eventos de {N_CICLOS} ciclos a {TASA:g} ev/s → {TOPICO}", flush=True)
    if FUENTE == "kafka":
        from confluent_kafka import Producer
        p = Producer({"bootstrap.servers": os.environ.get("KAFKA", "kafka:9092"),
                      "linger.ms": 2, "acks": "1", "queue.buffering.max.messages": 2_000_000})
        enviar = lambda k, v: p.produce(TOPICO, key=k, value=v)  # noqa: E731
    else:
        carpeta = Path(os.environ["CARPETA_FUENTE"]); carpeta.mkdir(parents=True, exist_ok=True)
        buffer: list[str] = []
        enviar = lambda k, v: buffer.append(v)  # noqa: E731
    t0 = time.perf_counter()
    for ini in range(0, n, TROZO):
        espera = t0 + ini / TASA - time.perf_counter()
        if espera > 0:
            time.sleep(espera)
        ts = time.time()
        for j in range(ini, min(ini + TROZO, n)):
            enviar(str(int(u[j])).encode(), json.dumps({"i": j, "u": float(u[j]), "c": float(c[j]), "fc": float(fc[j]),
                                                         "ts": ts, "x": x[j].tolist()}))
        if FUENTE == "kafka":
            p.poll(0)
        elif len(buffer) >= 6000:
            (carpeta / f"{ini:09d}.json").write_text("\n".join(buffer)); buffer.clear()
    if FUENTE == "kafka":
        p.flush()
    elif buffer:
        (carpeta / f"{n:09d}.json").write_text("\n".join(buffer))
    dur = time.perf_counter() - t0
    print(f"emitidos {n} en {dur:.1f} s ({n / dur:.1f} ev/s)", flush=True)


if __name__ == "__main__":
    main()
