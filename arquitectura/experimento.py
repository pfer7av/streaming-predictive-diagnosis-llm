"""Experimento de latencia sobre la arquitectura completa (Kafka → Spark → Delta → MLflow).

Para cada configuración —continuo y lotes de P = 1, 5 y 20 s— crea un tópico nuevo,
arranca el consumidor Spark, reproduce los 80 ciclos de prueba a 6 000 ev/s con el
productor y espera a que se procesen todos los eventos. Después calcula, desde la
tabla observabilidad/latencias, lo mismo que scripts/03_latencia.py calcula para el
prototipo, y lo escribe en reports/arquitectura/.

    docker compose run --rm experimento                 # las cuatro configuraciones
    docker compose run --rm experimento --periodos 5    # solo continuo y P = 5 s

Si no hay modelo con alias «activo» en MLflow, lo entrena y lo registra primero.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, os.environ.get("TURBOFAN_SRC", "/app/src"))

from turbofan import lago, modelo, registro  # noqa: E402
from turbofan.datos import caracteristicas_por_ciclo, leer_particion  # noqa: E402
from turbofan.paths import REPO_ROOT, load_config, subset_path  # noqa: E402

AQUI = Path(__file__).resolve().parent
SALIDA = REPO_ROOT / "reports" / "arquitectura"


def asegurar_modelo() -> None:
    try:
        p = registro.cargar("activo")
        print(f"modelo activo: versión {p['version']}", flush=True)
        return
    except Exception:
        pass
    print("no hay modelo activo: entrenando y registrando en MLflow…", flush=True)
    cfg = load_config()["design"]
    ruta = subset_path("accuracy")
    dev = caracteristicas_por_ciclo(leer_particion(ruta, "dev"))
    test = caracteristicas_por_ciclo(leer_particion(ruta, "test"))
    paquete = modelo.ajustar_completo(dev, float(cfg["r_max"]), float(cfg["alpha"]))
    _, m = modelo.evaluar(paquete["modelos"], paquete["Q"], test, float(cfg["r_max"]))
    v = registro.registrar(paquete, m, {**paquete["hiperparametros"], "r_max": paquete["r_max"]})
    print(f"registrada versión {v}: RMSE {m['RMSE']:.4f}, PICP {m['PICP']:.4f}", flush=True)


def crear_topico(nombre: str) -> None:
    from confluent_kafka.admin import AdminClient, NewTopic
    a = AdminClient({"bootstrap.servers": os.environ.get("KAFKA", "kafka:9092")})
    f = a.create_topics([NewTopic(nombre, num_partitions=3, replication_factor=1)])
    for fut in f.values():
        fut.result(30)


def contar_eventos(n_ciclos: int) -> int:
    obs = leer_particion(subset_path("accuracy"), "test")
    ciclos = obs[["unit", "cycle"]].drop_duplicates().head(n_ciclos)
    return int(len(obs.merge(ciclos, on=["unit", "cycle"])))


def _arrancar(env: dict, marca: Path, args) -> subprocess.Popen:
    """Arranca el consumidor en su propio grupo de procesos y espera a que esté listo."""
    marca.unlink(missing_ok=True)
    cons = subprocess.Popen([sys.executable, str(AQUI / "streaming" / "consumidor.py")], env=env,
                            start_new_session=True)
    t0 = time.time()                        # Spark arranca, carga el modelo y se suscribe
    while not marca.exists():
        if cons.poll() is not None:
            raise SystemExit(f"el consumidor terminó antes de estar listo ({env['CORRIDA']})")
        if time.time() - t0 > args.tiempo_max:
            cons.kill(); raise SystemExit("el consumidor no quedó listo a tiempo")
        time.sleep(1)
    return cons


def correr(corrida: str, modo: str, periodo: float, n: int, args, falla_en: float = 0.0,
           cambio_en: float = 0.0, version_nueva: str | None = None) -> None:
    """Una corrida. Con `falla_en`, mata el consumidor (SIGKILL al grupo, JVM incluida) a
    esos segundos del inicio de la emisión y lo vuelve a arrancar sobre el mismo checkpoint.
    Con `cambio_en`, mueve el alias «activo» de MLflow a `version_nueva` a esos segundos."""
    import signal
    topico = "telemetria_" + corrida.replace("__", "_")
    extra = {}
    if os.environ.get("FUENTE", "kafka") == "kafka":
        crear_topico(topico)
    else:                                   # modo de prueba sin bus: una carpeta por corrida
        carpeta = Path(os.environ["CARPETA_FUENTE_BASE"]) / topico
        carpeta.mkdir(parents=True, exist_ok=True)
        extra["CARPETA_FUENTE"] = str(carpeta)
    env = {**os.environ, **extra, "MODO": modo, "PERIODO": str(periodo), "TOPICO": topico, "N_EVENTOS": str(n),
           "CORRIDA": corrida, "TASA": str(args.tasa), "N_CICLOS": str(args.ciclos)}
    if cambio_en:
        env["RECARGA_S"] = "2"
    print(f"\n=== {corrida} · tópico {topico}", flush=True)
    marca = Path(f"/tmp/listo_{topico}")
    env["MARCA_LISTO"] = str(marca)
    cons = _arrancar(env, marca, args)
    time.sleep(args.calentamiento)          # margen tras el primer micro-lote vacío
    prod = subprocess.Popen([sys.executable, str(AQUI / "productor" / "productor.py")], env=env)
    t_emision = time.time()
    if falla_en:
        time.sleep(falla_en)
        os.killpg(os.getpgid(cons.pid), signal.SIGKILL)
        cons.wait()
        t_falla = time.time()
        lago.anexar("obs_eventos", pd.DataFrame([{"corrida": corrida, "evento": "falla_inducida", "ts": t_falla,
                                                  "detalle": f"SIGKILL a {falla_en:g} s de iniciada la emisión"}]))
        print(f"*** consumidor eliminado a {t_falla - t_emision:.1f} s; reiniciando", flush=True)
        cons = _arrancar(env, marca, args)
        print(f"*** consumidor de nuevo en marcha tras {time.time() - t_falla:.1f} s", flush=True)
    if cambio_en:
        time.sleep(max(0.0, cambio_en - (time.time() - t_emision)))
        registro.mover_alias("activo", version_nueva)
        lago.anexar("obs_eventos", pd.DataFrame([{"corrida": corrida, "evento": "alias_movido", "ts": time.time(),
                                                  "detalle": f"activo -> versión {version_nueva}"}]))
        print(f"*** alias activo movido a la versión {version_nueva} a {time.time() - t_emision:.1f} s", flush=True)
    if prod.wait():
        cons.kill(); raise SystemExit("falló el productor")
    if cons.wait(timeout=args.tiempo_max):
        raise SystemExit(f"falló el consumidor en {corrida}")


def preparar_candidata() -> tuple[str, str]:
    """Registra una versión candidata (otra semilla de submuestreo) sin tocar el alias activo."""
    actual = registro.version_alias("activo")
    cfg = load_config()["design"]
    ruta = subset_path("accuracy")
    dev = caracteristicas_por_ciclo(leer_particion(ruta, "dev"))
    test = caracteristicas_por_ciclo(leer_particion(ruta, "test"))
    paquete = modelo.ajustar_completo(dev, float(cfg["r_max"]), float(cfg["alpha"]), hiper={"random_state": 1})
    _, m = modelo.evaluar(paquete["modelos"], paquete["Q"], test, float(cfg["r_max"]))
    v = registro.registrar(paquete, m, {**paquete["hiperparametros"], "r_max": paquete["r_max"]}, alias="candidata")
    print(f"candidata: versión {v} (RMSE {m['RMSE']:.4f}); activa: versión {actual}", flush=True)
    return actual, v


def informe(corridas: list[str]) -> None:
    from scipy.stats import mannwhitneyu
    SALIDA.mkdir(parents=True, exist_ok=True)
    res = lago.leer("obs_corridas")
    res = res[res.corrida.isin(corridas)].sort_values("ts_fin").groupby("corrida").tail(1)
    res = res.set_index("corrida").loc[corridas].reset_index()
    delta = float(res.lat_media_ms.iloc[0])
    res["M10_predicho_ms"] = res.periodo_s * 1000 / 2 + delta
    res["razon_media_sobre_P"] = np.where(res.periodo_s > 0, res.lat_media_ms / (res.periodo_s * 1000), np.nan)
    res.insert(0, "configuracion", res.corrida.str.split("__").str[0])
    cols = ["configuracion", "periodo_s", "n_eventos", "duracion_s", "throughput_ev_s", "lat_media_ms", "lat_p50_ms",
            "lat_p95_ms", "lat_p99_ms", "M10_predicho_ms", "razon_media_sobre_P"]
    res[cols].round(3).to_csv(SALIDA / "03_latencia.csv", index=False)
    a = lago.leer("obs_latencias", filtro=[("corrida", "=", corridas[0])]).latencia_ms.to_numpy()
    b = lago.leer("obs_latencias", filtro=[("corrida", "=", corridas[-1])]).latencia_ms.to_numpy()
    u, p = mannwhitneyu(a, b, alternative="less")
    resumen = {"bus": os.environ.get("FUENTE", "kafka"), "procesamiento": "spark-structured-streaming foreachBatch", "almacenamiento": "delta",
               "n_eventos": int(res.n_eventos.iloc[0]), "ciclos_reproducidos": int(os.environ.get("N_CICLOS", 80)),
               "I1_reduccion_relativa_p95": round(1 - np.percentile(a, 95) / np.percentile(b, 95), 4),
               "mann_whitney_U": float(u), "mann_whitney_p": float(p), "comparacion": f"{corridas[0]} vs {corridas[-1]}",
               "sello": corridas[0].split("__")[-1]}
    (SALIDA / "03_resumen_latencia.json").write_text(json.dumps(resumen, indent=2), encoding="utf-8")
    print(res[cols].round(2).to_string(index=False)); print(json.dumps(resumen, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--periodos", type=float, nargs="+", default=[1.0, 5.0, 20.0])
    ap.add_argument("--tasa", type=float, default=6000.0)
    ap.add_argument("--ciclos", type=int, default=80)
    ap.add_argument("--calentamiento", type=float, default=5.0)
    ap.add_argument("--tiempo-max", type=float, default=1800.0)
    ap.add_argument("--solo-informe", action="store_true")
    ap.add_argument("--prueba-fallas", type=float, default=0.0, metavar="S",
                    help="corrida continua con el consumidor eliminado a S segundos y reanudado")
    ap.add_argument("--prueba-cambio", type=float, default=0.0, metavar="S",
                    help="corrida continua con cambio del modelo activo en MLflow a S segundos")
    ap.add_argument("--solo-continuo", action="store_true",
                    help="demostración: solo la corrida continua (con DIAGNOSTICO_AUTOMATICO=1, dispara el agente)")
    ap.add_argument("--sello", default=None, help="con --solo-informe, el sello de la ejecución a resumir")
    args = ap.parse_args()
    os.environ["N_CICLOS"] = str(args.ciclos)
    # cada ejecución lleva un sello propio: repetir el experimento no mezcla corridas en el lago
    sello = args.sello or time.strftime("%Y%m%dT%H%M%S")
    nombres = ["continuo"] + [f"lotes_P{p:g}s" for p in args.periodos]
    corridas = [f"{nom}__{sello}" for nom in nombres]
    if args.prueba_fallas or args.prueba_cambio:
        asegurar_modelo()
        n = contar_eventos(args.ciclos)
        if args.prueba_fallas:
            correr(f"falla_continuo__{sello}", "continuo", 0.0, n, args, falla_en=args.prueba_fallas)
        if args.prueba_cambio:
            actual, nueva = preparar_candidata()
            try:
                correr(f"cambio_continuo__{sello}", "continuo", 0.0, n, args, cambio_en=args.prueba_cambio,
                       version_nueva=nueva)
            finally:
                registro.mover_alias("activo", actual)   # las demás corridas siguen con el modelo de siempre
                print(f"alias activo restituido a la versión {actual}", flush=True)
        print(f"sello de esta ejecución: {sello}")
        return
    if not args.solo_informe:
        asegurar_modelo()
        n = contar_eventos(args.ciclos)
        correr(corridas[0], "continuo", 0.0, n, args)
        if args.solo_continuo:
            print(f"sello de esta ejecución: {sello}")
            return
        for c, p in zip(corridas[1:], args.periodos):
            correr(c, "lotes", p, n, args)
    informe(corridas)
    print(f"sello de esta ejecución: {sello}")


if __name__ == "__main__":
    main()
