"""C1/C3/C4 — Consumidor Spark Structured Streaming.

Lee la telemetría del bus Kafka y, en cada micro-lote (foreachBatch):

  1. anexa los eventos crudos a bronze/telemetria (Delta);
  2. actualiza las 74 características del ciclo en curso de cada unidad afectada
     (mismo acumulador que el prototipo: turbofan.datos.AcumuladorCiclo);
  3. pronostica con el modelo activo de MLflow (mediana + intervalo calibrado);
  4. publica silver/caracteristicas y gold/pronosticos;
  5. registra la latencia de cada evento (emisión en el productor → publicación)
     en observabilidad/latencias;
  6. si el ciclo cerrado de una unidad cruza el umbral de aviso, dispara el agente de
     diagnóstico en un hilo aparte y publica el resultado en gold/alertas (D-36).

El paradigma es la única diferencia entre corridas:
  MODO=continuo          micro-lotes tan pronto como hay datos (disparo por defecto)
  MODO=lotes PERIODO=P   micro-lotes cada P segundos (trigger processingTime)

Variables: KAFKA (kafka:9092), TOPICO, MODO, PERIODO, N_EVENTOS (se detiene al
alcanzarlos), CORRIDA (etiqueta), FUENTE=kafka|archivos (archivos: solo para pruebas
sin bus, lee JSON de CARPETA_FUENTE).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, os.environ.get("TURBOFAN_SRC", "/app/src"))

from pyspark.sql import SparkSession  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402
from pyspark.sql import types as T  # noqa: E402

from turbofan import conforme, lago, registro  # noqa: E402
from turbofan.datos import ENTRADAS  # noqa: E402
from turbofan.flujo import Procesador  # noqa: E402

MODO = os.environ.get("MODO", "continuo")
PERIODO = float(os.environ.get("PERIODO", "0"))
TOPICO = os.environ.get("TOPICO", "telemetria")
N_EVENTOS = int(os.environ.get("N_EVENTOS", "0"))
CORRIDA = os.environ.get("CORRIDA") or (f"{MODO}" if MODO == "continuo" else f"lotes_P{PERIODO:g}s")
FUENTE = os.environ.get("FUENTE", "kafka")
RECARGA_S = float(os.environ.get("RECARGA_S", "0"))   # cada cuánto consultar el alias de MLflow; 0 = nunca
DIAGNOSTICO = os.environ.get("DIAGNOSTICO_AUTOMATICO", "0") == "1"   # disparo del agente en vivo (D-36)

ESQUEMA = T.StructType([
    T.StructField("i", T.LongType()), T.StructField("u", T.DoubleType()),
    T.StructField("c", T.DoubleType()), T.StructField("fc", T.DoubleType()),
    T.StructField("ts", T.DoubleType()), T.StructField("x", T.ArrayType(T.DoubleType())),
])


def sesion() -> SparkSession:
    b = (SparkSession.builder.appName(f"turbofan-{CORRIDA}")
         .master(os.environ.get("SPARK_MASTER", "local[2]"))
         .config("spark.sql.shuffle.partitions", "2")
         .config("spark.sql.execution.arrow.pyspark.enabled", "true")
         .config("spark.ui.showConsoleProgress", "false")
         # Arrow (toPandas) en Java 17+: sin esto falla con «DirectByteBuffer not available»
         .config("spark.driver.extraJavaOptions",
                 "-Dio.netty.tryReflectionSetAccessible=true --add-opens=java.base/java.nio=ALL-UNNAMED "
                 "--add-opens=java.base/sun.nio.ch=ALL-UNNAMED"))
    if FUENTE == "kafka":
        b = b.config("spark.jars.packages", "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3")
    return b.getOrCreate()


class Estado:
    """Estado del consumidor. Dos garantías que el experimento de fallas verifica:

    * Idempotencia por lote: un micro-lote ya confirmado (con sus latencias escritas, que es
      la última escritura del lote) no se reprocesa; si un lote quedó a medias, sus filas
      parciales se borran antes de rehacerlo. Spark reentrega el lote con el mismo id.
    * Recuperación del estado: los acumuladores del ciclo en curso viven en memoria; al
      reanudar, se reconstruyen desde bronze con los eventos de los lotes confirmados.
    """

    def __init__(self):
        self.paquete = registro.cargar("activo")
        self.proc = Procesador(self.paquete["modelos"], self.paquete["Q"], self.paquete.get("normalizadores"))
        self.t0 = None
        self.t_chequeo = time.time()
        lat = lago.leer("obs_latencias", filtro=[("corrida", "=", CORRIDA)])
        self.max_lote = int(lat.lote.max()) if not lat.empty else -1
        self.vistos = int(lat.i.nunique()) if not lat.empty else 0
        if self.max_lote >= 0:
            b = lago.leer("bronze_telemetria", filtro=[("corrida", "=", CORRIDA)])
            b = b[b.lote <= self.max_lote].sort_values("i")
            self.proc.procesar(b.unit.to_numpy(), b.cycle.to_numpy(), b.fc.to_numpy(), b[ENTRADAS].to_numpy())
            print(f"[{CORRIDA}] reanudado: {len(b)} eventos de {self.max_lote + 1} lotes confirmados", flush=True)
            lago.anexar("obs_eventos", pd.DataFrame([{"corrida": CORRIDA, "evento": "reanudacion", "ts": time.time(),
                                                      "detalle": f"lotes_confirmados={self.max_lote + 1}"}]))
        print(f"[{CORRIDA}] modelo versión {self.paquete['version']}, {conforme.describir(self.paquete['Q'])}", flush=True)
        self.disparador = None
        if DIAGNOSTICO:
            from turbofan.disparo import Disparador
            self.disparador = Disparador(CORRIDA)
            print(f"[{CORRIDA}] disparo automático del agente activo (recuperación {self.disparador.recuperacion})", flush=True)

    def recargar_si_cambio(self) -> None:
        """Si el alias «activo» de MLflow apunta a otra versión, la carga sin detener el flujo."""
        if not RECARGA_S or time.time() - self.t_chequeo < RECARGA_S:
            return
        self.t_chequeo = time.time()
        v = registro.version_alias("activo")
        if v and v != str(self.paquete["version"]):
            t = time.time()
            nuevo = registro.cargar("activo")
            self.paquete = nuevo
            self.proc.modelos, self.proc.q = nuevo["modelos"], nuevo["Q"]
            # los acumuladores por pliegue dependen de los normalizadores de la versión
            self.proc.normalizadores, self.proc.acum_n = nuevo.get("normalizadores"), {}
            print(f"[{CORRIDA}] modelo cambiado a versión {v} en {1000 * (time.time() - t):.0f} ms", flush=True)
            lago.anexar("obs_eventos", pd.DataFrame([{"corrida": CORRIDA, "evento": "cambio_modelo", "ts": time.time(),
                                                      "detalle": f"version={v}"}]))

    def lote(self, df, id_lote: int) -> None:
        if id_lote <= self.max_lote:
            print(f"[{CORRIDA}] lote {id_lote} ya confirmado: se omite", flush=True)
            return
        pdf = df.toPandas()
        if pdf.empty:
            return
        self.recargar_si_cambio()
        # residuos de un intento anterior del mismo lote, si lo hubo
        for tabla in ("bronze_telemetria", "silver_caracteristicas", "gold_pronosticos"):
            lago.borrar(tabla, f"corrida = '{CORRIDA}' AND lote = {id_lote}")
        if self.t0 is None:
            self.t0 = time.time()
        t_inicio = time.time()
        x = np.vstack(pdf.x.to_numpy())
        u, c, fc = pdf.u.to_numpy(), pdf.c.to_numpy(), pdf.fc.to_numpy()

        # 1. bronze: el evento tal como llegó
        bronze = pd.DataFrame(x, columns=ENTRADAS)
        bronze.insert(0, "fc", fc); bronze.insert(0, "cycle", c); bronze.insert(0, "unit", u)
        bronze["i"] = pdf.i.to_numpy(); bronze["ts_emision"] = pdf.ts.to_numpy()
        bronze["corrida"] = CORRIDA; bronze["lote"] = id_lote
        lago.anexar("bronze_telemetria", bronze, particion=["corrida"])

        # 2-3. características incrementales y pronóstico (idéntico al prototipo)
        publicados = self.proc.procesar(u, c, fc, x)
        gold = pd.DataFrame(publicados, columns=["unit", "cycle", "pred", "lo", "hi"])
        silver = pd.DataFrame([{"unit": k, "cycle": cy, "n_eventos": self.proc.acum[(k, cy)].n,
                                "vector": self.proc.acum[(k, cy)].vector().tolist()} for k, cy, *_ in publicados])
        t_pub = time.time()
        gold["ts_publicacion"] = t_pub; gold["corrida"] = CORRIDA; gold["lote"] = id_lote
        gold["modelo_version"] = str(self.paquete["version"])
        silver["corrida"] = CORRIDA; silver["lote"] = id_lote
        lago.anexar("silver_caracteristicas", silver, particion=["corrida"])
        lago.anexar("gold_pronosticos", gold, particion=["corrida"])

        # 5. observabilidad: latencia por evento hasta la publicación del pronóstico.
        #    Es la última escritura del lote: su presencia marca el lote como confirmado.
        lat = pd.DataFrame({"i": pdf.i.to_numpy(), "ts_emision": pdf.ts.to_numpy(), "ts_publicacion": t_pub,
                            "lote": id_lote, "corrida": CORRIDA})
        lat["latencia_ms"] = (lat.ts_publicacion - lat.ts_emision) * 1000.0
        lago.anexar("obs_latencias", lat, particion=["corrida"])
        self.max_lote = id_lote
        self.vistos += len(pdf)
        # 6. disparo del agente: después de confirmar el lote, fuera de la latencia medida
        if self.disparador is not None:
            self.disparador.observar(publicados)
        print(f"[{CORRIDA}] lote {id_lote}: {len(pdf)} eventos, cómputo {1000*(t_pub - t_inicio):.0f} ms, "
              f"latencia media {lat.latencia_ms.mean():.0f} ms, acumulado {self.vistos}", flush=True)


def main() -> None:
    spark = sesion()
    spark.sparkContext.setLogLevel("WARN")
    estado = Estado()
    if FUENTE == "kafka":
        crudo = (spark.readStream.format("kafka")
                 .option("kafka.bootstrap.servers", os.environ.get("KAFKA", "kafka:9092"))
                 .option("subscribe", TOPICO).option("startingOffsets", "earliest")
                 .option("failOnDataLoss", "false").load()
                 .select(F.from_json(F.col("value").cast("string"), ESQUEMA).alias("e")).select("e.*"))
    else:
        crudo = spark.readStream.schema(ESQUEMA).json(os.environ["CARPETA_FUENTE"])
    escritor = crudo.writeStream.foreachBatch(estado.lote).option(
        "checkpointLocation", str(lago.RAIZ / "_checkpoints" / CORRIDA))   # fijo por corrida: permite reanudar
    if MODO == "lotes":
        escritor = escritor.trigger(processingTime=f"{PERIODO:g} seconds")
    q = escritor.start()
    # Listo cuando la fuente quedó inicializada (primer micro-lote, aunque vacío):
    # el experimento no arranca el productor hasta ver esta marca.
    marca = os.environ.get("MARCA_LISTO")
    while marca and q.isActive and q.lastProgress is None:
        time.sleep(0.5)
    if marca:
        Path(marca).write_text(str(time.time()))
        print(f"[{CORRIDA}] consumidor listo", flush=True)
    while q.isActive:
        time.sleep(1)
        if N_EVENTOS and estado.vistos >= N_EVENTOS:
            q.stop()
    if estado.disparador is not None:
        estado.disparador.esperar()
    lat = lago.leer("obs_latencias", filtro=[("corrida", "=", CORRIDA)])
    if not lat.empty:
        v = lat.latencia_ms.to_numpy()
        dur = lat.ts_publicacion.max() - lat.ts_emision.min()
        resumen = pd.DataFrame([{"corrida": CORRIDA, "modo": MODO, "periodo_s": PERIODO, "n_eventos": len(v),
                                 "duracion_s": round(dur, 2), "throughput_ev_s": round(len(v) / dur, 1),
                                 "lat_media_ms": v.mean(), "lat_p50_ms": np.percentile(v, 50),
                                 "lat_p95_ms": np.percentile(v, 95), "lat_p99_ms": np.percentile(v, 99),
                                 "bus": FUENTE, "ts_fin": time.time()}])
        lago.anexar("obs_corridas", resumen)
        print(json.dumps(resumen.iloc[0].to_dict(), default=float, indent=2), flush=True)
    spark.stop()


if __name__ == "__main__":
    main()
